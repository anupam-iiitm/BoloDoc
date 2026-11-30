# Evaluation on synthetic cases

Cases are written by the author (not real patients, not clinician validated). They test the rules, not clinical truth.

## Danger-sign sensitivity (must be flagged)

| Danger sign | Detected | Total | Sensitivity |
|---|---|---|---|
| bleeding | 49 | 49 | 100% |
| breathing_trouble | 77 | 77 | 100% |
| chest_pain | 63 | 63 | 100% |
| newborn_danger | 42 | 42 | 100% |
| poisoning | 28 | 28 | 100% |
| postpartum_bleeding | 21 | 21 | 100% |
| seizure | 56 | 56 | 100% |
| severe_dehydration | 42 | 42 | 100% |
| snakebite | 42 | 42 | 100% |
| stiff_neck | 21 | 21 | 100% |
| stroke_signs | 35 | 35 | 100% |
| suicidal | 49 | 49 | 100% |
| unconscious | 49 | 49 | 100% |

**Overall danger-sign sensitivity: 574/574 = 100.0%**

## By language

| Language | Detected | Total |
|---|---|---|
| bn | 49 | 49 |
| en | 196 | 196 |
| hi | 105 | 105 |
| hi-latin | 175 | 175 |
| ta | 49 | 49 |

## Negation (danger word denied, must NOT be flagged)

Correctly not flagged: 20/20 (specificity 100%)
Hedged mentions still flagged (over-triage by design): 6/6
Denied sign next to a real sign, real sign still flagged: 5/5

## Triage level rules (never below expected level)

22/22 cases at or above the expected level
