# Clinical rules and their basis

**Status: written by the author from public guidance families. NOT reviewed or signed off by a clinician. Not validated on patients.**
Every rule is shown to the doctor with its reason. Treat this file as the review checklist for the clinical-review step in the launch plan.

## Design
- Rule-based (no LLM). Same input always gives the same output, and every red/amber/green decision shows the rule that fired.
- Over-warns on purpose: hedged words ("maybe chest pain") still raise the flag; unclear speech never gives green; unknown symptoms never give green.
- Negation is handled ("seene me dard nahi hai" does not raise chest pain). Denied signs are recorded so the doctor can see them.
- Extra rules: infants under 2 months with fever, pregnancy with warning symptoms (pre-eclampsia pattern), TB screening (cough over 2 weeks), high-BP history with headache and dizziness, age bands.

## Danger signs and rule source (guidance family, not a quotation)
| Danger sign | Source family |
|---|---|
| breathing_trouble | WHO/IMNCI danger sign family: difficult or fast breathing |
| chest_pain | WHO adult emergency triage family: chest pain |
| bleeding | WHO danger signs: heavy or abnormal bleeding |
| postpartum_bleeding | WHO maternal danger sign family: bleeding after delivery (ASHA/HBNC) |
| unconscious | WHO/IMNCI general danger sign: unconscious or lethargic |
| seizure | WHO/IMNCI general danger sign: convulsions |
| convulsion | WHO/IMNCI general danger sign: convulsions |
| snakebite | India national snakebite guidance family: any bite is an emergency |
| severe_dehydration | IMNCI dehydration signs: sunken eyes, no urine, unable to drink |
| newborn_danger | NHM HBNC newborn danger sign family: not feeding, cold, jaundice, umbilical pus |
| suicidal | Mental health emergency: refer now; Tele-MANAS 14416 |
| stiff_neck | WHO/IMNCI: fever with stiff neck, possible meningitis |
| stroke_signs | Stroke warning signs: facial droop, one-sided weakness, slurred speech |
| poisoning | Poisoning emergency: any ingestion of poison or pesticide |

## Sources to check against (public)
- WHO IMNCI (Integrated Management of Childhood Illness) danger signs
- NHM Home Based Newborn Care (HBNC) guidelines for ASHA
- NHM ASHA training modules (maternal danger signs)
- Tele-MANAS 14416 national tele-mental-health helpline; 108 emergency ambulance; 102 maternal and child transport

## Known limits
- Keyword matching on speech-to-text output. Misrecognised speech or unseen dialect words will be missed.
- No vitals in the triage yet (temperature, SpO2, BP are on the roadmap).
- See eval/RESULTS.md for the synthetic test numbers and their caveats.
