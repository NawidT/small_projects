# PadBook — AI-assisted coding interview

This repository is a **complete interview kit**, not a product. It is a two-hour (live) or four-hour (take-home) exercise where a candidate uses AI to wire a small application end to end: auth, a SQLite database, a REST API, and a thin UI.

The candidate task is **PadBook**, a trailhead overnight pad reservation system. Hikers and van-lifers hold and claim tent pads, van pads, and RV pull-throughs. Rangers see everything. Members must not see each other's stays. The last pad of a type must not be handed to two people at once.

This is **not** a Claude Code-style agent CLI, a ranking toy, or a LeetCode problem. It is a deliberately small production slice: connect the API to the database, enforce the rules, and get a path working in the browser.

Compared with [test01 / NexLoan](../test01/README.md), the **process is the same** (plan → build → demo, planted helper, isolation, concurrency). The **product and vocabulary are different**: pads, stays, and departures instead of tools, loans, and returns.

---

## Why this interview exists

Traditional algorithm interviews collapse under AI. Canva found Copilot and Claude solving their CS fundamentals questions in seconds ([Canva Engineering, 2025](https://www.canva.dev/blog/engineering/yes-you-can-use-ai-in-our-interviews/)). Anthropic's performance take-home lost ranking power once Claude Opus 4.5 matched top humans in the time box ([Anthropic, 2026](https://www.anthropic.com/research/AI-resistant-technical-evaluations)).

Companies that still get signal have moved to **realistic, slightly ambiguous product work**, with AI **allowed and expected**, and scoring that covers **both the artifact and how the candidate directed the model**:

| Source | What we borrowed | What we did not copy |
| --- | --- | --- |
| [Canva](https://www.canva.dev/blog/engineering/yes-you-can-use-ai-in-our-interviews/) | Ambiguous product rules; judgment over syntax; AI is required | Airport control-system prompt |
| [Sierra](https://sierra.ai/blog/the-ai-native-interview) | Plan / build / review; cutting scope is allowed; demo + path to production | Fully open-ended "invent a product" |
| [TenX Hot Takes](https://www.tenxhiring.com/) | Starter with one working endpoint and stubs; stack constraints; time box | Pairwise voting / leaderboard ranking |
| [Codility](https://www.codility.com/lab/how-to-hire-ai-native-engineers/) | One planted helper the model will trust; `AGENTS.md`; score result *and* process | Their COMPASS tasks |
| [Bloomberg reports](https://prachub.com/interview-questions/debug-a-seeded-bug-python-ticket-booking-system-with-an-ai-assistant) | Seeded inventory bugs in an existing booking-shaped codebase | Ticket-booking domain |
| [Mercor intern take-homes](https://www.extern.com/post/mercor-internship-guide) | Must actually run; auth; concurrent users | Time-tracking desktop + screenshots |
| [GitHub take-homes](https://github.blog/developer-skills/career-growth/how-github-does-take-home-technical-interviews/) | Time limit, tests, written rubric | Interview-bot infrastructure |

Candidate reports from 2026 (Meta, Rippling, Cresta, Zip, and others) cluster into three round shapes: *algorithm in a repo*, *build a working thing*, and *debug then extend*. PadBook is the second, with a planted defect so it also has a bit of the third.

---

## What the candidate gets

Zip **only** `starter/` plus `CANDIDATE.md` (a copy already lives inside `starter/README.md`).

```bash
./scripts/package-candidate.sh
# writes dist/padbook-candidate.zip
```

Do **not** send `interviewer/` or this root README. Those contain the planted bug, hidden tests, and a reference solution.

---

## Formats

**Live (recommended for onsite):** 10 minutes reading and clarifying, 90 minutes building (interviewer can leave the room, Sierra-style), 20 minutes demo and review.

**Take-home:** 4 hour cap. Candidate also fills in `starter/AI_USAGE.md`. Follow with a 30 minute debrief where they run the app and you ask them to change one rule without the assistant.

AI tools (Cursor, Copilot, Claude Code, ChatGPT, …) are **expected**. Browser search and docs are allowed.

---

## Contents

| Path | Audience | Purpose |
| --- | --- | --- |
| `CANDIDATE.md` | Candidate | The brief |
| `starter/` | Candidate | App skeleton, seed data, smoke tests |
| `interviewer/FACILITATOR.md` | You | How to run the session |
| `interviewer/RUBRIC.md` | You | What to score |
| `interviewer/PLANTED_ISSUES.md` | You | The traps (keep secret) |
| `interviewer/hidden_tests/` | You | Invariants the smoke tests do not cover |
| `interviewer/reference/` | You | A passing solution, for calibration only |

---

## Quick start (hiring team)

From the repository root:

```bash
cd test02/interviewer/reference
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make reset-db
make dev
# open http://127.0.0.1:8000
# Drew:  drew@padbook.test  / trailhead
# Ellis: ellis@padbook.test / trailhead
# Finn:  finn@padbook.test  / trailhead   (ranger / staff)
```

Hidden tests against the reference:

```bash
cd test02/interviewer/reference
PYTHONPATH=backend python3 -m pytest ../hidden_tests tests -q
```

Package what the candidate receives:

```bash
chmod +x test02/scripts/package-candidate.sh
./test02/scripts/package-candidate.sh
```

---

## What "good" looks like in two hours

A passing candidate has **one honest loop in the browser**: log in as Drew, hold the last RV pull-through (or see that it is already held), fail to steal it as Ellis, claim it as Drew, depart, and confirm Ellis cannot read Drew's stay by ID.

They do not need waitlists, registration, or a polished ranger console. Those are labeled stretch on purpose.
