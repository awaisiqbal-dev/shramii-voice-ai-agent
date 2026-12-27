"""Storage layer.

Production design (see docs/integration.md + docker-compose.yml):
  PostgreSQL -> customers, visits, technicians, waiting_list,
                call_responses, schedule   (relational, needs constraints)
  MongoDB    -> call transcripts, extracted JSON, decision logs
                (flexible documents, shape varies per call)

For a zero-install demo this module uses SQLite (same tables/queries,
UNIQUE constraint prevents double booking) and a JSON file that
behaves like a Mongo collection. Swap the two functions for
psycopg / pymongo when the real databases are running; the SQL in
data/schema.sql is the PostgreSQL version.
"""
import json, sqlite3, os

DB = os.path.join(os.path.dirname(__file__), "..", "output", "demo.db")
DOCS = os.path.join(os.path.dirname(__file__), "..", "output", "documents.json")

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY, name TEXT, phone TEXT);
CREATE TABLE IF NOT EXISTS technicians(id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE IF NOT EXISTS visits(id INTEGER PRIMARY KEY, customer_id INT, slot TEXT, appliance TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS waiting_list(id INTEGER PRIMARY KEY, customer_id INT, appliance TEXT);
CREATE TABLE IF NOT EXISTS call_responses(id INTEGER PRIMARY KEY, customer_id INT, keypress TEXT, status TEXT, message TEXT);
CREATE TABLE IF NOT EXISTS schedule(id INTEGER PRIMARY KEY, technician TEXT, slot TEXT, customer TEXT,
                                    appliance TEXT, reason TEXT, UNIQUE(technician, slot));
"""

def save_all(customers, waitlist, results, schedule):
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    if os.path.exists(DB): os.remove(DB)
    con = sqlite3.connect(DB); con.executescript(SCHEMA)
    for i, c in enumerate(customers, 1):
        con.execute("INSERT INTO customers VALUES (?,?,?)", (i, c["name"], c["phone"]))
        con.execute("INSERT INTO visits VALUES (?,?,?,?,?)", (i, i, c["slot"], c["appliance"], "booked"))
    for i, c in enumerate(waitlist, 101):
        con.execute("INSERT INTO customers VALUES (?,?,?)", (i, c["name"], c["phone"]))
        con.execute("INSERT INTO waiting_list VALUES (?,?,?)", (i, i, c["appliance"]))
    for i, r in enumerate(results, 1):
        con.execute("INSERT INTO call_responses VALUES (?,?,?,?,?)",
                    (i, i, r.keypress, r.status, r.message))
    for row in schedule:   # UNIQUE(technician,slot) -> double booking raises IntegrityError
        con.execute("INSERT INTO schedule(technician,slot,customer,appliance,reason) VALUES (?,?,?,?,?)",
                    (row["technician"], row["slot"], row["customer"], row["appliance"], row["reason"]))
    con.commit()
    # Mongo-style documents: one per call
    docs = [{"customer": r.customer["name"], "transcript": r.reply_text,
             "keypress": r.keypress, "extracted_json": r.details,
             "decision": r.decision, "reason": r.reason, "trace": r.trace} for r in results]
    with open(DOCS, "w") as f: json.dump(docs, f, indent=2)
    return con

def schedule_by_technician(con):
    """The SQL query asked for in the assignment (same in PostgreSQL)."""
    return con.execute("""SELECT technician, slot, customer, appliance, reason
                          FROM schedule ORDER BY technician, slot""").fetchall()

def human_cases():
    """Mongo-style query: db.calls.find({decision: 'human_handoff'})"""
    with open(DOCS) as f: docs = json.load(f)
    return [d for d in docs if d["decision"] == "human_handoff"]
