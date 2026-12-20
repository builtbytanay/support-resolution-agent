import json
from datetime import datetime, timezone

from backend import knowledge
from backend.store import connect

CONFIG = {"title": "Support Resolution Agent", "eyebrow": "CUSTOMER OPERATIONS",
    "headline": "Better answers. Human approved.",
    "description": "Find the right documentation, draft a sourced response and review it before it reaches the local outbox.",
    "input_title": "Ticket inbox", "primary": "subject", "run_label": "Draft resolution",
    "approve_label": "Approve to local outbox", "actions_title": "Approved reply outbox (local only)",
    "approval_note": "Approval saves the exact edited reply to a local outbox. No email or external message is sent.",
    "limitations": "Local single-user demo. Lexical vector retrieval can miss relevant docs. Verify every reply. No customer delivery integration is connected.",
    "fields": [{"key": "subject", "label": "Ticket subject"},
               {"key": "ticket", "label": "Customer message", "multiline": True, "rows": 8}],
    "sample": {"subject": "Password reset link has expired",
               "ticket": "My password reset link expired. How do I request a new link? I cannot log in."}}
TOOLS = {"classify_ticket": "Classify the ticket using transparent keyword rules.",
         "search_documentation": "Retrieve source documents using local lexical cosine vectors.",
         "resolution_memory": "Find approved team resolution notes from previous runs."}
REVIEW = "Check document IDs, avoid promises unsupported by policy, and approve only the exact reply you want in the LOCAL outbox."
DOCS = [("DOC-RESET", "Password reset", "Request a new password reset link from the sign-in page. Reset links expire after 30 minutes. Use only the most recent link. Check the spam folder if it is missing."),
        ("DOC-BILLING", "Billing and refunds", "Billing invoices are in Settings > Billing. Refund requests require review by a billing specialist. Do not promise refunds or request full card details."),
        ("DOC-MFA", "MFA account recovery", "If the customer cannot access their authenticator, use a saved recovery code. Otherwise escalate to the verified account recovery team. Never ask for passwords or recovery codes in a ticket.")]


def initialize(db):
    for doc_id, title, text in DOCS:
        if not db.execute("SELECT 1 FROM documents WHERE id=?", (doc_id,)).fetchone():
            knowledge.add(db, doc_id, title, text)


def validate(payload):
    if not all(isinstance(payload.get(key), str) and payload[key].strip() for key in ["subject", "ticket"]):
        raise ValueError("Provide a ticket subject and customer message.")
    if len(payload["ticket"]) > 12000 or len(payload["subject"]) > 500:
        raise ValueError("Ticket input is too long.")


def tool(name, payload):
    validate(payload)
    query = payload["subject"] + " " + payload["ticket"]
    if name == "classify_ticket":
        lower = query.lower()
        category = "account" if any(w in lower for w in ["password", "login", "log in", "mfa"]) else "billing" if any(w in lower for w in ["invoice", "refund", "billing"]) else "general"
        return {"category": category, "method": "keyword heuristic", "requires_human_review": True}
    with connect() as db:
        initialize(db)
        if name == "search_documentation":
            return {"sources": knowledge.search(db, query), "retrieval": "256-dimensional lexical hashing vectors + cosine similarity"}
        if name == "resolution_memory":
            rows = db.execute("SELECT id,report FROM runs WHERE status='approved' ORDER BY created_at DESC LIMIT 10")
            return {"approved_team_notes": [{"id": row["id"], "text": row["report"][:1500]} for row in rows],
                    "note": "Team memory is context, not policy authority; docs take precedence."}
    raise ValueError("Unknown tool.")


def report(payload, evidence):
    sources = evidence["search_documentation"]["sources"]
    if not sources:
        return "No supporting documentation found. Ask for clarifying details and escalate to a human specialist. No policy promises should be made."
    citations = "\n\n".join(f"[{doc['id']}] {doc['title']}\n{doc['text']}" for doc in sources)
    return (f"DRAFT REPLY — {payload['subject']}\n\nHi, thanks for reaching out.\n\n"
            f"These documented steps may help:\n\n{citations}\n\n"
            "If these steps do not resolve the issue, please describe what happened without sharing passwords, codes or payment details. A human specialist can review next.\n\n"
            "Offline draft: excerpts are retrieved by lexical similarity and may need editing.")


def approve(db, run, report):
    db.execute("INSERT INTO actions VALUES (?,?,?,?)", (run["id"], "local_reply_outbox",
               json.dumps({"subject": run["payload"]["subject"], "reply": report, "delivered": False}),
               datetime.now(timezone.utc).isoformat()))


def extra(db):
    return {"documents": [dict(row) for row in db.execute("SELECT id,title,text FROM documents")],
            "allow_documents": False}


def add_document(db, body):
    raise ValueError("This demo uses bundled product documentation.")
