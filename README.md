# BidScope AI

AI-assisted solicitation document review. Upload a public bid document (ITB, RFP, RFQ, or similar) and download a structured report covering scope, dates, legal requirements, insurance, risks, and a bidder action checklist.

BidScope AI is a **report generator**, not a dashboard. The report is the product.

Current version: **v1.2.0**

---

## Setup

**Requirements:** Python 3.10+, Anthropic API key.

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env — set ANTHROPIC_API_KEY=your_key_here
streamlit run app.py
```

**Optional OCR** (for scanned PDFs): Install [Tesseract](https://github.com/tesseract-ocr/tesseract) and add it to your PATH. The app detects it automatically.

---

## Fast Review vs Deep Review

| Mode | Model | Speed | Cost | Use for |
|---|---|---|---|---|
| Fast Review (default) | Claude Haiku | ~15–30 sec | ~$0.005/doc | First-pass review, demos |
| Deep Review | Claude Sonnet | ~60–90 sec | ~$0.08/doc | Complex legal documents, final review prep |

**Switch modes in the app UI:** The main upload page includes a Fast Review / Deep Review selector. No restart required.

**Advanced — override via `.env`:**
```
BIDSCOPE_MODE=deep                  # use Sonnet
BIDSCOPE_MODEL=claude-sonnet-4-6    # or override model directly
```

---

## Project Structure

```
app.py                         # Streamlit entry point — rendering only
config.py                      # All constants, env var reads, score weights
requirements.txt / .env.example

pipeline/
  extractor.py                 # PDF → ExtractionResult (PyMuPDF + OCR fallback)
  chunker.py                   # Token-aware splitting for large documents
  llm_client.py                # Claude tool-use extraction + chunk merge
  analyzer.py                  # Orchestrator — call analyze_from_extraction()

models/
  bid_analysis.py              # Pydantic v2 models — the schema contract

scoring/
  scorer.py                    # Deterministic 0–100 first-pass review score

reports/
  generator.py                 # Markdown + HTML report builders
  templates/report.html.j2     # Jinja2 print-ready HTML template

ui/
  components.py                # render_result_card, render_key_findings, render_disclaimer
  styles.py                    # Minimal CSS string
```

---

## Report Sections

### Core sections (always present)

1. **Project Identification** — solicitation number, type, issuing organization, contact details, location, estimated value
2. **Executive Summary** — plain-English overview for a contractor executive
3. **Scope of Work** — main work items and deliverables
4. **Key Dates and Deadlines** — bid deadline, pre-bid meeting, question cutoff, NTP, completion
5. **Submission Requirements** — portal, format, copies, labeling, late-bid rules
6. **Required Forms and Documents** — forms the bidder must submit
7. **Legal, Contractual & Compliance Requirements** — governing law, payment terms, warranty, protest rules, etc.
8. **Insurance Requirements** — coverage types, required limits, additional insured notes
9. **Wage, Labor & Employment Requirements** — prevailing wage, EEO, safety requirements
10. **Risks and Ambiguities** — ranked by severity with why-it-matters explanation
11. **Missing Information** — items a bidder needs that are absent from the document
12. **Bidder Action Checklist** — concrete next steps before submitting
13. **Compliance Checklist** — standard solicitation items with status: Present / Missing / Not Required / Conditional / Not Specified / Unclear

### Optional sections (appear when present in document)

- **Minimum Qualifications** — eligibility requirements for RFPs/RFQs
- **Evaluation Criteria** — scoring factors and weighting
- **Pricing Requirements** — cost proposal format, rate schedules, fee structures
- **Contract Term / Renewal Options** — duration, option years, maximum term

---

## First-Pass Review Score

The score (0–100) is computed **deterministically** by `scoring/scorer.py` from the validated `BidAnalysis` object. The LLM does not score — it only extracts. The score reflects document completeness and unresolved review risk, not contractor readiness or bid quality.

**What it rewards:**
- Successful extraction of core decision information (identity, scope, dates, submission method, legal and insurance terms, action items)

**What it penalizes:**
- Unresolved High-severity risks (graduated — one High risk reduces the score, but does not collapse it)
- Missing critical items: submission deadline and scope of work

**What it does not penalize:**
- Items marked *Not Required* — the document explicitly confirmed they are not needed
- Items marked *Conditional* — these become action items, not hard gaps
- Absent non-critical boilerplate (MBE goals, Form 1295, liquidated damages, payment bond) unless context makes them material

**Labels:**

| Score | Label |
|---|---|
| 85–100 | Strong First-Pass Review |
| 70–84 | Review Needed |
| 50–69 | Needs Clarification |
| 0–49 | High Risk / Incomplete |

---

## Development

### Adding a new report section
1. Add field(s) to `models/bid_analysis.py`
2. Update the system prompt in `pipeline/llm_client.py` — both the instructions and checklist
3. Add or adjust scoring criteria in `scoring/scorer.py` and update `SCORE_WEIGHTS` in `config.py`
4. Add the section to `reports/generator.py` (Markdown)
5. Add the section to `reports/templates/report.html.j2` (HTML)
6. Update `CLAUDE.md` and `PRD.md`

### Changing the model
The main app UI includes a mode selector. For a persistent default, set `BIDSCOPE_MODE` or `BIDSCOPE_MODEL` in `.env`. No code changes needed.

### Extending the UI
`app.py` is the rendering layer only. Add UI helpers to `ui/components.py` and import them in `app.py`.

---

## Changelog

### v1.2.0 — 2026-04-28
- **Main-page mode selector** — Fast Review / Deep Review segmented control in the app UI; sidebar removed
- **Expanded compliance checklist statuses** — added Not Required, Conditional, Not Specified alongside Present / Missing / Unclear
- **Optional RFP/RFQ report sections** — Minimum Qualifications, Evaluation Criteria, Pricing Requirements, Contract Term appear when extracted
- **Rebalanced First-Pass Review Score** — no longer over-penalizes absent boilerplate; graduated risk scoring; new critical-item-only checklist penalty
- **New score labels** — Strong First-Pass Review / Review Needed / Needs Clarification / High Risk / Incomplete
- **Improved modality preservation** — recommended vs required, may vs must, not required vs not specified
- **Expanded contact extraction** — phone, fax, title, and portal URL extracted as separate fields
- **Checklist sort order** — Missing → Unclear → Conditional → Not Specified → Not Required → Present

### v1.1.0 — 2026-04-27
- **New product direction:** report generator, not dashboard — 7-tab UI replaced with clean result card + downloads
- **Fixed double extraction bug** — PDF was being extracted twice per analysis run
- **Switched default model** to Claude Haiku — 3–5× faster, ~20× cheaper
- **Increased MAX_TOKENS_OUTPUT** from 4096 to 8192 — prevents truncation on complex documents
- **Expanded schema** — added ProjectIdentification, InsuranceRequirement, wage/labor requirements, required forms, bidder action items
- **Rewrote system prompt** — removed hardcoded Davis-Bacon, fixed MBE/WBE distinction, added hallucination guard for scope, added why_it_matters field on risks
- **Renamed** "Bid Readiness Score" → "First-Pass Review Score" throughout
- **Removed page columns** from all report tables — page refs were unreliably populated
- **Fixed Jinja2 sort bug** — risks now sorted High → Medium → Low (not alphabetically)
- **New report sections** — Insurance Requirements, Wage/Labor, Required Forms, Bidder Action Checklist, Project Identification
- **JSON download** added
- **Clean neutral CSS** — replaced dark navy sidebar

### v1.0.0 — 2026-04-27
- Initial MVP: PDF upload, Claude tool-use extraction, Pydantic validation, Streamlit dashboard, Markdown/HTML export

---

## Disclaimer

BidScope AI is a human-in-the-loop first-pass review tool. It does not provide legal advice and does not make bid or no-bid decisions. All findings require review by qualified professionals.
