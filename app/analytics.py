"""Pure, deterministic analysis for the first job intelligence MVP."""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from collections import Counter
from datetime import date
from urllib.parse import urlparse

MAX_CSV_CHARS = 2_000_000
MAX_ROWS = 2_000
REQUIRED = {'title', 'company', 'country', 'description'}
COUNTRIES = {'be': 'Belgium', 'belgie': 'Belgium', 'belgië': 'Belgium', 'belgium': 'Belgium',
             'nl': 'Netherlands', 'nederland': 'Netherlands', 'the netherlands': 'Netherlands', 'netherlands': 'Netherlands',
             'de': 'Germany', 'deutschland': 'Germany', 'germany': 'Germany'}

# The vocabulary is deliberately editable and explainable. These are mentions,
# not verified mandatory requirements, and not a trained classifier.
SKILL_ALIASES = {
    'Python': ('python',), 'SQL': ('sql',), 'PostgreSQL': ('postgresql', 'postgres'),
    'MySQL': ('mysql',), 'SQLite': ('sqlite',), 'pandas': ('pandas',), 'NumPy': ('numpy',),
    'Apache Spark': ('apache spark', 'pyspark', 'spark'), 'Power BI': ('power bi', 'powerbi'),
    'Tableau': ('tableau',), 'Excel': ('excel',), 'Docker': ('docker',), 'Kubernetes': ('kubernetes', 'k8s'),
    'Git': ('git',), 'GitHub Actions': ('github actions',), 'CI/CD': ('ci/cd', 'continuous integration', 'continuous delivery'),
    'FastAPI': ('fastapi',), 'REST APIs': ('rest api', 'rest apis', 'restful api', 'restful apis'),
    'C#': ('c#', 'c sharp'), 'Java': ('java',), 'JavaScript': ('javascript',), 'TypeScript': ('typescript',),
    'React': ('react', 'react.js'), '.NET': ('.net', 'dotnet'),
    'Machine Learning': ('machine learning', 'ml models'), 'Deep Learning': ('deep learning',),
    'scikit-learn': ('scikit-learn', 'sklearn', 'scikit learn'), 'PyTorch': ('pytorch',), 'TensorFlow': ('tensorflow', 'keras'),
    'NLP': ('nlp', 'natural language processing'), 'LLMs': ('llm', 'llms', 'large language model', 'large language models'),
    'RAG': ('rag', 'retrieval augmented generation', 'retrieval-augmented generation'),
    'Azure': ('azure',), 'AWS': ('aws', 'amazon web services'), 'GCP': ('gcp', 'google cloud platform'),
    'ETL/ELT': ('etl', 'elt', 'extract transform load'), 'Airflow': ('airflow', 'apache airflow'), 'dbt': ('dbt',),
    'GIS': ('gis', 'geographic information systems'), 'QGIS': ('qgis',), 'GeoPandas': ('geopandas',),
    'Remote Sensing': ('remote sensing', 'earth observation'), 'Google Earth Engine': ('google earth engine',),
    'Statistics': ('statistics', 'statistical analysis'), 'Data Modeling': ('data modeling', 'data modelling', 'dimensional modeling', 'dimensional modelling'),
    'Data Visualization': ('data visualization', 'data visualisation', 'data viz'),
    'Data Quality': ('data quality', 'data validation'), 'MLOps': ('mlops',), 'Linux': ('linux',),
    'Streamlit': ('streamlit',), 'SHAP': ('shap',), 'XGBoost': ('xgboost',), 'OCR': ('ocr', 'optical character recognition'),
}

PATTERNS = {name: tuple(re.compile(r'(?<![\w])' + re.escape(alias) + r'(?![\w])', re.I)
                        for alias in aliases) for name, aliases in SKILL_ALIASES.items()}


def clean(value: str | None) -> str:
    return ' '.join((value or '').split())


def normalize_company(value: str) -> str:
    """Normalize case, accents, punctuation and whitespace; do not strip legal suffixes."""
    value = unicodedata.normalize('NFKD', value).casefold()
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in value if not unicodedata.combining(c)).split())


def normalize_country(value: str) -> str:
    value = clean(value)
    return COUNTRIES.get(value.casefold(), value)


def safe_url(value: str) -> str:
    value = clean(value)
    try:
        parsed = urlparse(value)
        return value if parsed.scheme in {'http', 'https'} and parsed.netloc and not parsed.username and not parsed.password else ''
    except ValueError:
        return ''


def read_csv(text: str, max_rows: int = MAX_ROWS) -> tuple[list[dict[str, str]], set[str]]:
    if len(text) > MAX_CSV_CHARS:
        raise ValueError('CSV too large. Maximum 2 million characters per file.')
    sample = text.lstrip('\ufeff')
    if not sample.strip():
        raise ValueError('CSV file is empty.')
    # Detect common EU spreadsheet export delimiters, with a reliable comma fallback.
    try:
        dialect = csv.Sniffer().sniff(sample[:8192], delimiters=',;\t')
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(sample, newline=''), dialect=dialect)
    fields = [clean(x).casefold() for x in (reader.fieldnames or [])]
    if not fields or len(fields) != len(set(fields)) or '' in fields:
        raise ValueError('CSV must have unique, nonempty column headers.')
    reader.fieldnames = fields
    rows = []
    try:
        for row in reader:
            if len(rows) >= max_rows:
                raise ValueError(f'CSV exceeds {max_rows:,} rows.')
            if None in row:
                raise ValueError(f'Malformed CSV near line {reader.line_num}: unexpected columns.')
            rows.append({k: (v or '') for k, v in row.items()})
    except csv.Error as exc:
        raise ValueError(f'Cannot parse CSV: {exc}') from exc
    return rows, set(fields)


def import_jobs(text: str) -> tuple[list[dict], dict]:
    rows, fields = read_csv(text)
    missing = REQUIRED - fields
    if missing:
        raise ValueError('Missing vacancy columns: ' + ', '.join(sorted(missing)))
    jobs, seen, bad_dates = [], set(), 0
    invalid, duplicates = 0, 0
    for row in rows:
        title, company, country, description = (clean(row[col]) for col in ('title', 'company', 'country', 'description'))
        if not all((title, company, country, description)):
            invalid += 1
            continue
        country = normalize_country(country)
        location, posted, url, source = (clean(row.get(k)) for k in ('location', 'posted_date', 'url', 'source'))
        if posted:
            try:
                posted = date.fromisoformat(posted).isoformat()
            except ValueError:
                bad_dates += 1
                posted = ''
        url = safe_url(url)
        # Prefer the source URL. Without one use a normalized exact composite, not a fuzzy match.
        key = ('url', url) if url else ('fields', title.casefold(), normalize_company(company), country.casefold(), location.casefold(), description.casefold())
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        jobs.append({'title': title[:300], 'company': company[:300], 'country': country[:100],
                     'location': location[:300], 'description': description[:20000],
                     'posted_date': posted, 'url': url, 'source': source[:200]})
    return jobs, {'input_rows': len(rows), 'valid_jobs': len(jobs), 'invalid_rows': invalid,
                  'duplicates_removed': duplicates, 'invalid_dates': bad_dates}


def import_sponsors(text: str | None) -> set[str] | None:
    if text is None or not text.strip():
        return None
    rows, fields = read_csv(text, max_rows=25_000)
    aliases = ('company', 'company_name', 'name', 'organisation', 'organization', 'bedrijfsnaam', 'naam', 'naam organisatie')
    col = next((name for name in aliases if name in fields), None)
    if not col:
        raise ValueError('Sponsor CSV needs a company column (e.g. company, company_name, naam or bedrijfsnaam).')
    return {normalize_company(row[col]) for row in rows if normalize_company(row[col])}


def extract_skills(text: str) -> list[str]:
    return sorted((skill for skill, patterns in PATTERNS.items() if any(pattern.search(text) for pattern in patterns)), key=str.casefold)


def score_match(detected: list[str], profile: list[str]) -> tuple[int | None, list[str], list[str]]:
    profile_set = {s.casefold() for s in profile}
    matched = [s for s in detected if s.casefold() in profile_set]
    gaps = [s for s in detected if s.casefold() not in profile_set]
    # Score the share of detected mentions covered; never a probability or applicant rating.
    score = round(100 * len(matched) / len(detected)) if detected else None
    return score, matched, gaps


def sponsor_signal(job: dict, sponsor_names: set[str] | None) -> str:
    if job['country'] != 'Netherlands':
        return 'Not applicable'
    if sponsor_names is None:
        return 'Not checked'
    return 'Registry name match' if normalize_company(job['company']) in sponsor_names else 'No exact match'


def analyze(text: str, profile: list[str], sponsor_csv: str | None = None) -> dict:
    jobs, quality = import_jobs(text)
    sponsor_names = import_sponsors(sponsor_csv)
    counts = Counter()
    for i, job in enumerate(jobs):
        skills = extract_skills(f"{job['title']} {job['description']}")
        score, matches, gaps = score_match(skills, profile)
        job.update(id=i + 1, skills=skills, match_score=score, matched_skills=matches, missing_skills=gaps,
                   sponsor_signal=sponsor_signal(job, sponsor_names))
        counts.update(skills)
    jobs.sort(key=lambda j: (j['match_score'] is not None, j['match_score'] if j['match_score'] is not None else -1, j['posted_date']), reverse=True)
    return {'jobs': jobs, 'quality': quality, 'sponsor_reference_loaded': sponsor_names is not None,
            'skill_demand': [{'skill': s, 'count': n} for s, n in sorted(counts.items(), key=lambda x: (-x[1], x[0].casefold()))]}
