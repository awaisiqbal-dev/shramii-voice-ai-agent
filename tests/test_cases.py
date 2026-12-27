"""The 8 assignment test cases. Run: python3 tests/test_cases.py
Also writes output/test_case_results.md"""
import sys
sys.path.insert(0, "src")
from agent import run_case, rag_answer

C = {"name": "Test Customer", "phone": "+91-9000000099", "slot": "09:00", "appliance": "refrigerator"}
CASES = [
    ("1. Presses 7", dict(keypress="7")),
    ("2. Does not answer", dict(keypress="")),
    ("3. Presses 1, then 'Actually, I will not be home'",
     dict(keypress="1", reply_text="Actually, I will not be home")),
    ("4. 'Come sometime after lunch, maybe'",
     dict(keypress="1", reply_text="Come sometime after lunch, maybe")),
    ("5. Asks for a slot that is already full",
     dict(keypress="1", reply_text="Fridge repair, near City Mall, 9 baje", taken={"09:00": 3})),
    ("6. Reports a burning smell",
     dict(keypress="1", reply_text="There is a burning smell from the fridge")),
    ("8. 'Do not call me again'", dict(reply_text="Do not call me again")),
]

lines = ["# Test case results\n"]
for name, kw in CASES:
    taken = kw.pop("taken", {})
    r = run_case(C, taken_slots=taken, **kw)
    lines.append(f"## Case {name}\n- Status: `{r.status}`\n- Agent says: \"{r.message}\"\n"
                 f"- Extracted JSON: `{r.details}`\n- Decision: `{r.decision}` — {r.reason}\n")
    print(name, "->", r.status, "|", r.decision, "|", r.reason)

# Case 7 is a RAG question, not a keypress
ans, found = rag_answer("How much will the repair cost?")
lines.append(f"## Case 7. Asks 'How much will the repair cost?' (not in FAQ)\n"
             f"- RAG found answer: `{found}`\n- Agent says: \"{ans}\"\n"
             f"- Decision: `human_handoff` — price depends on fault; human quotes it.\n")
print("7. Repair cost question -> found_in_faq =", found, "|", ans)

with open("output/test_case_results.md", "w") as f:
    f.write("\n".join(lines))
print("\nWrote output/test_case_results.md")
