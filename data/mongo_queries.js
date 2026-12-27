// MongoDB (production). Demo stores the same documents in output/documents.json.
// One saved document shape:
// { customer, transcript, keypress, extracted_json, decision, reason, trace, created_at }

// Cases sent to a human:
db.calls.find({ decision: "human_handoff" });

// Urgent cases today:
db.calls.find({ "extracted_json.urgent": true });
