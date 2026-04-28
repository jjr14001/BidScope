# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

BidScope AI reads public procurement solicitation documents (ITBs, RFPs, RFQs, bid packages) and produces a structured first-pass review report. The goal is to help a **contractor** understand a solicitation issued by an **owner/government/agency** — not to analyze a contractor's submitted bid. It is a human-in-the-loop review tool; it does not make bid/no-bid decisions.

The app is a **report generator**, not a dashboard. The Streamlit UI is a clean upload → analyze → download interface. The generated report is the deliverable.

Current version: **v1.2.0**

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py

# Run on a different port
streamlit run app.py --server.port 8502

# Smoke test imports without starting Streamlit
python -c "from pipeline.analyzer import analyze_from_extraction; print('OK')"

# Test scoring logic standalone
python -c "
from models.bid_analysis import BidAnalysis, ReviewScore
from scoring.scorer import apply_score
# build a BidAnalysis and call apply_score(a)
"
```

No test suite exists yet. Verification is done by running the app and uploading a real PDF.

## Data flow

```
PDF bytes (Streamlit upload)
  → pipeline/extractor.py      extract_from_bytes()       →  ExtractionResult
  → pipeline/chunker.py        needs_chunking()            →  bool
  → pipeline/llm_client.py     extract_analysis()          →  BidAnalysis (Pydantic, via Claude tool use)
  → scoring/scorer.py          apply_score()               →  BidAnalysis (review_score overwritten)
  → reports/generator.py       generate_markdown/html/json →  str
  → app.py                                                 →  result card + download buttons
```

`pipeline/analyzer.py` is the orchestration point. From `app.py`, extract once then call `analyze_from_extraction(extraction)` — do not call `analyze_pdf_bytes()` from `app.py` as that would extract twice.

## Module map

| File | Role |
|---|---|
| `app.py` | Streamlit entry point. Rendering only — no business logic here. Two states: upload screen / result screen. |
| `config.py` | All constants and env var reads. Change model, thresholds, and score weights here. |
| `models/bid_analysis.py` | Pydantic v2 models — the **contract** between all layers. Key classes: `BidAnalysis`, `ProjectIdentification`, `InsuranceRequirement`, `ReviewScore`, `RiskItem`, `KeyDate`, `ChecklistItem`. |
| `pipeline/extractor.py` | PDF → `ExtractionResult`. PyMuPDF for native text, pymupdf4llm for LLM-ready markdown, pytesseract OCR fallback. |
| `pipeline/chunker.py` | Splits large docs into overlapping page-aware chunks using tiktoken. Only triggers above 150K tokens. |
| `pipeline/llm_client.py` | Claude API call via tool use. Tool schema auto-generated from `BidAnalysis.model_json_schema()`. |
| `pipeline/analyzer.py` | Orchestrates extractor → chunker → llm_client → scorer. Use `analyze_from_extraction(extraction)` from app.py. |
| `scoring/scorer.py` | Deterministic 0–100 First-Pass Review Score from `BidAnalysis` fields. LLM is not involved in scoring. |
| `reports/generator.py` | Builds Markdown string and renders Jinja2 HTML template. Passes `sorted_risks`, `sorted_checklist`, and `contact_rows` to the template. |
| `reports/templates/report.html.j2` | Print-ready HTML report. Receives pre-sorted `sorted_risks` and `sorted_checklist` from Python — do not sort in Jinja2. Optional sections (min qualifications, eval criteria, pricing, contract term) render only when non-empty. |
| `ui/components.py` | `render_header`, `render_result_card`, `render_key_findings`, `render_disclaimer`. No tab renderers. |
| `ui/styles.py` | Minimal CSS string — light neutral theme, no dark sidebar. |

## Key conventions

**LLM extraction uses Claude tool use only.** The tool schema is auto-generated from `BidAnalysis.model_json_schema()`. Never switch to free-text parsing.

**`BidAnalysis` is the schema contract.** Changing any field requires updating: the Pydantic model, the system prompt in `llm_client.py`, the scorer, the report generator, the HTML template, and any UI that references that field. Always grep for the field name before renaming.

**Scoring is deterministic.** `scoring/scorer.py` computes the score from the validated model output using `SCORE_WEIGHTS` from `config.py`. Do not add LLM calls to the scorer.

**The score is called "First-Pass Review Score"** — not "Bid Readiness Score." The field is `review_score` (class `ReviewScore`). It reflects document completeness, not contractor readiness.

**Checklist status taxonomy.** `ChecklistItem.status` uses six values: `Present`, `Missing`, `Not Required`, `Conditional`, `Not Specified`, `Unclear`. Only `Missing` on `CRITICAL_CHECKLIST_ITEMS` (scope + deadline) reduces the score. `Not Required` and `Conditional` never reduce the score.

**Risk and checklist sort order.** Both are sorted in `reports/generator.py` and passed pre-sorted to Jinja2 (`sorted_risks`, `sorted_checklist`). The template never sorts — this prevents alphabetical sort bugs. Checklist order: Missing → Unclear → Conditional → Not Specified → Not Required → Present.

**Score labels (v1.2).** 85–100: Strong First-Pass Review · 70–84: Review Needed · 50–69: Needs Clarification · 0–49: High Risk / Incomplete. Color thresholds must be kept in sync across `scoring/scorer.py`, `ui/components.py`, and `reports/templates/report.html.j2`.

**Session state.** `app.py` stores `analysis`, `extraction`, and `uploaded_name` in `st.session_state`. Analysis runs once and is cached.

**OCR is optional.** Tesseract detected at runtime. If not installed, extraction degrades gracefully. Do not hard-fail.

**Temporary files only.** `extract_from_bytes()` writes to a tempfile and deletes it after extraction. No PDFs are stored.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | required | Claude API key |
| `BIDSCOPE_MODE` | `fast` | `fast` = Haiku (~15–30s, ~$0.005/doc); `deep` = Sonnet (~60–90s, ~$0.08/doc) |
| `BIDSCOPE_MODEL` | auto from MODE | Override model directly (e.g. `claude-sonnet-4-6`) |
| `BIDSCOPE_MODEL_DEEP` | `claude-sonnet-4-6` | Sonnet model used when `BIDSCOPE_MODE=deep` |
| `BIDSCOPE_MAX_TOKENS` | `150000` | Token count threshold before chunking activates |
