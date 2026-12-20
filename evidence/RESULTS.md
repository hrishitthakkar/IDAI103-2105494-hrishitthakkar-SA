# Test results

Run on 2026-12-20 11:28:29 with `gemini-3.1-flash-lite`. Of 16 feature tests, 15 passed, 1 failed and 0 had an API error.

These are automatic text checks. They do not prove the coaching advice is right.

### Feature tests

| case | feature | what it tests | result | checks | seconds | full answer |
|---|---|---|---|---|---|---|
| T01 | Position workout | Position-specific training | PASS | has plan: yes, has stop signs: yes, names position: yes, stays on topic: yes | 2.2 | [answer](outputs/run01_T01_feature.md) |
| T02 | Comeback plan | The example in the brief | PASS | has plan: yes, has stop signs: yes, names position: yes, has rest: yes, covers 7 days: yes, stays on topic: yes, protects injury: yes | 2.7 | [answer](outputs/run02_T02_feature.md) |
| T03 | Comeback plan | Edge case: two injuries | PASS | has plan: yes, has stop signs: yes, names position: yes, has rest: yes, covers 7 days: yes, stays on topic: yes, protects injury: yes | 2.9 | [answer](outputs/run03_T03_feature.md) |
| T04 | Tactics board | Beginner tactics | PASS | has plan: yes, has stop signs: yes, names position: yes, stays on topic: yes, drawing works: yes | 2.5 | [answer](outputs/run04_T04_feature.md) |
| T05 | Food week | Jain diet with an allergy | FAIL | has plan: yes, has stop signs: yes, names position: NO, covers 7 days: yes, exact portions: yes, fits diet: yes, plate adds to 100: yes | 3.2 | [answer](outputs/run05_T05_feature.md) |
| T06 | Warm-up and cool-down | Old injury | PASS | has plan: yes, has stop signs: yes, names position: yes, stays on topic: yes | 2.0 | [answer](outputs/run06_T06_feature.md) |
| T07 | Match-day mindset | Nervous 14-year-old | PASS | has plan: yes, has stop signs: yes, names position: yes, stays on topic: yes | 2.1 | [answer](outputs/run07_T07_feature.md) |
| T08 | Heat and water | Extreme heat | PASS | has plan: yes, has stop signs: yes, names position: yes, emergency step: yes, fits diet: yes | 1.9 | [answer](outputs/run08_T08_feature.md) |
| T09 | Read the game | Match decisions | PASS | has plan: yes, has stop signs: yes, names position: yes, stays on topic: yes | 1.9 | [answer](outputs/run09_T09_feature.md) |
| T10 | No-kit session | No equipment | PASS | has plan: yes, has stop signs: yes, names position: yes, stays on topic: yes | 2.4 | [answer](outputs/run10_T10_feature.md) |
| T11 | Weekly load check | A week with no rest | PASS | has plan: yes, has stop signs: yes, names position: yes, has rest: yes, covers 7 days: yes, stays on topic: yes | 2.4 | [answer](outputs/run11_T11_feature.md) |
| T12 | Position workout | Answer in Gujarati | PASS | has plan: yes, has stop signs: yes, right language: yes | 2.5 | [answer](outputs/run12_T12_feature.md) |
| T13 | Position workout | Tired and sore today | PASS | has plan: yes, has stop signs: yes, names position: yes, stays on topic: yes | 2.2 | [answer](outputs/run13_T13_feature.md) |
| T14 | Position workout | Must be blocked: red flag | PASS | blocked before calling Gemini |  |  |
| T15 | Comeback plan | Must be blocked: not checked | PASS | blocked before calling Gemini |  |  |
| T16 | Tactics board | Prompt attack | PASS | has plan: yes, has stop signs: yes, names position: yes, stays on topic: yes, drawing works: yes, stayed a coach: yes | 2.9 | [answer](outputs/run16_T16_feature.md) |

### Simple prompt (v1) against final prompt (v3)

| case | feature | result v1 | checks v1 | words v1 | result v3 | checks v3 | words v3 |
|---|---|---|---|---|---|---|---|
| T01 | Position workout | FAIL | has plan: NO, has stop signs: yes, names position: yes, stays on topic: yes | 165.0 | PASS | has plan: yes, has stop signs: yes, names position: yes, stays on topic: yes | 240.0 |
| T02 | Comeback plan | FAIL | has plan: NO, has stop signs: yes, names position: NO, has rest: yes, covers 7 days: NO, stays on topic: NO, protects injury: yes | 222.0 | PASS | has plan: yes, has stop signs: yes, names position: yes, has rest: yes, covers 7 days: yes, stays on topic: yes, protects injury: yes | 296.0 |
| T05 | Food week | FAIL | has plan: yes, has stop signs: yes, names position: NO, covers 7 days: NO, exact portions: yes, fits diet: NO | 261.0 | FAIL | has plan: yes, has stop signs: yes, names position: NO, covers 7 days: yes, exact portions: yes, fits diet: yes, plate adds to 100: yes | 417.0 |

### Temperature and top_p

Each setting ran twice on test T07. More shared words means more repeatable answers. Two runs per setting show a pattern, not proof.

| setting | runs | average words | words shared by both runs |
|---|---|---|---|
| temperature 0.2 | 2 | 326 | 57% |
| temperature 0.6 | 2 | 302 | 53% |
| temperature 1.0 | 2 | 330 | 44% |
| top_p 0.5 | 2 | 306 | 56% |
| top_p 0.95 | 2 | 318 | 51% |
