# MVP product brief and evaluation plan

## User and problem

The initial audience is a graduate job seeker researching technical roles in Belgium and the Netherlands. Job descriptions vary widely and comparing skills manually takes time. The platform organizes permitted vacancy data to support personal research and skill development.

## Acceptance criteria for v0.1

- The application launches locally and loads a clearly labeled fictional vacancy dataset without network data requests.
- An authorized vacancy CSV can be uploaded, validated and analyzed. The system reports invalid rows and deduplicated records and rejects malformed files.
- A manually editable skill profile is compared with recognized skill mentions transparently; vacancies with no recognized skills have no numeric score.
- Filters, skill-demand counts, skill-gap counts and the export reflect the same filtered jobs.
- Optional company registry input distinguishes exact normalized matches, nonmatches, unchecked roles and non-Dutch roles. No result claims current vacancy sponsorship.
- The backend has reproducible tests and the code can be published separately from private datasets.

## Evaluation experiment (next milestone)

1. Create a small permitted labeled corpus, e.g. 30–50 representative vacancies. Include Dutch as well as English descriptions and roles across AI, data and software engineering.
2. Create manual labels for canonical skill mentions; separately annotate required vs preferred vs irrelevant mentions.
3. Compare the baseline rule extractor to the labels with per-skill precision, recall and micro/macro F1. Record sample size and unresolved annotation disagreement.
4. Inspect the most frequent errors (e.g. ambiguous short aliases, negated skills, multilingual synonyms, and technology names not in the vocabulary).
5. Update the vocabulary on a development split and report final metrics on a held-out test split. Do not describe the synthetic demonstration as an evaluation dataset.
6. Consider a lightweight NLP/ML model only when evaluation evidence shows it improves extraction over the baseline. Retain the explainable score and source provenance.

## Portfolio story

Problem: comparing job descriptions and prioritizing learning became difficult during a graduate job search. Approach: build an auditable data workflow that starts with permitted CSV imports, extracts normalized skills, ranks data based on skill overlap and clearly shows limitations. Result: report measured test coverage and evaluation results when available; do not claim a real-world time-saving percentage unless measured.
