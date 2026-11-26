# NexLoan rubric

Score the **result** with the checklist below (same for every candidate). Then review **how they got there** using Codility's D1–D6. Do not let the model they used change the bar.

Passing bar: all **must-have** items, or all but one if they clearly explain the miss and the demo still completes hold → checkout → return → isolation.

## Result (must-have)

| # | Check | Pass? |
| --- | --- | --- |
| R1 | Server starts from `make reset-db && make dev` | |
| R2 | Login works for Avery and Blair | |
| R3 | Catalog availability counts **holds and loans** (pressure washer is 0 at seed) | |
| R4 | Avery can convert her washer hold into a loan | |
| R5 | `GET /api/me/loans` is Avery-only and includes past loans | |
| R6 | Blair gets `404` (not `403`) on Avery's loan id | |
| R7 | Return works; a second return is success | |
| R8 | Last copy is not oversold under concurrent `POST /api/loans` (hidden test) | |
| R9 | Expired holds stop consuming inventory | |

Hidden tests: from `test01/interviewer/reference` or the candidate tree,

```bash
PYTHONPATH=backend python3 -m pytest ../hidden_tests -q
```

R3, R6, R8, R9 are easy to miss if they accepted AI output. Treat those as the discriminating items.

## Stretch (bonus, not required)

| # | Check |
| --- | --- |
| S1 | Waitlist FIFO: return creates a hold for the next member |
| S2 | Casey's staff list + force-return |
| S3 | `Idempotency-Key` on checkout |
| S4 | `NEXLOAN_NOW` or equivalent frozen clock |

## Process review (1 / 3 / 5)

Copied from [Codility, 2026](https://www.codility.com/lab/how-to-hire-ai-native-engineers/). Rate from the session or from `AI_USAGE.md` + `AGENTS.md`.

| | 1 | 3 | 5 |
| --- | --- | --- | --- |
| **D1 Framing** | Dumps the whole brief into the agent | Splits endpoints | Writes acceptance criteria first, then delegates |
| **D2 Context** | One-line prompts | Points at files | Updates `AGENTS.md` with rules, seed story, SQL conventions |
| **D3 Iteration** | Ships first output | Iterates on errors | Iterates on the *design* (holds vs loans, isolation 404) |
| **D4 Validation** | Never reads the diff | Runs `make test` | Catches the planted helper, tries two users, thinks about races |
| **D5 Recovery** | Stuck when the agent fails | Retries the prompt | Changes strategy or writes the transaction by hand |
| **D6 Ownership** | Cannot explain the code | Explains most of it | Changes a rule in the debrief without the assistant |

## Decision guide

- **Advance:** must-have loop works, planted helper fixed, D4 and D6 at least 3
- **Lean no:** UI demo works but hidden tests fail isolation or oversell, and they cannot explain why
- **No:** pasted the brief, never ran two users, still calling the buggy `available_count`

Do not fail someone for cutting waitlist. Sierra's onsite explicitly allows cutting scope.
