# AI Job Market Intelligence Platform

A local-first tool for analyzing job vacancies, identifying mentioned technical skills, comparing vacancies to an editable skill profile, and exploring skill demand. The project is inspired by the practical challenges of managing a graduate job search.

## Why this project?

Job seekers often have to compare dozens of inconsistent vacancy descriptions, and it can be difficult to identify relevant skills and learning priorities. This application makes permitted vacancy data easier to explore with a repeatable, testable analysis workflow. For Dutch roles, an optional recognized-sponsor reference file lets users flag exact normalized company-name matches for further research.

**Version 0.1.0 is a functional, rule-based MVP**, not a trained AI model, live vacancy search engine, visa eligibility assessment, or hiring recommendation system.

## Features

- Import permitted job data from CSV, including semicolon-separated spreadsheet exports.
- Validate required fields, normalize countries, detect duplicates, and report data-quality issues.
- Extract 53 technical skill categories using a transparent, editable vocabulary (see `app/analytics.py`).
- Rank vacancies by the proportion of detected skill mentions selected in the user's profile. Show matched and unmatched skills.
- Filter opportunities by search text, country, skill coverage and sponsor-reference signal.
- Visualize frequencies of mentioned and unselected skills across the filtered dataset.
- Optionally import a Dutch company registry CSV and flag normalized exact names, without treating a match as proof that a particular vacancy offers sponsorship.
- Export filtered analysis as CSV; formula-like cells are escaped for safer spreadsheet use.
- Interactive responsive browser interface and JSON API, plus automated tests and a GitHub Actions workflow.

All bundled vacancy and sponsor records are **synthetic fictional examples**. The project does not include your private application history or any actual sponsor-register file.

## Architecture

```mermaid
flowchart LR
    A[Authorized vacancy CSV] --> B[Validation and deduplication]
    B --> C[Rule-based skill extraction]
    D[Editable skill profile] --> E[Explainable skill coverage]
    C --> E
    F[Optional sponsor reference CSV] --> G[Exact normalized name matching]
    E --> H[FastAPI analysis API]
    G --> H
    H --> I[Browser dashboard]
    I --> J[Filtered CSV export]
```

The API processes CSV inputs in memory. There is no database, automatic scraping, external API call, LLM or network transmission to third parties in this version. Running locally keeps the server and browser on your own computer.

## Quick start (Windows PowerShell)

Install Python 3.11 or 3.12 and Git if needed. Open the unzipped `ai-job-market-intelligence` folder in VS Code, then open a terminal in that folder.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/>. The synthetic dataset loads automatically. The OpenAPI documentation is available at <http://127.0.0.1:8000/docs>.

On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Try the MVP

1. Explore the fictional demo vacancies and skill frequency charts.
2. Edit the skill profile with skills you can demonstrate, then select **Analyze vacancies**.
3. Filter by country or search for a technology. A higher score means a greater proportion of recognized skill mentions overlaps your selected skills, not that you are more likely to be hired.
4. Select **Use fictional example** under sponsor reference, then analyze again. All associated names in that example are fictional.
5. Export the filtered analysis and inspect it in a spreadsheet.
6. Import your own authorized vacancy CSV when ready. Use the template under `data/jobs_template.csv` or the dashboard download link. For your real Dutch sponsor list, export only the company-name column to a local CSV with a `company` header. The app can accept at least 3,864 names (tested); do not commit your own exports to GitHub.

## Data schema

Vacancy CSV (one row per posting):

| Column | Required? | Example / notes |
|---|---|---|
| `title` | Yes | Junior Data Engineer |
| `company` | Yes | Employer legal or display name |
| `country` | Yes | Netherlands / NL |
| `description` | Yes | Authorized vacancy description |
| `location` | No | Delft |
| `posted_date` | No | YYYY-MM-DD |
| `url` | No | Original vacancy URL (HTTP or HTTPS only) |
| `source` | No | Original source name / provenance |

Sponsor reference CSV: `company` (aliases such as `company_name`, `naam`, or `bedrijfsnaam` are supported). Limits: 2 MB per uploaded file, 2,000 vacancy rows and 25,000 sponsor rows. Header names are case-insensitive, and UTF-8 comma/semicolon/tab delimiters are accepted. Use only data that you have permission to process. Do not treat absence of an exact sponsor name match as a definitive negative.

## Method & limitations

The matching score is `round(100 × matched_skill_count / detected_skill_count)`. It is undefined when the vocabulary detects no skills. Skills are extracted from job title and description by bounded, case-insensitive alias matching; the system does not distinguish required vs preferred or negated mentions. The vocabulary may miss synonyms and languages, and a high coverage score ignores experience level, legal eligibility, salary, location constraints and all other job requirements. The system never uses protected characteristics to score people.

Sponsor name matching normalizes accents, case, punctuation and whitespace but does not infer legal entity equivalence, corporate group relationships, actual permit availability, or registry recency. Verify the current official register and the employer's actual policy before relying on any result. Registry matches are not visa guarantees.

The skill demand chart measures only the sample analyzed after filters; it is not representative of the whole Belgian or Dutch job market. Data quality counts pertain to uploaded rows. A real study needs a permitted, representative dataset, date coverage and sampling documentation.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The suite verifies CSV validation, deduplication, alternate delimiters, alias matching, scoring, large sponsor-list import, sponsor signal distinctions, URL validation and API responses. Four additional frontend-helper tests run with `node --test tests/test_ui_core.js` (Node.js 18+). They verify filtering, chart inputs, CSV escaping and safe links. The CI workflow runs both suites on pushes and pull requests.

## Repository structure

```text
app/
  analytics.py       # ingestion, normalization, extraction, scoring
  main.py            # FastAPI HTTP endpoints
  static/            # responsive HTML/CSS/JavaScript dashboard
data/               # synthetic demo data and empty CSV templates
docs/               # technical scope and suggested future work
tests/              # analytics and API tests
.github/workflows/  # CI configuration
requirements.txt
requirements-dev.txt
README.md
```

## Next development milestones

- **V0.2 — evaluation:** label skill mentions in an authorized sample, measure precision and recall, and expand multilingual aliases based on observed errors.
- **V0.3 — data platform:** add SQL persistence, incremental updates, source provenance and authorized vacancy APIs. Review source-specific licensing, rate limits and data retention rules first; no scraping behind login walls.
- **V0.4 — richer NLP:** compare a more advanced extractor against the rule-based baseline using a labeled evaluation set. Explain failures and avoid overstating performance.
- **V0.5 — portfolio release:** add verified screenshots, a concise case study, CI results and a public demo containing synthetic or appropriately licensed data only.

## Publication

Do not commit passwords, tokens, private job-search logs, personal data or restricted vacancy descriptions. Place private exports in `data/private/` (ignored by Git). If you share the project publicly, decide on a code license and document attribution and terms for every non-synthetic dataset first. No public licensing decision is made by this starter project.
