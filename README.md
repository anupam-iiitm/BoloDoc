# Bol-Doctor (बोल-डॉक्टर)

**A voice-first health intake and triage helper for India's ASHA workers.**
Built for the Wispr Flow x Scaler "India Runs on Voice" hackathon, Round 2, theme: *Healthcare access*.

The ASHA worker taps one mic button and talks to the patient in Hindi, Tamil, Bengali or English (Hinglish works).
Bol-Doctor asks 3 to 6 short spoken questions, builds a structured record, shows a colour
(red = see a doctor today, amber = health centre this week, green = rest at home), reads the advice back aloud
in the patient's language, and sends a one-line summary to a doctor dashboard with red cases on top.

**It never diagnoses.** It routes and records. A doctor confirms every case.

**Live demo:** https://anupam-iiitm.github.io/BoloDoc/ (the same Python backend runs in your browser via Pyodide, hosted free on GitHub Pages; allow ~10 s on first load). Doctor view: https://anupam-iiitm.github.io/BoloDoc/doctor.html
**Pitch deck:** [BolDoctor_Pitch_Deck.pdf](BolDoctor_Pitch_Deck.pdf)

## Run it (no keys, no accounts)

```bash
docker compose up --build
```

Open http://localhost:8080 (worker app) and http://localhost:8080/doctor (doctor view).

No Docker? It is plain Python 3 standard library, nothing to install:

```bash
cd app && python3 server.py        # then open http://localhost:8080
python3 -m unittest discover -s tests
```

There are **no API keys and no environment variables to set.** Speech uses the browser's built-in
Web Speech API (use Chrome or Edge for microphone input). If the browser has no speech recognition,
the typed box works the same way, and the "Demo patients" buttons play a scripted conversation so
you can see the full flow without a microphone.

## The flow (one core flow, end to end)

1. Worker picks a language and taps **New patient**. App says (and shows): "Naam aur umar bataiye."
2. Patient: "Savitri Devi, paintalis saal." App repeats back: "Savitri Devi, 45 saal. Theek hai?" (confirms numbers).
3. App: "Kya taklif hai?" Patient: "do din se bukhar hai, sar me dard, chakkar jaisa lagta hai."
4. App asks only what it still needs: breathing, chest pain, pregnancy, sugar or BP. Anything already said is not asked again.
5. App builds the record and shows the triage colour with the reasons, reads the advice aloud, and sends it to `/doctor`.

If a **danger word** is heard at any point (chest pain, breathing trouble, blood, unconscious, fits), the remaining
questions are skipped and the case goes straight to red.

## Agents

Four small cooperating agents in `app/agents.py`, each one function with one job. All rule-based, so it runs offline and every decision is explainable.

| Agent | Job |
|---|---|
| Language agent | Detect language and script, including Hinglish (Hindi in Latin letters), normalise digits |
| Symptom agent | Extract symptoms, duration, pregnancy, sugar/BP, from free speech in 5 languages |
| Danger agent | Red-flag words and the triage rules; tuned to over-warn, never to under-warn |
| Advice agent | Short spoken advice in the patient's language, always ending with "the doctor will confirm" |

`app/server.py` runs the question flow (a small state machine) and the doctor case list.
The front end (`app/static/`) is plain HTML and JavaScript.

## Noise, accents and mixed languages

- Speech recognition returns a **confidence** per answer. Below 0.45 the app says "dobara bataiye" and asks again. After two failures it shows large tap buttons (yes / no, 1 / 2 / 3 / 7 days, common symptoms).
- Every number (age, days) is repeated back for confirmation.
- Dialect and variant words are in the lexicon ("bukhar", "jwaram", "jor"), Hinglish and native script both work, and a sentence that mixes English and Hindi ("mujhe fever hai aur sar me dard") is understood.
- Every spoken line is also shown as large text, and the worker can always type.

## What it depends on

- A browser with the Web Speech API for microphone input and spoken replies (Chrome or Edge). Quality of regional-language recognition depends on the browser and the network.
- Nothing else. No cloud service, no database, no keys. Cases are held in memory for this prototype.

## Honest limits

- This is a **prototype**. The triage rules are simple, hand-written and **not clinically validated**. A real pilot needs review by doctors and an ASHA-programme clinical lead before any use with patients.
- The vocabulary covers common symptoms in Hindi, Tamil, Bengali, English and Hinglish. Telugu and Marathi are next.
- Cases live in memory, so they are lost on restart. A launch version needs a store with consent and privacy controls.

## What is built vs roadmap

Built and tested (`python3 -m unittest discover -s tests`, 18 tests):
- Negation- and uncertainty-aware danger-sign detection in Hindi, Hinglish, Tamil, Bengali, English, with 13 danger-sign classes (see `CLINICAL_RULES.md`); every decision shows its reason and rule family.
- Fail-safe: unclear speech and unknown symptoms never give green.
- Verbal-consent gate, delete-all button, in-memory audit log, no data leaves the server (`PRIVACY.md`).
- Doctor dashboard with one-tap actions (acknowledge, will call, refer 108, come today, raise to red) that show back on the ASHA's screen (closed loop).
- Optional alert webhook for red cases (`ALERT_WEBHOOK_URL`, off by default; the app starts with no keys).
- Installable web app shell (manifest and service worker): screens reopen without network. Speech recognition still needs internet in most browsers.
- Evaluation script `python3 eval/run_eval.py` with per-sign sensitivity on author-written synthetic cases (`eval/RESULTS.md`). These numbers test the rules, not clinical truth.

Also built: red-result screen with Call 108 / 102 buttons, follow-up date on amber/green, training-mode flag for demo patients.

Roadmap, NOT built (access-control design in `ACCESS_CONTROL_DESIGN.md`: roles, OTP login, scoped permissions, immutable audit; separate landing/app/admin routes; confirmation cards and Back/Edit per step; supervisor and admin screens): encrypted offline storage and sync queue, worker login, vitals entry (SpO2, BP, glucose, MUAC), FHIR-lite export, ABDM/HMIS/RCH integration, supervisor analytics, more languages (Telugu, Marathi), real SMS/WhatsApp gateway, clinician validation.

## Launch plan

1. **Weeks 1 to 4:** clinical review of the rules with 2 doctors and an ASHA supervisor; widen vocabulary from recorded village speech (with consent); add Telugu and Marathi.
2. **Weeks 5 to 8:** pilot with about 50 ASHA workers in two districts, one Hindi-speaking and one Tamil-speaking, covering roughly 50,000 residents.
3. **Pilot measures:** time from first complaint to a doctor seeing a red case; share of records that are complete; agreement between the app's colour and the doctor's judgement on a sample of 200 cases, with every missed red case reviewed by hand; share of workers still active after week 4.
4. **Then:** offline-first mode, a speech model that handles dialects better, and integration with the state health programme's records.

## Repo layout

```
app/agents.py        the four agents (language, symptoms, danger, advice)
app/server.py        question flow, doctor case list, HTTP routes (standard library only)
app/static/          worker app, doctor dashboard, PWA manifest and service worker
eval/                synthetic labelled cases and sensitivity report
PRIVACY.md, CLINICAL_RULES.md
tests/               unit tests for triage rules, languages, low-confidence handling
Dockerfile, docker-compose.yml
```

## Author

Anupam Shukla, ABV-IIITM Gwalior. GitHub: https://github.com/anupam-iiitm
The multi-agent approach follows an earlier project, Medico Assist (multi-agent, LangGraph).


## Live demo build

`sh build_pages.sh` regenerates `docs/` (served by GitHub Pages). `docs/py/` holds copies of `app/agents.py` and `app/server.py`; `pybridge.js` loads them into Pyodide and routes `/api/*` calls to `server.handle()`. The doctor view reads cases from `localStorage`, so open it in the same browser.


**Source for the ASHA count:** about 10.29 lakh ASHAs, Press Information Bureau, Ministry of Health and Family Welfare release (PRID 2045385): https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2045385&lang=2&reg=3
