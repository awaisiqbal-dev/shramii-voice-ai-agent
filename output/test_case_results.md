# Test case results

## Case 1. Presses 7
- Status: `invalid`
- Agent says: "Sorry, that key is not valid. Press 1, 2 or 3."
- Extracted JSON: `{}`
- Decision: `retry_prompt` — Wrong key pressed; replay options once, then human if repeated.

## Case 2. Does not answer
- Status: `no_answer`
- Agent says: "No answer. We will retry once tomorrow morning."
- Extracted JSON: `{}`
- Decision: `retry_then_waitlist` — No answer; retry once, then offer slot to waiting list.

## Case 3. Presses 1, then 'Actually, I will not be home'
- Status: `reschedule`
- Agent says: "No problem, we will move your visit. What time suits you?"
- Extracted JSON: `{'appliance': 'air conditioner', 'problem': 'Actually, I will not be home', 'landmark': None, 'preferred_slot': None, 'urgent': False, 'vague': True, 'language': 'en'}`
- Decision: `book` — Confirmed for 09:00; slot was free.

## Case 4. 'Come sometime after lunch, maybe'
- Status: `confirmed`
- Agent says: "Thank you, your visit tomorrow is confirmed."
- Extracted JSON: `{'appliance': None, 'problem': 'Come sometime after lunch, maybe', 'landmark': None, 'preferred_slot': None, 'urgent': False, 'vague': True, 'language': 'en'}`
- Decision: `human_handoff` — Time is vague; human to pin down an exact slot.

## Case 5. Asks for a slot that is already full
- Status: `confirmed`
- Agent says: "Sorry, 09:00 is full. Is 11:00 okay instead?"
- Extracted JSON: `{'appliance': 'refrigerator', 'problem': 'Fridge repair, near City Mall, 9 baje', 'landmark': 'city mall', 'preferred_slot': '09:00', 'urgent': False, 'vague': False, 'language': 'hi'}`
- Decision: `offer_alternative` — Slot 09:00 is full; offer next free slot.

## Case 6. Reports a burning smell
- Status: `confirmed`
- Agent says: "That sounds urgent. Please switch off the appliance. A human will call you right away."
- Extracted JSON: `{'appliance': 'refrigerator', 'problem': 'There is a burning smell from the fridge', 'landmark': None, 'preferred_slot': None, 'urgent': True, 'vague': True, 'language': 'en'}`
- Decision: `human_handoff` — Urgent safety issue reported; human must call back now.

## Case 8. 'Do not call me again'
- Status: `do_not_call`
- Agent says: "Understood. We will not call you again."
- Extracted JSON: `{}`
- Decision: `remove_from_call_list` — Customer asked not to be called again.

## Case 7. Asks 'How much will the repair cost?' (not in FAQ)
- RAG found answer: `False`
- Agent says: "I don't have that information. Let me pass you to a human who can help."
- Decision: `human_handoff` — price depends on fault; human quotes it.
