"""
SLAPulse - SLA Dashboard Application
Author: [Your Name]
Description: A Flask-based SLA dashboard for IT ticket analysis with
             AI assistant, exclusion rules, and productivity tracking.
"""

import os
import json
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, session
import pandas as pd
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)

# ── In-memory store (replace with a DB for production) ───────────────────────
store = {
    "tickets": [],
    "columns": {
        "id":       "Ticket ID",
        "type":     "Type",
        "category": "Category",
        "created":  "Created",
        "resolved": "Resolved",
        "assignee": "Assignee",
        "notes":    "Work Notes",
    },
    "sla": {"incident": 2, "request": 10, "method": "calendar"},
    "exclusions": {"categories": [], "keywords": []},
    "custom_rules": [],
}

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_sla_days(ticket, store):
    t = ticket.get(store["columns"]["type"], "").lower()
    cat = ticket.get(store["columns"]["category"], "")
    for rule in store["custom_rules"]:
        if rule["category"].lower() == cat.lower() and (
            rule["type"] == "Both" or rule["type"].lower() == t
        ):
            return rule["days"]
    return store["sla"]["incident"] if "incident" in t else store["sla"]["request"]


def calc_days(ticket, store):
    c = ticket.get(store["columns"]["created"], "")
    r = ticket.get(store["columns"]["resolved"], "")
    if not c or not r:
        return None
    try:
        d1 = pd.to_datetime(c)
        d2 = pd.to_datetime(r)
    except Exception:
        return None
    if store["sla"]["method"] == "business":
        days = 0
        cur = d1
        while cur < d2:
            if cur.weekday() < 5:
                days += 1
            cur += timedelta(days=1)
        return days
    return (d2 - d1).total_seconds() / 86400


def is_excluded(ticket, store):
    cat   = ticket.get(store["columns"]["category"], "").lower()
    notes = ticket.get(store["columns"]["notes"],    "").lower()
    if any(c.lower() in cat for c in store["exclusions"]["categories"]):
        return True
    if any(k.lower() in notes for k in store["exclusions"]["keywords"]):
        return True
    return False


def process_tickets(store):
    processed = []
    for t in store["tickets"]:
        days    = calc_days(t, store)
        sla_lim = get_sla_days(t, store)
        breached = (days > sla_lim) if days is not None else None
        processed.append({
            **t,
            "_excluded": is_excluded(t, store),
            "_days":     round(days, 2) if days is not None else None,
            "_sla":      sla_lim,
            "_breached": breached,
        })
    return processed


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file"}), 400
    file = request.files["file"]
    if file.filename.endswith(".csv"):
        df = pd.read_csv(file)
    else:
        df = pd.read_excel(file)
    df = df.fillna("")
    records = df.to_dict(orient="records")
    store["tickets"].extend(records)
    store["all_columns"] = list(df.columns)
    return jsonify({"rows": len(records), "columns": list(df.columns), "total": len(store["tickets"])})


@app.route("/api/load_sample", methods=["POST"])
def load_sample():
    sample = [
        {"Ticket ID":"INC001","Type":"Incident","Category":"Network",      "Assignee":"Alice","Created":"2024-01-01","Resolved":"2024-01-02","Work Notes":"Resolved connectivity issue"},
        {"Ticket ID":"INC002","Type":"Incident","Category":"Hardware",     "Assignee":"Bob",  "Created":"2024-01-02","Resolved":"2024-01-06","Work Notes":"Hardware replaced"},
        {"Ticket ID":"INC003","Type":"Incident","Category":"Software",     "Assignee":"Alice","Created":"2024-01-03","Resolved":"2024-01-04","Work Notes":"Patch applied"},
        {"Ticket ID":"REQ001","Type":"Request", "Category":"Access",       "Assignee":"Carol","Created":"2024-01-01","Resolved":"2024-01-08","Work Notes":"Access granted"},
        {"Ticket ID":"REQ002","Type":"Request", "Category":"Software",     "Assignee":"Bob",  "Created":"2024-01-02","Resolved":"2024-01-15","Work Notes":"Installation pending approval"},
        {"Ticket ID":"INC004","Type":"Incident","Category":"Network",      "Assignee":"Carol","Created":"2024-01-04","Resolved":"2024-01-05","Work Notes":"auto-closed by system"},
        {"Ticket ID":"INC005","Type":"Incident","Category":"Change Mgmt",  "Assignee":"Alice","Created":"2024-01-05","Resolved":"2024-01-06","Work Notes":"Change window completed"},
        {"Ticket ID":"REQ003","Type":"Request", "Category":"Access",       "Assignee":"Alice","Created":"2024-01-06","Resolved":"2024-01-10","Work Notes":"User onboarded"},
        {"Ticket ID":"INC006","Type":"Incident","Category":"Hardware",     "Assignee":"Bob",  "Created":"2024-01-07","Resolved":"2024-01-08","Work Notes":"Quick fix applied"},
        {"Ticket ID":"REQ004","Type":"Request", "Category":"Software",     "Assignee":"Carol","Created":"2024-01-08","Resolved":"2024-01-20","Work Notes":"Vendor delay"},
        {"Ticket ID":"INC007","Type":"Incident","Category":"Network",      "Assignee":"Alice","Created":"2024-01-09","Resolved":"2024-01-11","Work Notes":"excluded from SLA per manager"},
        {"Ticket ID":"REQ005","Type":"Request", "Category":"Access",       "Assignee":"Bob",  "Created":"2024-01-10","Resolved":"2024-01-12","Work Notes":"Completed"},
        {"Ticket ID":"INC008","Type":"Incident","Category":"Software",     "Assignee":"Carol","Created":"2024-01-11","Resolved":"2024-01-12","Work Notes":"Fixed"},
        {"Ticket ID":"REQ006","Type":"Request", "Category":"Hardware",     "Assignee":"Alice","Created":"2024-01-12","Resolved":"2024-01-22","Work Notes":"Parts ordered"},
    ]
    store["tickets"] = sample
    store["all_columns"] = list(sample[0].keys())
    return jsonify({"rows": len(sample), "columns": store["all_columns"]})


@app.route("/api/tickets", methods=["GET"])
def get_tickets():
    processed = process_tickets(store)
    return jsonify({"tickets": processed, "columns": store.get("all_columns", [])})


@app.route("/api/metrics", methods=["GET"])
def get_metrics():
    processed = process_tickets(store)
    active    = [t for t in processed if not t["_excluded"]]
    incidents = [t for t in active if "incident" in t.get(store["columns"]["type"], "").lower()]
    requests  = [t for t in active if "request"  in t.get(store["columns"]["type"], "").lower()]

    def stats(lst):
        within   = sum(1 for t in lst if t["_breached"] is False)
        breached = sum(1 for t in lst if t["_breached"] is True)
        return {"total": len(lst), "within": within, "breached": breached,
                "compliance": round(within / len(lst) * 100, 1) if lst else 0}

    # Per-person
    by_person = {}
    for t in active:
        p = t.get(store["columns"]["assignee"], "Unknown")
        if p not in by_person:
            by_person[p] = {"total": 0, "within": 0, "breached": 0, "days": []}
        by_person[p]["total"] += 1
        if t["_breached"] is False: by_person[p]["within"]  += 1
        if t["_breached"] is True:  by_person[p]["breached"] += 1
        if t["_days"] is not None:  by_person[p]["days"].append(t["_days"])

    for p in by_person:
        d = by_person[p]["days"]
        by_person[p]["avg_days"]    = round(sum(d) / len(d), 1) if d else None
        by_person[p]["compliance"]  = round(by_person[p]["within"] / by_person[p]["total"] * 100, 1) if by_person[p]["total"] else 0
        del by_person[p]["days"]

    excluded = [t for t in processed if t["_excluded"]]
    return jsonify({
        "overall":   stats(active),
        "incidents": stats(incidents),
        "requests":  stats(requests),
        "by_person": by_person,
        "excluded":  excluded[:10],
        "excluded_count": len(excluded),
    })


@app.route("/api/config/columns", methods=["POST"])
def set_columns():
    data = request.json
    store["columns"].update(data)
    return jsonify({"ok": True})


@app.route("/api/config/sla", methods=["POST"])
def set_sla():
    data = request.json
    store["sla"]["incident"] = int(data.get("incident", 2))
    store["sla"]["request"]  = int(data.get("request",  10))
    store["sla"]["method"]   = data.get("method", "calendar")
    return jsonify({"ok": True, "sla": store["sla"]})


@app.route("/api/config/exclusions", methods=["POST"])
def set_exclusions():
    data = request.json
    store["exclusions"]["categories"] = data.get("categories", [])
    store["exclusions"]["keywords"]   = data.get("keywords",   [])
    return jsonify({"ok": True})


@app.route("/api/config/custom_rules", methods=["POST"])
def set_custom_rules():
    store["custom_rules"] = request.json.get("rules", [])
    return jsonify({"ok": True})


@app.route("/api/config/state", methods=["GET"])
def get_state():
    return jsonify({
        "columns":      store["columns"],
        "sla":          store["sla"],
        "exclusions":   store["exclusions"],
        "custom_rules": store["custom_rules"],
        "all_columns":  store.get("all_columns", []),
        "ticket_count": len(store["tickets"]),
    })


@app.route("/api/clear", methods=["POST"])
def clear_data():
    store["tickets"] = []
    store["all_columns"] = []
    return jsonify({"ok": True})


@app.route("/api/chat", methods=["POST"])
def chat():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return jsonify({"error": "OPENAI_API_KEY not set in .env"}), 500

    user_msg = request.json.get("message", "")
    processed = process_tickets(store)
    active    = [t for t in processed if not t["_excluded"]]

    by_person = {}
    for t in active:
        p = t.get(store["columns"]["assignee"], "Unknown")
        if p not in by_person:
            by_person[p] = {"total": 0, "within": 0, "breached": 0}
        by_person[p]["total"] += 1
        if t["_breached"] is False: by_person[p]["within"]  += 1
        if t["_breached"] is True:  by_person[p]["breached"] += 1

    within   = sum(1 for t in active if t["_breached"] is False)
    breached = sum(1 for t in active if t["_breached"] is True)
    compliance = round(within / len(active) * 100, 1) if active else 0

    context = f"""You are an SLA dashboard AI assistant for an IT ticketing system.

Current data snapshot:
- Total active tickets: {len(active)}
- Excluded tickets: {len(processed) - len(active)}
- Incident SLA: {store['sla']['incident']} days | Request SLA: {store['sla']['request']} days
- Method: {store['sla']['method']} days
- Within SLA: {within} | Breached: {breached} | Compliance: {compliance}%
- Exclusion categories: {store['exclusions']['categories'] or 'none'}
- Exclusion keywords: {store['exclusions']['keywords'] or 'none'}
- Staff performance: {json.dumps(by_person)}
- Sample tickets (first 10): {json.dumps(active[:10])}

Answer concisely and provide actionable insights. Max 200 words."""

    client = OpenAI(api_key=api_key)
    msg = client.chat.completions.create(
        model="gpt-4.1-mini",
        max_tokens=600,
        messages=[
            {"role": "system", "content": context},
            {"role": "user",   "content": user_msg},
        ],
    )
    return jsonify({"reply": msg.choices[0].message.content})


if __name__ == "__main__":
    print("=" * 55)
    print("  SLAPulse - SLA Dashboard")
    print("  Running at: http://127.0.0.1:5000")
    print("=" * 55)
    app.run(debug=True, port=5000)