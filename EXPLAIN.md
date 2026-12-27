# Explain-it guide (20-minute review)

Plain words. Read this, run the demo once, and you can explain every part.

## One-line summary
"The system calls tomorrow's 10 customers, confirms or cancels each visit,
collects problem/landmark/time as JSON, then builds a schedule for
3 technicians, fills freed slots from the waiting list, and sends urgent
or unclear cases to a human — with a reason for every decision."

## The three agents (src/agent.py)
1. **Calling agent** (`calling_agent`): plays "Press 1 confirm, 2 cancel,
   3 reschedule". Saves every outcome: 1, 2, 3, wrong key, no answer,
   and "do not call me again".
2. **Detail agent** (`detail_agent` + `parse_details`): for confirm/
   reschedule, turns Hindi/English text like "Fridge thanda nahi kar raha,
   near City Mall, subah 9 baje" into JSON: appliance, problem, landmark,
   preferred_slot, urgent, vague, language. With an OpenAI key it uses
   LangChain structured output; without a key a rule parser gives the
   same JSON, so the demo never depends on a paid API.
3. **Decision agent** (`decision_agent`): book if slot free, offer next
   slot if full, free the slot on cancel, retry on no-answer/wrong-key,
   human handoff if urgent (burning smell) or vague ("sometime after
   lunch, maybe"), remove from call list on "do not call". Every branch
   writes a one-line reason.

## Graph (LangGraph)
State is one object (`State`) carried node to node:
calling -> conditional route -> detail (only confirm/reschedule) ->
decision -> end. Human handoff is a decision outcome, not a crash.
If `langgraph` is installed the same nodes run inside LangGraph's
`StateGraph`; otherwise a small built-in runner follows identical
routing so anyone can run it with zero installs. Say exactly that —
do not claim LangGraph ran if it was not installed.

## RAG
`FAQ` list + `rag_answer`: keyword-overlap retrieval over a short FAQ.
Exact repair cost is deliberately not in the FAQ, so "How much will
the repair cost?" returns "I don't have that information" + human
handoff. That is the honest behaviour the assignment asks for.

## Databases (src/db.py, data/)
- PostgreSQL design: customers, visits, technicians, waiting_list,
  call_responses, schedule. `UNIQUE(technician, date, slot)` = a
  technician slot can never be double-booked. SQL query lists
  tomorrow's schedule by technician.
- MongoDB design: one document per call — transcript, extracted JSON,
  decision, reason, trace. Query `find({decision:"human_handoff"})`.
- Demo mirrors both with SQLite + JSON file so it runs anywhere;
  `docker-compose.yml` starts the real databases.

## Schedule building (build_schedule)
Confirmed visits get the first free technician for their slot.
Cancelled/no-answer slots are freed, then waiting-list customers
fill freed slots first. A (technician, slot) pair is used once only.

## The 8 test cases (tests/test_cases.py)
1. Press 7 -> invalid, replay options. 2. No answer -> retry, then
waitlist. 3. Press 1 then "not be home" -> switched to reschedule.
4. "Sometime after lunch, maybe" -> vague -> human. 5. Full slot ->
offer next free slot. 6. Burning smell -> urgent safety message +
human now. 7. Repair cost -> not in FAQ -> human. 8. "Do not call
me again" -> removed from call list.

## Likely questions
- "Why two databases?" Relational guarantees vs flexible documents (above).
- "What if the model fails?" Rule-parser fallback; still unclear -> human.
- "Real calls?" Text simulation per assignment; Twilio/Exotel webhooks
  in docs/integration.md; call only own/consented numbers.
- "LangSmith?" Tracing env vars in .env.example; local success/failure
  trace JSON in output/ until a LangSmith key is added.
- "Fine-tuning?" Not required; 10 JSONL examples in data/ show the format.
