# Voice AI Agent — Appliance Repair Visit Confirmation

A small AI agent system that calls customers, confirms tomorrow's repair
visit, collects details, and builds the technician schedule. Text
simulation (allowed by the assignment); mock data only.

## What it does
- **Calling agent** — "Press 1 to confirm tomorrow's visit, 2 to cancel,
  3 to reschedule." Every response is saved, including no answer and wrong key.
- **Detail agent** — follow-up for confirm/reschedule: appliance problem,
  address landmark, preferred slot. Accepts Hindi or English free text and
  converts it to structured JSON.
- **Decision agent** — builds tomorrow's schedule for 3 technicians from
  10 booked visits, fills freed slots from a 4-customer waiting list, sends
  urgent/unclear cases to a human, one-line reason for every choice.
- **RAG** — answers customer questions from a short FAQ. If the answer is
  not in the FAQ (e.g. exact repair cost), it says so and passes to a human.

## Setup and run (no paid keys needed)
Requires Python 3.10+. No installs needed for the demo:

```bash
python3 main.py              # full demo: 10 calls, schedule, RAG
python3 tests/test_cases.py  # the 8 assignment test cases
```

Outputs land in `output/`: `results.json`, `test_case_results.md`,
`demo.db` (SQLite), `documents.json` (Mongo-style documents).

### Optional: LangGraph / LangChain / LangSmith
```bash
pip install -r requirements.txt
cp .env.example .env   # add OPENAI_API_KEY / LANGSMITH_API_KEY if you have them
```
- With `langgraph` installed, the same three nodes run as a LangGraph
  `StateGraph` with conditional routing and human handoff.
- With `OPENAI_API_KEY` set, detail extraction uses LangChain structured
  output; otherwise a deterministic Hindi/English rule parser returns the
  identical JSON shape.
- With `LANGSMITH_TRACING=true` and a LangSmith key, runs are traced in
  LangSmith. Local example traces: `output/trace_success.json`,
  `output/trace_failure.json`.

### Optional: real databases
`docker compose up` starts PostgreSQL + MongoDB. Schema and the
schedule-by-technician query: `data/schema.sql`. Mongo document shape and
human-handoff query: `data/mongo_queries.js`.

## Why two databases?
- **PostgreSQL** for customers, visits, technicians, waiting list, call
  responses and the final schedule: this data is relational and needs
  guarantees — `UNIQUE(technician, date, slot)` makes double-booking a
  technician slot impossible, and SQL joins answer "tomorrow's schedule
  by technician" directly.
- **MongoDB** for call transcripts, extracted JSON and decision logs:
  every call produces a differently-shaped document (missing landmark,
  extra fields, full trace), so a flexible document store fits better
  than rigid columns. Query example: `db.calls.find({decision:"human_handoff"})`.

The zero-install demo mirrors this exactly: SQLite tables (same schema,
same UNIQUE constraint, same SQL query) plus a JSON document collection.

## Project layout
```
main.py                  demo runner (10 visits, 3 techs, 4 waitlist)
src/agent.py             3 agents + graph routing + RAG
src/db.py                storage (SQLite + documents; Postgres/Mongo design)
tests/test_cases.py      the 8 test cases -> output/test_case_results.md
data/training_examples.jsonl   10 Hindi/English -> JSON samples
data/schema.sql          PostgreSQL schema + schedule query
data/mongo_queries.js    Mongo document + human-handoff query
docs/integration.md      flow diagram + one-page integration design
EXPLAIN.md               plain-language guide to explain every part
```

## Test cases
All 8 assignment cases are implemented and printed by
`python3 tests/test_cases.py`; results in `output/test_case_results.md`.
