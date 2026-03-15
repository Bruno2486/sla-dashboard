# SLAPulse — IT SLA Dashboard

A Python/Flask web application for analysing IT service desk SLA compliance.
Import Excel or CSV ticket exports, configure exclusion rules, and get
AI-powered insights — all from a clean browser interface.

Built as a portfolio project demonstrating: Python (Flask), REST APIs,
data processing with Pandas, AI integration (Anthropic Claude), and
full-stack web development.

---

## Features

| Feature | Description |
|---|---|
| **Import & Merge** | Upload multiple `.xlsx` / `.xls` / `.csv` files; rows are merged automatically |
| **SLA Calculation** | Configurable thresholds — default Incident = 2 days, Request = 10 days |
| **Calendar / Business days** | Toggle between calendar-day and Mon–Fri business-day calculation |
| **Custom SLA rules** | Override thresholds per category (e.g. P1 Critical = 4 hours) |
| **Ticket exclusions** | Exclude by category name or keyword found in work notes |
| **Column mapping** | Map any column name in your export to the required SLA fields |
| **Productivity dashboard** | Per-assignee metrics: total, met, breached, avg resolution days, compliance % |
| **AI Assistant** | Ask natural-language questions about your data powered by Claude |

---

## Tech stack

- **Backend:** Python 3.11 · Flask 3.0 · Pandas · Anthropic SDK
- **Frontend:** Vanilla JS · PapaParse (CSV) · no frontend build step required
- **AI:** Anthropic Claude (claude-haiku-4-5) via REST API

---

## Quick start

### 1. Clone the repo

```bash
git clone https://github.com/<your-username>/sla-dashboard.git
cd sla-dashboard
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your Anthropic API key

```bash
# Copy the template
cp .env.example .env

# Open .env and paste your key:
# ANTHROPIC_API_KEY=sk-ant-...
```

Get a key (with $5 free credits) at https://console.anthropic.com

### 5. Run

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

---

## Project structure

```
sla-dashboard/
├── app.py               # Flask application & API routes
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variable template
├── .gitignore
├── README.md
└── templates/
    └── index.html       # Single-page frontend
```

---

## Usage walkthrough

1. **Import** — Go to *Import & Merge* and either upload your Excel/CSV or click **Load sample data**
2. **Map columns** — Go to *Column Config* and select which column in your file matches each SLA field
3. **Configure SLA** — Go to *SLA Config* to set thresholds (Incident / Request days)
4. **Set exclusions** — Go to *Exclusions* to exclude categories (e.g. "Change Management") or tickets with specific work-note keywords
5. **View dashboard** — See compliance metrics, breach counts, and the full ticket table
6. **Productivity** — Per-person compliance breakdown
7. **AI Assistant** — Ask questions like "Which assignee has the most breaches?" or "What categories should I focus on?"

---

## API endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Serve the dashboard UI |
| `POST` | `/api/upload` | Upload an Excel or CSV file |
| `POST` | `/api/load_sample` | Load built-in sample data |
| `GET` | `/api/tickets` | Return processed ticket list |
| `GET` | `/api/metrics` | Return SLA metrics & per-person stats |
| `POST` | `/api/config/columns` | Save column mapping |
| `POST` | `/api/config/sla` | Save SLA thresholds |
| `POST` | `/api/config/exclusions` | Save exclusion rules |
| `POST` | `/api/config/custom_rules` | Save custom SLA rules |
| `POST` | `/api/chat` | AI assistant (proxies Anthropic API) |
| `POST` | `/api/clear` | Clear loaded data |

---

## Roadmap

- [ ] PostgreSQL persistence (replace in-memory store)
- [ ] User authentication
- [ ] Scheduled Excel report ingestion
- [ ] Email / Teams alerts for SLA breaches
- [ ] Export dashboard as PDF

---

## License

MIT — free to use and modify.