# Integration design (one page)

How this plugs into an existing booking platform. No code — design only.

## Flow diagram

```mermaid
flowchart TD
    A[Booking platform: tomorrow's visits] -->|GET /visits?date=tomorrow| B[Calling agent]
    B -->|Twilio/Exotel call, DTMF 1/2/3| C{Customer reply}
    C -->|1 confirm / 3 reschedule| D[Detail agent: Hindi/English -> JSON]
    C -->|2 cancel / no answer / wrong key| E[Decision agent]
    D --> E
    D -->|question| F[RAG over FAQ + price list]
    F -->|not in FAQ| G[Human handoff queue]
    E -->|urgent or vague| G
    E -->|book / free slot| H[Schedule + waiting-list fill]
    H -->|POST /schedule, webhook visit.updated| A
    B -.->|every step traced| I[LangSmith]
    E -.->|transcript + decision log| J[(MongoDB)]
    H -.->|visits, schedule| K[(PostgreSQL)]
```

## APIs (agent service <-> booking platform)
- `GET /api/visits?date=tomorrow&status=booked` — platform gives tomorrow's visits.
- `POST /api/call-responses` — agent saves keypress/status for every call,
  including no-answer and wrong key.
- `POST /api/schedule` — agent sends final technician schedule with one-line reasons.
- `POST /api/human-handoffs` — urgent/vague/unknown cases with transcript attached.

## Webhooks
- Telephony provider -> agent: `call.answered`, `dtmf.received`, `call.no_answer`,
  `call.completed` (with recording/transcript URL).
- Agent -> platform: `visit.confirmed`, `visit.cancelled`, `visit.rescheduled`,
  `slot.freed`, `handoff.created`. Each carries `visit_id` + idempotency key so a
  retried webhook never double-books.

## Database tables
- PostgreSQL: `customers`, `technicians`, `visits`, `waiting_list`,
  `call_responses`, `schedule` with `UNIQUE(technician_id, visit_date, slot)`
  so the same technician slot cannot be booked twice (see `data/schema.sql`).
- MongoDB: `calls` collection — transcript, extracted JSON, decision log, trace
  (see `data/mongo_queries.js`). Document shape varies per call, so no rigid schema.

## Failure handling
- No answer: retry once next morning, then offer the slot to the waiting list.
- Wrong key: replay options once; second wrong key -> human callback.
- Telephony/API failure: queue the call with backoff; never mark a visit
  confirmed without a saved response row.
- Model/extraction failure: fall back to rule parser; if still unclear -> human.
- Duplicate webhook: idempotency key + unique constraint make it a no-op.
- "Do not call me again": set `customers.do_not_call = true`, exclude forever.
- Urgent (burning smell/smoke): safety message immediately + human handoff,
  never left in the normal queue.
