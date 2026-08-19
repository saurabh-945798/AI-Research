# AI Research

AI-powered research, analytics, forecasting, report and presentation generation platform.

Built with FastAPI (Python) backend and React (Vite) frontend. Uses Groq and Gemini as LLM providers with automatic failover and retry.

---

## Features

- **AI Research** — Web search, evidence extraction, source quality scoring, and grounding verification
- **Structured Report Generation** — Executive summary, key findings, detailed analysis, evidence, conclusions
- **Automated Charts** — 16 flexible chart types with automatic data detection
- **Visual Assets** — Matplotlib-based infographic generation (flow charts, timelines, comparisons, stats, process diagrams)
- **Visual Summary** — Auto-generated infographic summaries for reports
- **Insights & Analytics** — KPI extraction and analytical findings
- **Source & Citation Engine** — Source registry, claim mapping, citation validation, references
- **Forecast & Scenario Intelligence** — 6 forecasting models (Naive, Moving Average, Linear Trend, Exponential Smoothing, Holt, Holt-Winters) with backtesting, scenario analysis, and uncertainty quantification
- **PPT Generation** — 10 slide layouts, 6 color themes, auto-populated charts and references
- **PDF Generation** — Professional PDF reports with charts, citations, and references
- **LLM Provider Failover** — Bounded exponential backoff retry, transient vs permanent error classification, 503 for temporary outages
- **Quality Validation** — Report and presentation quality gates with placeholder detection

---

## Architecture

```
Frontend (React + Vite)
        │
        ▼
   FastAPI Backend
        │
        ├── Research Agent ──► Web Search (Tavily) ──► LLM (Groq/Gemini)
        │
        ├── Report Engine ──► Charts ──► Visual Assets
        │
        ├── Forecast Engine ──► Time Series Models ──► Scenario Analysis
        │
        ├── Citation Engine ──► Source Registry ──► Claim Mapping
        │
        ├── PPT Renderer ──► python-pptx
        │
        └── PDF Renderer ──► ReportLab
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 19, Vite 8, Tailwind CSS v4, Lucide React, React Markdown |
| **Backend** | Python 3.13, FastAPI, Pydantic, Uvicorn |
| **LLM Primary** | Groq (openai/gpt-oss-120b) |
| **LLM Fallback** | Google Gemini (gemini-2.5-flash) |
| **Web Search** | Tavily API |
| **Charts** | Matplotlib |
| **PPT** | python-pptx |
| **PDF** | ReportLab |
| **Forecasting** | NumPy, SciPy, Matplotlib |
| **Linting** | Oxlint (frontend) |
| **Testing** | Pytest |

---

## Project Structure

```
AI-Research/
│
├── backend/
│   ├── app/
│   │   ├── api/routes/        # API endpoint handlers
│   │   ├── agent/             # Research agent logic
│   │   │   └── prompts/       # LLM prompt templates
│   │   ├── core/              # Configuration (settings, env)
│   │   ├── memory/            # (reserved for future use)
│   │   ├── models/            # Pydantic schemas
│   │   ├── services/          # LLM providers, report/planner services
│   │   └── tools/             # Engines, renderers, utilities
│   ├── tests/                 # Unit tests
│   ├── requirements.txt
│   ├── .env.example
│   └── .gitignore
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── layout/        # Header
│   │   │   ├── research/      # Research UI components
│   │   │   ├── report/        # Report UI components
│   │   │   └── presentation/  # Presentation UI components
│   │   ├── hooks/             # React hooks (useResearch, useReport)
│   │   ├── pages/             # Page components
│   │   └── services/          # API client modules
│   ├── public/                # Static assets (favicon, icons)
│   ├── package.json
│   └── .gitignore
│
├── .env.example               # Root environment template
├── .gitignore                 # Root gitignore
└── README.md
```

---

## Local Setup

### Prerequisites

- Python 3.13+
- Node.js 18+
- npm

### 1. Clone the repository

```bash
git clone https://github.com/saurabh-945798/AI-Research.git
cd AI-Research
```

### 2. Backend setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
# From the backend directory
cp .env.example .env
```

Edit `.env` and add your API keys:

```env
GEMINI_API_KEY=your_gemini_key_here
GROQ_API_KEY=your_groq_key_here
TAVILY_API_KEY=your_tavily_key_here
```

Get API keys from:
- **Groq**: https://console.groq.com/keys
- **Gemini**: https://aistudio.google.com/apikey
- **Tavily**: https://tavily.com

### 4. Start the backend

```bash
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend runs at http://127.0.0.1:8000
API docs at http://127.0.0.1:8000/docs

### 5. Frontend setup

Open a new terminal:

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Frontend runs at http://localhost:5173

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/research` | AI-powered web research |
| `POST` | `/report` | Generate structured report |
| `POST` | `/report/plan` | Generate report plan |
| `POST` | `/report/regenerate-section` | Regenerate a specific report section |
| `POST` | `/report/pdf` | Export report as PDF |
| `POST` | `/report/ppt` | Export report as PPT |
| `POST` | `/presentation/plan` | Generate presentation plan |
| `POST` | `/presentation/generate` | Generate PPT presentation |
| `POST` | `/forecast` | Run forecast analysis |
| `POST` | `/forecast/chart` | Render forecast chart |
| `POST` | `/search` | Web search via Tavily |
| `POST` | `/test-gemini` | Test Gemini connectivity |
| `GET` | `/health` | Health check |

---

## LLM Provider Architecture

```
Request
  │
  ▼
Primary Provider (e.g., Groq)
  │
  ├── Success → Return result
  │
  └── Transient error (429, 503, timeout, high demand)
        │
        ├── Retry (up to 3 attempts, exponential backoff)
        │     │
        │     ├── Success → Return result
        │     │
        │     └── All retries exhausted → Fall through
        │
        ▼
  Fallback Provider (e.g., Gemini)
        │
        ├── Success → Return result
        │
        └── Transient error → Retry (up to 3 attempts)
              │
              ├── Success → Return result
              │
              └── All retries exhausted → HTTP 503
```

- **Transient errors**: 429 (rate limit), 5xx (server errors), timeouts, "high demand"
- **Permanent errors**: Invalid API key (401/403) — no retry, immediate failover
- API keys are configured via `.env` and never exposed in logs

---

## Forecasting Engine

The Forecast & Scenario Intelligence Engine supports:

**Models:**
- Naive (last value)
- Moving Average
- Linear Trend (OLS)
- Double Exponential Smoothing
- Holt's Linear Trend
- Holt-Winters Seasonal (additive/multiplicative)

**Validation:**
- MAE, RMSE, MAPE, sMAPE
- Backtesting with rolling window
- Automatic model selection

**Scenarios:**
- Base case (model projection)
- Best case (+growth adjustment)
- Worst case (-decline adjustment)
- Uncertainty intervals

**Limitation:** Forecasts are model-based projections, not predictions. Scenario analysis is assumption-based.

---

## Citation Engine

- **Source Registry** — Tracks sources by ID, URL, title, and domain
- **Claim Registry** — Maps claims to their supporting sources
- **Citation Mapping** — Links report sections to sources with coverage metrics
- **Citation Validation** — Checks for unsupported claims, orphan sources, citation accuracy
- **Chart Source Notes** — Attaches source attribution to charts

---

## Visual Pipeline

```
Research Data
    │
    ├──► Charts (16 types, auto-detected from data)
    │
    ├──► Visual Assets (5 matplotlib generators)
    │       ├── Flow diagrams
    │       ├── Timeline charts
    │       ├── Comparison matrices
    │       ├── Statistics dashboards
    │       └── Process diagrams
    │
    ├──► Visual Summary (auto-generated infographic)
    │
    └──► Report / PPT / PDF output
```

---

## Testing

```bash
cd backend

# Run all tests
pytest tests/ -v

# Run LLM retry/failover tests
pytest tests/test_llm_retry.py -v
```

---

## Security

- API keys stored in `.env` (never committed to Git)
- Groq API keys sanitized in error logs
- CORS restricted to localhost origins in development
- `.gitignore` configured to exclude all sensitive files
- See [SECURITY.md](SECURITY.md) for reporting guidelines

---

## License

LICENSE file not added because license choice requires project-owner confirmation.
