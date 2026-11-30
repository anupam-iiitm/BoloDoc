"""Bol-Doctor server. Python standard library only: no pip install, no API keys.

Routes
  GET  /                 worker app (voice intake)
  GET  /doctor           doctor dashboard (red cases first)
  POST /api/start        start a session -> first prompt
  POST /api/turn         send one utterance -> next prompt (and result when done)
  GET  /api/cases        list of cases sent to the doctor
  POST /api/reset        clear all cases
"""
import json
import os
import re
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import agents as A

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
LOCK = threading.RLock()
SESSIONS = {}
CASES = []
AUDIT = []  # who did what, when (no patient speech is logged here)
ALERT_WEBHOOK = os.environ.get("ALERT_WEBHOOK_URL", "").strip()  # optional: POST each red case as JSON. Unset by default.
ACTIONS = {"ack": "Doctor acknowledged", "call": "Doctor will call the ASHA worker", "refer": "Refer now: call 108 for transport",
           "clinic": "Come to the health centre today", "ok": "Doctor agrees with the level", "raise": "Doctor raised the level to RED"}


def audit(who, what, case_id=""):
    AUDIT.append({"t": time.strftime("%H:%M:%S"), "who": who, "what": what, "case": case_id})
    del AUDIT[:-200]


def send_alert(case):
    """Optional real alert channel. Does nothing unless ALERT_WEBHOOK_URL is set. Never blocks or breaks the intake."""
    if not ALERT_WEBHOOK or case["level"] != "red":
        return
    def run():
        try:
            import urllib.request
            body = json.dumps({"text": "Bol-Doctor RED case %s: %s, age %s. Reasons: %s" % (case["id"], case["name"], case["age"], "; ".join(case["reasons"])), "case": case}).encode()
            req = urllib.request.Request(ALERT_WEBHOOK, data=body, headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=5)
            audit("system", "alert webhook sent", case["id"])
        except Exception:
            audit("system", "alert webhook failed", case["id"])
    threading.Thread(target=run, daemon=True).start()

STEPS = ["name", "confirm", "complaint", "duration", "breath", "chest", "pregnant", "chronic", "done"]
CONF_MIN = 0.45  # below this the answer is re-asked


def now_str():
    return time.strftime("%H:%M")


def seed_cases():
    CASES.clear()


def clean_name(text):
    t = A.normalise(text)
    t = re.sub(r"\d+", " ", t)
    junk = ["mera naam", "naam", "meri umar", "umar", "saal", "years", "year old", "my name is", "name",
            "hai", "hoon", "hun", "age", "है", "हूँ", "नाम", "मेरा", "उम्र", "साल", "பெயர்", "வயது",
            "বয়স", "নাম", "paintalis", "चालीस", "पैंतालीस"]
    for j in sorted(junk, key=len, reverse=True):
        if j.isascii():
            t = re.sub(r"(?<![a-z])" + re.escape(j) + r"(?![a-z])", " ", t)
        else:
            t = t.replace(j, " ")
    t = re.sub(r"\s+", " ", t).strip()
    return t.title() if t else ""


def new_session(lang="hi", script="latin"):
    sid = uuid.uuid4().hex[:10]
    s = {"id": sid, "step": "name", "lang": lang, "script": script, "fails": 0, "rec": {
        "name": None, "age": None, "symptoms": [], "duration_days": None, "danger": [],
        "pregnant": False, "chronic": [], "shivering": False, "said": []}}
    SESSIONS[sid] = s
    return s


def say(s, key, **kw):
    pk = A.prompt_key(s["lang"], s["script"])
    return A.PROMPTS[pk][key].format(**kw) if kw else A.PROMPTS[pk][key]


def reply(s, text, options=None, done=False, result=None):
    pk = A.prompt_key(s["lang"], s["script"])
    return {"session": s["id"], "say": text, "lang": A.SPEECH_LANG.get(pk, "hi-IN"),
            "step": s["step"], "record": s["rec"], "options": options or [], "done": done, "result": result}


def next_question_step(s):
    """Skip follow-ups the patient already answered in the free complaint."""
    r = s["rec"]
    order = ["duration", "breath", "chest", "pregnant", "chronic", "done"]
    for st in order:
        if st == "duration" and r["duration_days"] is None:
            return st
        if st == "breath" and "breathing_trouble" not in s.get("asked", []) and "breathing_trouble" not in r["danger"]:
            return st
        if st == "chest" and "chest_pain" not in s.get("asked", []) and "chest_pain" not in r["danger"]:
            return st
        if st == "pregnant" and "pregnant" not in s.get("asked", []) and not r["pregnant"] and (r["age"] or 0) >= 14 and (r["age"] or 99) <= 50:
            return st
        if st == "chronic" and "chronic" not in s.get("asked", []) and not r["chronic"] and (r["age"] or 0) >= 30:
            return st
    return "done"


def finish(s):
    r = s["rec"]
    level, reasons = A.triage(r)
    advice = A.agent_advice(level, s["lang"], s["script"], r["danger"])
    case = {"id": uuid.uuid4().hex[:6], "time": now_str(), "name": r["name"] or "Unknown", "age": r["age"],
            "level": level, "symptoms": r["symptoms"], "danger": r["danger"], "duration_days": r["duration_days"],
            "lang": s["lang"], "said": r["said"], "reasons": reasons, "status": "new", "response": "", "consent": bool(s.get("consent", True)), "training": bool(s.get("training"))}
    with LOCK:
        CASES.append(case)
        audit("asha", "case created (%s)" % level, case["id"])
    send_alert(case)
    s["step"] = "done"
    result = {"level": level, "reasons": reasons, "advice": advice, "case_id": case["id"]}
    return reply(s, advice + " " + say(s, "sent"), done=True, result=result)


def turn(sid, text, confidence=1.0, lang_hint="hi"):
    s = SESSIONS.get(sid)
    if not s:
        return {"error": "unknown session"}
    text = (text or "").strip()
    r = s["rec"]
    if confidence is not None and confidence < CONF_MIN or not text:
        r["unclear"] = r.get("unclear", 0) + 1
        s["fails"] += 1
        if s["fails"] >= 2:
            s["fails"] = 0
            return reply(s, say(s, "retry"), options=options_for(s))
        return reply(s, say(s, "retry"))
    s["fails"] = 0
    # Agent 1: language
    lang, script = A.detect_language(text, s["lang"])
    if script == "latin" and lang == s["lang"]:
        script = s["script"]
    s["lang"], s["script"] = lang, script
    r["said"].append(text)
    # Agent 3 first: a danger word anywhere skips the remaining questions.
    dx = A.agent_danger_ex(text)
    danger = dx["found"]
    if dx["negated"]:
        r.setdefault("denied", [])
        r["denied"] = sorted(set(r["denied"] + dx["negated"]))
    if danger:
        r["danger"] = sorted(set(r["danger"] + danger))
        r["danger_uncertain"] = sorted(set(r.get("danger_uncertain", []) + dx["uncertain"]))
        # still capture symptoms and name context so the doctor sees the full picture
        sx = A.agent_symptoms(text)
        r["symptoms"] = sorted(set(r["symptoms"] + sx["symptoms"]))
        if r["name"] is None:
            r["name"] = clean_name(text) or "Unknown"
        return finish(s)
    step = s["step"]
    if step == "name":
        age = A.parse_number(A.normalise(text))
        name = clean_name(text)
        if not name:
            return reply(s, say(s, "retry"))
        r["name"] = name
        if age is None:
            s["step"] = "ask_age"
            return reply(s, say(s, "ask_age"))
        r["age"] = age
        s["step"] = "confirm"
        return reply(s, say(s, "confirm", name=name, age=age), options=["yes", "no"])
    if step == "ask_age":
        age = A.parse_number(A.normalise(text))
        if age is None:
            return reply(s, say(s, "ask_age"))
        r["age"] = age
        s["step"] = "confirm"
        return reply(s, say(s, "confirm", name=r["name"], age=age), options=["yes", "no"])
    if step == "confirm":
        yn = A.parse_yes_no(A.normalise(text))
        if yn is False:
            r["name"], r["age"] = None, None
            s["step"] = "name"
            return reply(s, say(s, "name"))
        s["step"] = "complaint"
        return reply(s, say(s, "complaint"))
    if step == "complaint":
        sx = A.agent_symptoms(text)
        r["symptoms"] = sorted(set(r["symptoms"] + sx["symptoms"]))
        if sx["duration_days"] is not None:
            r["duration_days"] = sx["duration_days"]
        r["pregnant"] = r["pregnant"] or sx["pregnant"]
        r["chronic"] = sorted(set(r["chronic"] + sx["chronic"]))
        r["shivering"] = r["shivering"] or sx["shivering"]
        if not r["symptoms"]:
            s["fails"] += 1
            if s["fails"] >= 2:
                return reply(s, say(s, "complaint"), options=options_for(s, symptoms=True))
            return reply(s, say(s, "retry"))
        s["asked"] = []
        nxt = next_question_step(s)
        s["step"] = nxt
        return ask(s) if nxt != "done" else finish(s)
    if step in ("duration", "breath", "chest", "pregnant", "chronic"):
        if step == "duration":
            d = A.extract_duration_days(text)
            if d is None:
                s["fails"] += 1
                return reply(s, say(s, "duration"), options=["1", "2", "3", "7"]) if s["fails"] >= 2 else reply(s, say(s, "retry"))
            r["duration_days"] = d
        else:
            yn = A.parse_yes_no(A.normalise(text))
            if yn is None:
                s["fails"] += 1
                return reply(s, say(s, step), options=["yes", "no"]) if s["fails"] >= 1 else reply(s, say(s, "retry"))
            key = {"breath": "breathing_trouble", "chest": "chest_pain", "pregnant": "pregnant", "chronic": "chronic"}[step]
            s.setdefault("asked", []).append(key)
            if yn:
                if step == "breath":
                    r["danger"] = sorted(set(r["danger"] + ["breathing_trouble"]))
                elif step == "chest":
                    r["danger"] = sorted(set(r["danger"] + ["chest_pain"]))
                elif step == "pregnant":
                    r["pregnant"] = True
                elif step == "chronic":
                    r["chronic"] = sorted(set(r["chronic"] + ["diabetes/bp"]))
        if r["danger"]:
            return finish(s)
        nxt = next_question_step(s)
        s["step"] = nxt
        return ask(s) if nxt != "done" else finish(s)
    return finish(s)


def ask(s):
    st = s["step"]
    opts = ["yes", "no"] if st in ("breath", "chest", "pregnant", "chronic") else None
    return reply(s, say(s, st), options=opts)


def options_for(s, symptoms=False):
    if symptoms:
        return ["fever", "headache", "cough", "stomach_pain"]
    return {"confirm": ["yes", "no"], "breath": ["yes", "no"], "chest": ["yes", "no"],
            "pregnant": ["yes", "no"], "chronic": ["yes", "no"], "duration": ["1", "2", "3", "7"]}.get(s["step"], [])


def handle(method, path, b=None):
    """Transport-free router. Used by the HTTP server below and by the in-browser (Pyodide) build in docs/."""
    b = b or {}
    path = path.split("?")[0]
    if method == "GET" and path == "/api/cases":
        order = {"red": 0, "amber": 1, "green": 2}
        with LOCK:
            cs = sorted(CASES, key=lambda c: (order[c["level"]], c["time"]))
        return 200, json.dumps(cs)
    if method == "POST" and path == "/api/start":
        lang = b.get("lang", "hi")
        script = "native" if lang in ("hi_dev", "ta", "bn", "te") else "latin"
        base = "hi" if lang == "hi_dev" else lang
        with LOCK:
            s = new_session(base, script)
            s["training"] = bool(b.get("training"))
        return 200, json.dumps(reply(s, say(s, "name")))
    if method == "POST" and path == "/api/turn":
        with LOCK:
            out = turn(b.get("session"), b.get("text", ""), b.get("confidence", 1.0), b.get("lang", "hi"))
        return 200, json.dumps(out)
    if method == "POST" and path == "/api/action":
        with LOCK:
            for c in CASES:
                if c["id"] == b.get("id") and b.get("action") in ACTIONS:
                    c["status"] = "acknowledged" if b["action"] != "raise" else "escalated"
                    c["response"] = ACTIONS[b["action"]] + ((": " + str(b.get("note"))[:200]) if b.get("note") else "")
                    if b["action"] == "raise":
                        c["level"] = "red"
                    audit("doctor", b["action"], c["id"])
                    return 200, json.dumps(c)
        return 404, json.dumps({"error": "no such case"})
    if method == "POST" and path == "/api/status":
        with LOCK:
            for c in CASES:
                if c["id"] == b.get("id"):
                    return 200, json.dumps({"status": c["status"], "response": c["response"], "level": c["level"]})
        return 404, json.dumps({"error": "no such case"})
    if method == "GET" and path == "/api/audit":
        with LOCK:
            return 200, json.dumps(AUDIT)
    if method == "POST" and path == "/api/reset":
        with LOCK:
            audit("user", "all local data deleted")
            seed_cases()
        return 200, json.dumps({"ok": True})
    return 404, json.dumps({"error": "not found"})


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/api/cases", "/api/audit"):
            code, out = handle("GET", path)
            return self.send(code, out)
        files = {"/": "index.html", "/doctor": "doctor.html", "/app.js": "app.js", "/doctor.js": "doctor.js", "/style.css": "style.css",
                 "/manifest.webmanifest": "manifest.webmanifest", "/sw.js": "sw.js", "/icon.svg": "icon.svg"}
        if path in files:
            ctype = {"html": "text/html", "js": "application/javascript", "css": "text/css", "webmanifest": "application/manifest+json", "svg": "image/svg+xml"}[files[path].rsplit(".", 1)[1]]
            with open(os.path.join(STATIC, files[path]), "rb") as f:
                return self.send(200, f.read(), ctype)
        self.send(404, "not found", "text/plain")

    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            b = self.body()
        except Exception:
            return self.send(400, json.dumps({"error": "bad json"}))
        code, out = handle("POST", path, b)
        return self.send(code, out)


def main():
    seed_cases()
    port = int(os.environ.get("PORT", "8080"))
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print("Bol-Doctor running on http://localhost:%d  (doctor view: /doctor)" % port, flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
