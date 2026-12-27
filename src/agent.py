"""Voice AI Agent (text simulation) for appliance-repair visit confirmation.

Three agents connected as a state graph:
  calling_agent -> (conditional) -> detail_agent -> decision_agent
                                  -> human_handoff
If langgraph is installed the same nodes are wired with LangGraph;
otherwise a tiny built-in graph runner with identical routing is used,
so the demo runs with zero paid keys and zero installs.
LangChain is used for the model call when OPENAI_API_KEY is set;
otherwise a deterministic Hindi/English rule parser produces the
same structured JSON. Both paths return identical shapes.
"""
import json, os, re
from dataclasses import dataclass, field, asdict

URGENT = ["burning", "smell of burning", "smoke", "spark", "jalne", "dhuaan", "aag"]
DO_NOT_CALL = ["do not call", "don't call", "stop calling", "call mat", "phone mat"]
VAGUE = ["sometime", "maybe", "after lunch", "kabhi", "shayad", "dekhte hain"]
SLOTS = ["09:00", "11:00", "13:00", "15:00", "17:00"]

@dataclass
class State:
    customer: dict
    keypress: str = ""            # "1", "2", "3", other, or "" = no answer
    reply_text: str = ""          # free text / speech transcript
    status: str = "pending"       # confirmed|cancelled|reschedule|no_answer|invalid|human|do_not_call
    message: str = ""
    details: dict = field(default_factory=dict)
    decision: str = ""
    reason: str = ""
    trace: list = field(default_factory=list)

    def log(self, node, note):
        self.trace.append({"node": node, "note": note, "status": self.status})

# ---------- Agent 1: calling ----------
def calling_agent(s: State) -> State:
    s.message = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
    s.log("calling_agent", "prompt played: " + s.message)
    text = s.reply_text.lower()
    if any(p in text for p in DO_NOT_CALL):
        s.status, s.message = "do_not_call", "Understood. We will not call you again."
    elif s.keypress == "" and not s.reply_text:
        s.status, s.message = "no_answer", "No answer. We will retry once tomorrow morning."
    elif s.keypress == "1":
        s.status, s.message = "confirmed", "Thank you, your visit tomorrow is confirmed."
    elif s.keypress == "2":
        s.status, s.message = "cancelled", "Your visit is cancelled. You can rebook anytime."
    elif s.keypress == "3":
        s.status, s.message = "reschedule", "No problem, let us pick a new time."
    elif s.keypress:
        s.status, s.message = "invalid", "Sorry, that key is not valid. Press 1, 2 or 3."
    s.log("calling_agent", f"keypress={s.keypress!r} -> {s.status}")
    return s

def route_after_call(s: State) -> str:
    if s.status in ("confirmed", "reschedule"):
        return "detail_agent"
    if s.status in ("do_not_call",):
        return "decision_agent"
    return "decision_agent"   # cancelled/no_answer/invalid still need scheduling decision

# ---------- Agent 2: detail extraction (LangChain optional) ----------
APPLIANCES = {"fridge": "refrigerator", "refrigerator": "refrigerator", "ac": "air conditioner",
              "air conditioner": "air conditioner", "washing machine": "washing machine",
              "geyser": "geyser", "microwave": "microwave", "tv": "television",
              "thanda nahi": "refrigerator", "kapde": "washing machine"}

def parse_details_rule_based(text: str) -> dict:
    t = text.lower()
    appliance = next((v for k, v in APPLIANCES.items() if k in t), None)
    slot_map = {"9": "09:00", "11": "11:00", "1": "13:00", "13": "13:00",
                "3": "15:00", "15": "15:00", "5": "17:00", "17": "17:00"}
    m_slot = re.search(r"\b(9|11|1|13|3|15|5|17)(?::00)?\s*(?:baje|am|pm)\b", t)
    slot = slot_map[m_slot.group(1)] if m_slot else next((x for x in SLOTS if x in t), None)
    if "subah" in t or "morning" in t: slot = slot or "09:00"
    if "dopahar" in t or "afternoon" in t: slot = slot or "13:00"
    if "shaam" in t or "evening" in t: slot = slot or "17:00"
    landmark = None
    m = re.search(r"(?:near|paas|ke samne|opposite)\s+([a-z0-9 ]{3,30})", t)
    if m: landmark = m.group(1).strip(" .,")
    return {"appliance": appliance, "problem": text.strip() or None,
            "landmark": landmark, "preferred_slot": slot,
            "urgent": any(u in t for u in URGENT),
            "vague": any(v in t for v in VAGUE) or slot is None,
            "language": "hi" if any(w in t for w in ["hai", "nahi", "baje", "paas", "kal"]) else "en"}

def parse_details(text: str) -> dict:
    """LangChain structured output if a key exists, else rule parser. Same JSON shape."""
    if os.getenv("OPENAI_API_KEY"):
        try:
            from langchain_openai import ChatOpenAI
            from langchain_core.prompts import ChatPromptTemplate
            prompt = ChatPromptTemplate.from_template(
                "Extract JSON with keys appliance, problem, landmark, preferred_slot "
                "(one of 09:00,11:00,13:00,15:00,17:00 or null), urgent (bool), "
                "vague (bool), language (hi/en) from this Hindi/English reply: {text}")
            out = (prompt | ChatOpenAI(model="gpt-4o-mini", temperature=0)).invoke({"text": text})
            return json.loads(out.content)
        except Exception:
            pass  # fall back, never crash the call
    return parse_details_rule_based(text)

def detail_agent(s: State) -> State:
    # Customer changed mind mid-call, e.g. pressed 1 then "actually I will not be home"
    if re.search(r"not be home|ghar par nahi|nahi honga|nahi hounga", s.reply_text.lower()):
        s.status = "reschedule"
        s.message = "No problem, we will move your visit. What time suits you?"
    s.details = parse_details(s.reply_text)
    s.log("detail_agent", "structured JSON: " + json.dumps(s.details))
    return s

# ---------- RAG over FAQ ----------
FAQ = [
    ("What are your working hours?", "Technicians visit between 9 AM and 6 PM, Monday to Saturday."),
    ("How long does a visit take?", "A standard repair visit takes about 45 to 60 minutes."),
    ("Is there a visit charge?", "The inspection visit charge is Rs 499, adjusted in the final bill if you get the repair done."),
    ("Do you give a warranty?", "Repairs carry a 90-day service warranty on the same fault."),
    ("Which appliances do you repair?", "We repair refrigerators, air conditioners, washing machines, geysers, microwaves and TVs."),
    ("How do I reschedule?", "Press 3 on the confirmation call or reply to the booking message to reschedule."),
]
# NOTE: exact repair cost is deliberately NOT in the FAQ (test case 7).

def rag_answer(question: str):
    """Tiny keyword-overlap retrieval. Returns (answer, found)."""
    q = set(re.findall(r"[a-z]+", question.lower())) - {"how", "what", "do", "does", "the", "is", "a", "will", "you", "i"}
    best, score = None, 0
    for faq_q, faq_a in FAQ:
        overlap = len(q & set(re.findall(r"[a-z]+", faq_q.lower())))
        if overlap > score: best, score = faq_a, overlap
    if score >= 2 and best:   # one shared word (e.g. "repair") is not an answer
        return best, True
    return "I don't have that information. Let me pass you to a human who can help.", False

# ---------- Agent 3: decision ----------
def decision_agent(s: State, taken_slots) -> State:
    # taken_slots: dict slot -> booked count (3 technicians = capacity 3 per slot)
    d = s.details
    if s.status == "do_not_call":
        s.decision, s.reason = "remove_from_call_list", "Customer asked not to be called again."
    elif d.get("urgent"):
        s.decision, s.reason = "human_handoff", "Urgent safety issue reported; human must call back now."
        s.message = "That sounds urgent. Please switch off the appliance. A human will call you right away."
    elif s.status == "confirmed" and d.get("vague"):
        s.decision, s.reason = "human_handoff", "Time is vague; human to pin down an exact slot."
    elif s.status in ("confirmed", "reschedule"):
        slot = d.get("preferred_slot") or s.customer.get("slot")
        if taken_slots.get(slot, 0) >= 3:
            s.decision, s.reason = "offer_alternative", f"Slot {slot} is full; offer next free slot."
            free = [x for x in SLOTS if taken_slots.get(x, 0) < 3]
            s.message = f"Sorry, {slot} is full. Is {free[0]} okay instead?" if free else "All slots are full tomorrow; a human will call you."
            if not free: s.decision = "human_handoff"
        else:
            s.decision, s.reason = "book", f"Confirmed for {slot}; slot was free."
            taken_slots[slot] = taken_slots.get(slot, 0) + 1
    elif s.status == "cancelled":
        s.decision, s.reason = "free_slot", "Cancellation frees the slot for the waiting list."
    elif s.status == "no_answer":
        s.decision, s.reason = "retry_then_waitlist", "No answer; retry once, then offer slot to waiting list."
    elif s.status == "invalid":
        s.decision, s.reason = "retry_prompt", "Wrong key pressed; replay options once, then human if repeated."
    s.log("decision_agent", f"{s.decision}: {s.reason}")
    return s

# ---------- Graph runner (LangGraph if available) ----------
def run_case(customer, keypress="", reply_text="", taken_slots=None):
    s = State(customer=customer, keypress=keypress, reply_text=reply_text)
    taken = taken_slots if taken_slots is not None else {}
    try:
        from langgraph.graph import StateGraph, END
        g = StateGraph(dict)
        g.add_node("calling", lambda st: {"s": calling_agent(st["s"])})
        g.add_node("detail", lambda st: {"s": detail_agent(st["s"])})
        g.add_node("decision", lambda st: {"s": decision_agent(st["s"], taken)})
        g.set_entry_point("calling")
        g.add_conditional_edges("calling", lambda st: route_after_call(st["s"]),
                                {"detail_agent": "detail", "decision_agent": "decision"})
        g.add_edge("detail", "decision"); g.add_edge("decision", END)
        s = g.compile().invoke({"s": s})["s"]
        s.log("graph", "ran via LangGraph")
    except ImportError:
        s = calling_agent(s)
        if route_after_call(s) == "detail_agent":
            s = detail_agent(s)
        s = decision_agent(s, taken)
        s.log("graph", "ran via built-in graph runner (install langgraph for LangGraph)")
    return s

def build_schedule(customers, waitlist, results):
    """Assign confirmed visits to 3 technicians; fill freed slots from waitlist.
    A (technician, slot) pair is used at most once -> no double booking."""
    techs = ["Tech A", "Tech B", "Tech C"]
    booked, schedule = set(), []
    def assign(cust, slot, why):
        for t in techs:
            if (t, slot) not in booked:
                booked.add((t, slot))
                schedule.append({"technician": t, "slot": slot, "customer": cust["name"],
                                 "appliance": cust.get("appliance"), "reason": why})
                return True
        return False
    freed = []
    for cust, res in zip(customers, results):
        if res.decision == "book":
            assign(cust, res.details.get("preferred_slot") or cust["slot"], res.reason)
        elif res.decision in ("free_slot", "retry_then_waitlist"):
            freed.append(cust["slot"])
    for cust in waitlist:                      # fill freed slots first
        if freed and assign(cust, freed[0], "Waiting-list customer filled a freed slot."):
            freed.pop(0)
    return schedule
