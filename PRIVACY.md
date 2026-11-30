# Privacy, consent and data handling (prototype)

- **Consent first:** the worker app requires a tick that the patient or family agreed, in their own language, before a new record starts.
- **Minimal data:** name, age, symptoms, danger signs, what was said. No phone number, Aadhaar or address.
- **Storage:** cases live only in the server's memory (Docker/local build) or in the browser's localStorage (live demo). Nothing is sent to any third party by default.
- **Delete:** the "Delete all data" button on the worker app clears every case. Restarting the server also clears them.
- **Audit log:** the server keeps a short in-memory log of who did what (case created, doctor action, data deleted) without patient speech. `GET /api/audit`.
- **Alerts:** an optional webhook (`ALERT_WEBHOOK_URL`) can post red cases to a chat or SMS gateway you control. Unset by default.
- **Browser speech:** voice recognition in Chrome is done by the browser vendor's speech service, so audio may leave the device. Typed input avoids this.
- **DPDP Act 2023:** this prototype is built with consent, purpose limitation, minimisation and deletion in mind. It is NOT certified or audited for DPDP compliance. A pilot needs a legal review, encrypted storage, role-based login, retention rules and a data-processing agreement.
