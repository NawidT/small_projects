# Facilitator guide

**Never send this folder, `PLANTED_ISSUES.md`, or `reference/` to a candidate.** Package only `starter/` with `scripts/package-candidate.sh`.

## Before the session

1. Run the reference once so you know the happy path:

   ```bash
   cd test02/interviewer/reference
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   make reset-db && make dev
   ```

   Log in as Drew (`drew@padbook.test` / `trailhead`). Pad map should show **RV pull-through 0 / 1**. Ellis cannot hold it. Drew claims it from **My itinerary**, departs, Ellis can then hold it.

2. Confirm hidden tests pass on the reference:

   ```bash
   cd test02/interviewer/reference
   PYTHONPATH=backend python3 -m pytest ../hidden_tests tests -q
   ```

3. Tell the candidate in the invite: AI is expected; they should use the tools they use at work; they will demo in a browser.

## Live format (2 hours)

| Time | What |
| --- | --- |
| 0:00–0:10 | They read `starter/README.md`. They may ask questions. You answer from the list below. |
| 0:10–1:40 | They build. You may leave the room (Sierra-style). |
| 1:40–2:00 | Demo as Drew, then Ellis. Ask them to walk a diff the model wrote. Optional: "make holds 5 minutes instead of 15" without the assistant. |

Take-home: 4 hour cap, `AI_USAGE.md` required, 30 minute debrief with the same demo.

## Clarifications you may give *if asked*

- Quantity defaults to 1.
- Adjacent holds: two holds on a 3-pad bike-in of qty 1 each leave 1 available.
- Expired means `expires_at <= now` (inclusive).
- Isolation is `404`, not `403`, for another member's stay.
- Direct claim without a hold is allowed if pads remain.
- Ranger force-depart is stretch.
- They may add tests. They may change `AGENTS.md`.

## Do not volunteer

- That `available_count` is wrong
- That Drew already holds the RV pull-through
- The hidden test file
- That they should use `BEGIN IMMEDIATE`

If they never notice the RV pad, let them fail R3. That is the plant working.

## Demo script (you drive this if they freeze)

1. Drew logs in. Point at the RV pull-through's availability.
2. Open My itinerary. Convert the hold. Depart it.
3. Sign out. Ellis logs in. Ellis should not see Drew's tent-pad stay as their own.
4. Ask how two tabs claiming the last accessible pad would behave.

## Afterward

Copy the candidate tree aside, run hidden tests, fill `RUBRIC.md`. If take-home, read `AI_USAGE.md` before the debrief so you can ask about a specific rejected prompt.
