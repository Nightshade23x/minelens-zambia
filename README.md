# MineLens Zambia

**Source-backed mining intelligence for Zambia, built with Python, Streamlit and local AI.**

MineLens Zambia brings together public mining-sector documents and structured datasets for retrieval, question answering, exploration-data inspection, project intelligence, and research reports. It is a research prototype, **not** a live mine-status database or a substitute for checking primary sources.

## Highlights

- **Evidence-grounded Q&A:** intent-based routing across source documents, licensing, facility records, mining statistics and exploration records; keyword and semantic retrieval; optional local Ollama answers.
- **Document, commodity, location and applicant exploration:** inspect source passages and relevant structured records through a Streamlit interface.
- **Mining infrastructure map:** source-reported USGS facility records and licensing data. District-centroid locations are approximate and must not be interpreted as surveyed mine coordinates.
- **Exploration dashboard:** browse reported Mushima North silver/copper/zinc intervals and Muntanga North radiometric equivalent-uranium drill-hole collars and intercepts. Muntanga collar coordinates are WGS84 UTM Zone 35S positions converted for visualization.
- **Project comparison and intelligence:** compare selected Zambia copper investment/capacity statements; search USGS facilities and project-evidence profiles; inspect owners, operators, historical status and capacities where recorded.
- **Document evidence discovery:** rank candidate project mentions, flag likely repeated text, inspect identity-context cues, and manually select **unverified** research leads.
- **Research PDF exports:** generate a three-project comparison brief or a source-backed single-facility/project profile, optionally including manually selected unverified leads in a separate appendix.
- **Regression and reliability checks:** unit tests, deterministic answer evaluations, and source-grounding review scripts.

## Technology

Python 3.12 (tested project environment), Streamlit, BM25/semantic retrieval, local embedding models, Ollama for optional answer generation, JSON/JSONL structured datasets, ReportLab for PDF reports, and pyproj for drill-collar coordinate conversion.

## Run locally (Windows / PowerShell)

```powershell
git clone https://github.com/Nightshade23x/minelens-zambia.git
cd minelens-zambia
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r requirements-report.txt
python -m pip install -r requirements-exploration-map.txt
python -m pip install -r requirements-muntanga.txt
```

**Data prerequisite:** Most files under `data/raw/` and `data/processed/` are excluded from Git by default, although a small number of project-specific processed snapshots are tracked. A new clone does **not** contain the complete local datasets and embedding caches needed for every dashboard, source search or research report. To reproduce the fully populated local application, restore authorized data and cache snapshots to the same relative paths, or recreate available datasets using the source-specific ingestion workflows and their original source documents. Not every historical source is guaranteed to remain downloadable or reproducible. Source availability and redistribution terms vary; do not assume the complete dataset ships with this repository. Some features may be unavailable until their required datasets are present.

Do **not** commit or publicly upload the full local data archive merely to make the installation easier. Keep a separate, access-controlled backup; retain source and permission information alongside that backup.

If you want generative answers, install [Ollama](https://ollama.com/) and an appropriate instruction-tuned model. Start it in a separate terminal (for a standard installation, `ollama serve`) and select the installed model in MineLens. Your model files need not reside within this repository. The structured search, tables, and report features can run without an LLM where the required data and packages are available.

Start the UI:

```powershell
python -m streamlit run frontend/MineLens_Home.py
```

Open the URL printed by Streamlit (typically `http://localhost:8501`).

For the command-line interface:

```powershell
python -m app.main "Who operates Kansanshi mine?"
python -m app.main "Copper processing facilities in the Copperbelt" --raw
```

## Quality checks

```powershell
python -m pytest -q
python -m evaluation.review_reliability
python -m evaluation.evaluate_answers
python -m pip check
git diff --check
```

The tests and evaluations exercise the repository's current local environment and data snapshots; passing locally does not prove a fresh clone has all of the required inputs. The deterministic evaluation is separate from tests involving an actual running Ollama model.

## Where things live

| Path | Purpose |
| --- | --- |
| `app/` | Routing, retrieval, evidence handling, structured mining-data and report logic |
| `frontend/` | Streamlit application, exploration dashboards, project intelligence, reports and maps |
| `ingestion/` | Source-specific ingestion tools |
| `data/raw/` | Local source documents (normally ignored by Git) |
| `data/processed/` | Local processed records and document chunks (mostly ignored; selected snapshots tracked) |
| `evaluation/` and `tests/` | Reliability and regression checks |
| `scripts/`, `config/`, `database/` | Utilities, settings and structured-data support |

## Evidence rules and limitations

- A text match is a **candidate mention**, not proof of project identity or a verified project fact. Project/operator/location context is used only to aid review.
- Manually selected research leads stay in a separate **UNVERIFIED** appendix and are never silently promoted to verified claims.
- Radiometric `eU3O8` readings estimate equivalent uranium from downhole gamma; they are **not laboratory assays or mineral-resource estimates**. A hole without a significant reported intercept does **not** have a measured zero grade.
- Reported mine and facility ownership, operator, status, production capacity, investments and production figures are **source-specific historical statements**, not verified live facts. Capacity and actual production are not interchangeable. Estimates, targets and strict lower bounds must retain their qualifications.
- Some mapped facility points use district centroids, **not exact mine GPS locations**. Reported exploration drill collars are surface positions, not orebody boundaries.
- Document availability, source coverage and currency can be incomplete. Verify original sources before any consequential legal, regulatory, technical or investment decision.

## Release scope

The `v1.0.0` release, once tagged, is intended as a stable portfolio/research prototype snapshot—not a continuously operated service or production mining-data authority. The Git repository preserves the application and selected structured snapshots, not a fully self-contained installation with every source file and model.

## References and provenance

MineLens uses locally ingested public-document snapshots and structured records, including USGS Zambia Minerals Yearbook material, Zambia mining documents and project exploration announcements. Specific citations, document titles and pages are exposed in the application and generated PDFs when available. Redistribution of source documents is subject to their original terms.
