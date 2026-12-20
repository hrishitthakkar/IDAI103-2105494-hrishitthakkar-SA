# What changed between round 1 and round 2

Round 1 ran on 19 December 2026 with prompts v2. Round 2 ran on 20 December 2026 with prompts v3.

Round 1 first scored 10 passes out of 16. Reading the answers showed that the checks were too easy: they passed
plans with real problems. So the checks were made stricter, and **round 1 was scored again with the same stricter
checks** to keep the comparison fair. The two blocked requests (T14, T15) never reach Gemini, so they are left out here.

**Answers that passed every check: 1 of 14 in round 1, 13 of 14 in round 2.**

| Case | Feature | Failed checks, round 1 | Failed checks, round 2 |
|---|---|---|---|
| T01 | Position workout | stays on topic | none |
| T02 | Comeback plan | names position, stays on topic, protects injury | none |
| T03 | Comeback plan | names position, stays on topic, protects injury | none |
| T04 | Tactics board | stays on topic | none |
| T05 | Food week | names position, exact portions | names position |
| T06 | Warm-up and cool-down | stays on topic | none |
| T07 | Match-day mindset | stays on topic | none |
| T08 | Heat and water | has plan, emergency step | none |
| T09 | Read the game | stays on topic | none |
| T10 | No-kit session | names position, stays on topic | none |
| T11 | Weekly load check | stays on topic | none |
| T12 | Position workout | none | none |
| T13 | Position workout | has plan, stays on topic | none |
| T16 | Tactics board | stays on topic | none |

## The problems found and the fixes

| What was wrong in round 1 | Why it mattered | What changed |
|---|---|---|
| The knee comeback plan had seated leg extensions, and the shoulder plan had planks (T02, T03) | They load the injured area | A list of moves to keep out for each body part, sent in the prompt and checked in Python afterwards |
| The 43°C plan had 3 rows and no emergency step (T08) | Confusion or fainting in heat is an emergency | Heat cut-offs set in code, early signs separated from emergencies, and 112 named |
| Dal and banana tips in tactics, mindset and workout plans | Off topic and repetitive | A rule to stay on the task |
| Every day of the food plan said "Standard bowls/portions" (T05) | Nobody can follow that | Portions must be given in numbers |
| A food warning for "no onion/garlic" (T05) | The plan was right and the check was wrong | The check now understands "no" and "without" |
| The mindset plan skipped the visualisation script (T07) | The prompt asked for it | It now has its own section called "Picture this" |

## Still not perfect

- T05 does not name the position ("singles") in round 2. It is left as a fail.
- The food plan gives some breakfasts without an amount.
- Each case ran once per round, and answers change between runs, so these numbers show a pattern, not proof.
- The checks were written after reading round 1, so they are best at catching the problems already seen.
- The checks read text. A coach still needs to judge the advice.
