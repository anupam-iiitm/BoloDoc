"""Evaluation of the rule engine on the synthetic cases in cases.py. Run: python3 eval/run_eval.py"""
import os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
import agents as A
from cases import *

def run():
    out = {}
    per = collections.defaultdict(lambda: [0, 0]); lang = collections.defaultdict(lambda: [0, 0]); misses = []
    for cat, items in DANGER_POS.items():
        for lg, u in items:
            for p in PREFIXES:
                txt = p + u
                found = A.agent_danger_ex(txt)["found"]
                ok = cat in found or (cat == "seizure" and "convulsion" in found)
                per[cat][0] += ok; per[cat][1] += 1; lang[lg][0] += ok; lang[lg][1] += 1
                if not ok: misses.append((cat, txt, found))
    neg_ok = 0
    neg_fail = []
    for cat, u in NEGATED:
        f = A.agent_danger_ex(u)["found"]
        good = cat not in f
        neg_ok += good
        if not good: neg_fail.append((cat, u, f))
    unc_ok = sum(c in A.agent_danger_ex(u)["found"] for c, u in UNCERTAIN_POS)
    mix_ok = sum(c in A.agent_danger_ex(u)["found"] for c, u in MIXED)
    tri_ok = 0; tri_under = []
    for age, sy, d, preg, ch, exp in TRIAGE:
        lvl, _ = A.triage({"age": age, "symptoms": sy, "duration_days": d, "danger": [], "pregnant": preg, "chronic": ch, "shivering": False})
        if LEVEL[lvl] >= LEVEL[exp]: tri_ok += 1
        else: tri_under.append((age, sy, exp, lvl))
    n = sum(v[1] for v in per.values())
    return dict(per=per, lang=lang, misses=misses, n=n, neg=(neg_ok, len(NEGATED), neg_fail), unc=(unc_ok, len(UNCERTAIN_POS)),
                mix=(mix_ok, len(MIXED)), tri=(tri_ok, len(TRIAGE), tri_under))

def report(r):
    L = ["# Evaluation on synthetic cases", "",
         "Cases are written by the author (not real patients, not clinician validated). They test the rules, not clinical truth.", "",
         "## Danger-sign sensitivity (must be flagged)", "", "| Danger sign | Detected | Total | Sensitivity |", "|---|---|---|---|"]
    tot_ok = 0
    for c, (a, b) in sorted(r["per"].items()):
        L.append("| %s | %d | %d | %.0f%% |" % (c, a, b, 100 * a / b)); tot_ok += a
    L += ["", "**Overall danger-sign sensitivity: %d/%d = %.1f%%**" % (tot_ok, r["n"], 100 * tot_ok / r["n"]), "",
          "## By language", "", "| Language | Detected | Total |", "|---|---|---|"]
    for lg, (a, b) in sorted(r["lang"].items()): L.append("| %s | %d | %d |" % (lg, a, b))
    nk, nt, nf = r["neg"]
    L += ["", "## Negation (danger word denied, must NOT be flagged)", "", "Correctly not flagged: %d/%d (specificity %.0f%%)" % (nk, nt, 100 * nk / nt),
          "Hedged mentions still flagged (over-triage by design): %d/%d" % r["unc"],
          "Denied sign next to a real sign, real sign still flagged: %d/%d" % r["mix"],
          "", "## Triage level rules (never below expected level)", "", "%d/%d cases at or above the expected level" % r["tri"][:2], ""]
    if r["misses"]:
        L += ["## Known misses (sensitivity gaps)", ""] + ["- %s: `%s` -> %s" % m for m in r["misses"][:40]] + [""]
    if nf: L += ["## Negation false alarms", ""] + ["- %s: `%s` -> %s" % m for m in nf] + [""]
    if r["tri"][2]: L += ["## Triage under-calls", ""] + ["- age %s %s expected %s got %s" % m for m in r["tri"][2]] + [""]
    return "\n".join(L)

if __name__ == "__main__":
    r = run(); txt = report(r); print(txt)
    open(os.path.join(os.path.dirname(__file__), "RESULTS.md"), "w").write(txt)
