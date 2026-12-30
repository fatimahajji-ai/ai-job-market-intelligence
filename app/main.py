"""Local-first FastAPI backend. CSV content is processed in memory; no external API calls."""
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .analytics import analyze, SKILL_ALIASES, MAX_CSV_CHARS

ROOT = Path(__file__).resolve().parents[1]
STATIC = Path(__file__).resolve().parent / 'static'
app = FastAPI(title='Job Market Intelligence', version='0.1.0', description='Explainable vacancy and skills analysis from CSV.')
app.mount('/static', StaticFiles(directory=STATIC), name='static')


class AnalyzeRequest(BaseModel):
    jobs_csv: str = Field(max_length=MAX_CSV_CHARS)
    profile_skills: list[str] = Field(default_factory=list, max_length=100)
    sponsors_csv: str | None = Field(default=None, max_length=MAX_CSV_CHARS)


@app.get('/', include_in_schema=False)
def homepage():
    return FileResponse(STATIC / 'index.html')


@app.get('/api/skills')
def skills():
    return {'skills': sorted(SKILL_ALIASES, key=str.casefold)}


@app.get('/api/demo')
def demo():
    return {'jobs_csv': (ROOT / 'data' / 'demo_jobs.csv').read_text(encoding='utf-8'),
            'sponsors_csv': (ROOT / 'data' / 'demo_sponsors.csv').read_text(encoding='utf-8')}


@app.post('/api/analyze')
def run_analysis(payload: AnalyzeRequest):
    try:
        return analyze(payload.jobs_csv, payload.profile_skills, payload.sponsors_csv)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
