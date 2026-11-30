# Health System Resilience Navigator - Backend

Backend API for the Health System Resilience Navigator, built for the 10Alytics Global Hackathon 2026 (Track 1: Health).

## Overview

This backend provides a REST API for analyzing health system performance across 32 countries using synthetic data. It computes:

- **Capacity strain scores** (0-100): How hard each country's health system was hit
- **Recovery scores** (0-100): How well each system recovered post-pandemic
- **Resource efficiency scores** (0-100): Outcomes relative to spending and workforce
- **Waste proxies**: Readmission bed-days, length of stay changes, ICU pressure
- **Driver correlations**: Relationships between spending, workforce, waits, and outcomes
- **14 analytical insights**: Pre-computed analysis areas
- **AI briefings**: Board-ready summaries generated from computed facts

## Quick Start

### Prerequisites

- Python 3.11+
- uv (recommended) or pip

### Installation

```bash
# Using uv (recommended)
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt

# Or using pip
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configuration

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
# LLM Provider (anthropic, openai_compatible, or none)
LLM_PROVIDER=none

# Required if provider is not "none"
LLM_API_KEY=your-api-key
LLM_MODEL=your-model-name

# For openai_compatible only
LLM_BASE_URL=https://api.openai.com/v1

# Optional
LLM_TIMEOUT_S=20
```

### Running Locally

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

- API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/api/health`

### Running Tests

```bash
pytest -v
```

### Deployment

**Render/Railway:**

1. Connect your repository
2. Set build command: `pip install -r requirements.txt`
3. Set start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add environment variables from `.env` in the service settings
5. Deploy

The app serves both the API (at `/api/*`) and static frontend files (at `/`).

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/health` | Health check with row counts |
| `GET /api/meta` | Metadata: phases, constants, method texts, AI status |
| `GET /api/countries` | List all countries with scores (filterable) |
| `GET /api/countries/{iso3}` | Full country scorecard |
| `GET /api/countries/{iso3}/timeseries` | Time series for metrics |
| `GET /api/countries/{iso3}/regions` | Region-level data (latest quarter) |
| `GET /api/drivers` | Driver correlations and country values |
| `GET /api/insights` | List 14 insight keys |
| `GET /api/insights/{key}` | Get specific insight |
| `GET /api/countries/{iso3}/briefing` | AI/template briefing |
| `POST /api/chat` | Ask a data-grounded question using the configured server-side AI provider |
| `GET /api/upload/template` | Download the supported aggregate CSV template |
| `POST /api/upload/preview` | Validate a CSV and return a small preview |
| `POST /api/upload/analyze` | Return descriptive trends for an uploaded CSV |

The chat request accepts a `question` (up to 1,200 characters) and up to eight recent `{role, content}` messages. The AI provider key is used only by the backend; the endpoint returns a generic error if the provider is unavailable.

### User-uploaded CSV analysis

Download `GET /api/upload/template` for the required headers and example rows. Each row represents one health system in one quarter. The accepted columns are `system_id`, `system_name`, `country`, `period` (`YYYY-Q1` through `YYYY-Q4`), `icu_occupancy_pct`, `ed_4hr_pct`, and `elective_wait_weeks`. Each system needs at least two different periods.

Uploads are limited to 5 MB, 10,000 rows, and 500 systems. ICU occupancy and ED 4-hour performance must be between 0 and 100; elective waits must be between 0 and 1,000 weeks. The preview and analysis endpoints accept raw CSV with `Content-Type: text/csv`. Files are processed in memory and are not persisted or sent to the AI provider. Only aggregate health-system data is supported; do not upload patient identifiers or personal data.

Analysis results report the mean and first-to-last change for the three required metrics. These are descriptive trends, not causal findings or the platform's built-in country scores. The frontend can export the summaries as CSV.

## Data

The backend loads 5 CSV files at startup (in `data/`):

- `country.csv` - 32 countries with attributes
- `date.csv` - 28 quarters (2018 Q1 - 2024 Q4) with pandemic phases
- `health_system.csv` - 212 fictional health system regions
- `fact_health_performance.csv` - 5,936 region-quarter performance rows
- `workforce.csv` - 1,484 region-year workforce survey rows

All data is **synthetic** - simulated for a training challenge, not real-world evidence.

## Validation

On startup, the backend validates:

1. Exact row counts for all 5 tables
2. No null values in any column
3. Unique primary keys
4. All foreign keys resolve
5. Fact table country_id matches region's country_id
6. Pandemic phases are exactly the four expected values

If any validation fails, the app exits with a clear error message.

## Scoring Methods

All scoring follows the transparent formulas in the specification:

- **Strain**: Z-scores of ICU/ED/wait shocks, min-max scaled to 0-100
- **Recovery**: Share of shock recovered by Post-Pandemic, averaged across metrics
- **Quadrant**: Strain vs recovery medians (8 countries per quadrant)
- **Efficiency**: OLS residuals of outcome composite on ln(spend) and ln(workforce)
- **Proxies**: Computed from available metrics, clearly labelled as proxies

## Assumptions & Decisions

1. **Synthetic data**: All numbers are from simulated data; never described as real-world evidence
2. **No database**: All data loaded into memory at startup (~10MB)
3. **No authentication**: Open API for hackathon demo
4. **LLM provider flexible**: Supports Anthropic, OpenAI-compatible, or template-only mode
5. **Constants in config.py**: All magic numbers centralized, never scattered
6. **Population-weighted means**: For country-quarter and country-year aggregations
7. **Simple means across countries**: For global/group averages (each country counts equally)

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app, endpoints
│   ├── config.py            # Constants & settings
│   ├── data.py              # CSV loading & validation
│   ├── aggregate.py         # Aggregation logic (Section 5)
│   ├── scoring.py           # Strain, recovery, efficiency, proxies, drivers
│   ├── insights.py          # 14 analysis areas (Section 7)
│   ├── schemas.py           # Pydantic response models
│   └── briefing/
│       ├── __init__.py      # Briefing orchestration
│       ├── facts.py         # Facts dict for AI
│       ├── prompts.py       # System/user prompts
│       ├── llm.py           # Provider adapter
│       └── template.py      # Deterministic fallback
├── data/                    # CSV files (copied from challenge pack)
├── static/                  # Frontend build output (served at /)
├── tests/                   # Pytest tests
├── requirements.txt
├── Procfile
├── .env.example
└── .gitignore
```

## Testing

Run the test suite:

```bash
pytest tests/ -v
```

Tests cover:
- Data validation (row counts, nulls, keys, FKs)
- Scoring checkpoints (C1, C2 from spec)
- API endpoint shapes and error handling
- Briefing generation (template and LLM fallback)

## License

MIT License - Built for 10Alytics Global Hackathon 2026