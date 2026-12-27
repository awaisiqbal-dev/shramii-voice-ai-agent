"""Run the full demo: 10 visits, 3 technicians, 4 waiting-list customers,
then the 8 assignment test cases. Usage: python3 main.py"""
import json, sys
sys.path.insert(0, "src")
from agent import run_case, build_schedule, rag_answer
from db import save_all, schedule_by_technician, human_cases

CUSTOMERS = [  # mock data only
    {"name": "Asha",  "phone": "+91-9000000001", "slot": "09:00", "appliance": "refrigerator"},
    {"name": "Ravi",  "phone": "+91-9000000002", "slot": "09:00", "appliance": "air conditioner"},
    {"name": "Meena", "phone": "+91-9000000003", "slot": "11:00", "appliance": "washing machine"},
    {"name": "Kiran", "phone": "+91-9000000004", "slot": "11:00", "appliance": "geyser"},
    {"name": "Arjun", "phone": "+91-9000000005", "slot": "13:00", "appliance": "microwave"},
    {"name": "Priya", "phone": "+91-9000000006", "slot": "13:00", "appliance": "television"},
    {"name": "Vikram","phone": "+91-9000000007", "slot": "15:00", "appliance": "refrigerator"},
    {"name": "Sana",  "phone": "+91-9000000008", "slot": "15:00", "appliance": "air conditioner"},
    {"name": "Rohan", "phone": "+91-9000000009", "slot": "17:00", "appliance": "washing machine"},
    {"name": "Divya", "phone": "+91-9000000010", "slot": "17:00", "appliance": "geyser"},
]
WAITLIST = [
    {"name": "Nikhil", "phone": "+91-9000000011", "appliance": "refrigerator"},
    {"name": "Anita",  "phone": "+91-9000000012", "appliance": "air conditioner"},
    {"name": "Manoj",  "phone": "+91-9000000013", "appliance": "microwave"},
    {"name": "Rekha",  "phone": "+91-9000000014", "appliance": "television"},
]
# Simulated replies for the 10 booked visits
REPLIES = [("1", "Fridge thanda nahi kar raha, near City Mall, subah 9 baje"),
           ("1", "AC cooling is weak, near Lake Park, 9 am"),
           ("2", ""), ("1", "Geyser paani garam nahi karta, paas Railway Station, 11 baje"),
           ("", ""), ("1", "TV screen flickers, opposite Central School, 1 pm"),
           ("3", "Fridge door seal is broken, near Bus Stand, shaam 5 baje"),
           ("1", "AC se burning smell aa rahi hai"),
           ("1", "Washing machine kapde nahi dho rahi, near Post Office, 5 baje"),
           ("1", "Geyser leaks, near Temple Road, evening")]

def main():
    taken, results = {}, []
    print("== Calling 10 customers ==")
    for cust, (key, text) in zip(CUSTOMERS, REPLIES):
        r = run_case(cust, key, text, taken)
        results.append(r)
        print(f"{cust['name']:8} key={key or '-':2} -> {r.status:12} | {r.decision}: {r.reason}")
    schedule = build_schedule(CUSTOMERS, WAITLIST, results)
    con = save_all(CUSTOMERS, WAITLIST, results, schedule)
    print("\n== Tomorrow's schedule by technician (SQL query result) ==")
    for row in schedule_by_technician(con):
        print(" | ".join(str(x) for x in row))
    print("\n== Cases sent to a human (Mongo-style query) ==")
    for d in human_cases():
        print(d["customer"], "->", d["reason"])
    print("\n== RAG demo ==")
    for q in ["What are your working hours?", "How much will the repair cost?"]:
        ans, found = rag_answer(q)
        print(f"Q: {q}\nA: {ans}  (found_in_faq={found})")
    with open("output/results.json", "w") as f:
        json.dump([{"customer": r.customer["name"], "status": r.status,
                    "details": r.details, "decision": r.decision, "reason": r.reason,
                    "message": r.message} for r in results], f, indent=2)
    print("\nSaved output/results.json, output/demo.db, output/documents.json")

if __name__ == "__main__":
    main()
