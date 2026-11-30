# Access control design (NOT implemented in this prototype)

Today the prototype has **no login and no roles**. Anyone who opens /doctor sees all cases. That is fine for a demo with synthetic patients and **not acceptable for real patient records**. This file is the design for the next step, not a description of working code.

## Roles (least privilege, default deny)
| Role | Can | Cannot |
|---|---|---|
| ASHA | create patients, voice intake, see and edit own records until a doctor confirms | see other ASHAs' patients, change a doctor's decision, see doctor internal notes |
| Doctor | read cases in assigned area, advise / refer / call / mark resolved / ask for more info | edit rules, manage users |
| Supervisor (ANM/PHC) | block-level aggregate data, assign ASHAs, reports | override an individual clinical decision |
| Admin | users, roles, language and rule settings, audit logs | read patient clinical data by default |

## Permission model
resource + action + scope, for example `case:read` scope=assigned_area, `case:advise` Doctor only, `audit:read` Admin only. Scope is row-level: own village, block or PHC.

## Rules to enforce on the server (not just hide in the UI)
- Every API route checks role and scope. Default deny.
- Record limited to the assigned ASHA and assigned doctor. Emergency break-glass access asks for a reason and is logged.
- Immutable audit log: who, when, what, which record.
- Login: phone OTP for ASHA; OTP or password plus 2FA for doctor. Quick user switch on shared phones, auto-logout, session timeout, device binding.
- Consent flag stored with each record; data minimisation both ways; soft delete and a retention policy aligned to DPDP Act 2023.

## Doctor loop and escalation (next)
Status Sent -> Seen -> Acted, and automatic escalation to a second doctor or supervisor if no reply in X minutes.

## Order of work
1. OTP login and four roles. 2. Role-based routes (/app, /doctor, /admin). 3. Server-side permission checks and data scoping. 4. Immutable audit log. 5. Response loop with status tracking and escalation. 6. Supervisor dashboard.

## What exists today toward this
Consent gate, delete-all, in-memory audit log, doctor one-tap response shown to the ASHA, training-mode flag on demo cases.
