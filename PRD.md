# BidScope AI — Product Requirements Document

**Version:** 1.2  
**Status:** v1.2 — Report Generator Mode  
**Last updated:** 2026-04-28

---

## 1. Problem Statement

Teams reviewing bid solicitations (ITBs, RFPs, RFQs) spend significant time on first-pass review before a human expert can make a pursuit decision. Documents are long, inconsistent in structure, and easy to misread under time pressure. Critical dates, insurance requirements, and contract risks are often buried.

**BidScope AI converts solicitation documents into structured review reports** so teams can reduce first-pass review time, standardize intake, and identify risks earlier.

---

## 2. What this tool analyzes

BidScope AI reads documents issued **by** an owner, government, or agency — solicitations asking contractors to bid. It does **not** analyze a contractor's submitted bid.

Supported document types: ITB, RFP, RFQ, IFB, bid packages, construction solicitations, public procurement documents.

---

## 3. Target Users

| User | Need |
|---|---|
| Bid/Proposal Manager | Fast first-pass read before routing to estimators or legal |
| Executive | One-page summary for a pursue/no-pursue decision |
| Estimator | Scope clarity, submission requirements, and pricing risks |
| Project Manager | Key dates and compliance requirements extracted early |

---

## 4. Design Principles

1. **Human in the loop.** This tool accelerates review — it does not make decisions. Every output surface includes a disclaimer.
2. **The report is the product.** The Streamlit UI is a clean intake and export interface. The generated report is the deliverable.
3. **Structured over narrative.** Outputs are tables, bullets, and badges — not paragraphs that require re-reading.
4. **Honest about gaps.** If plans/specs are referenced but not included, say so. Do not fabricate technical scope.
5. **Deterministic scoring.** The score is computed from extracted data by Python, not by the LLM. It is auditable.
6. **Fast to demo, safe to extend.** Haiku default for speed. Clean module architecture for extensibility.

---

## 5. Features

### P0 — Complete (v1.2)

| # | Feature |
|---|---|
| 1 | PDF upload with size validation |
| 2 | Page-aware text extraction (PyMuPDF + pymupdf4llm) |
| 3 | OCR fallback for scanned PDFs (pytesseract) |
| 4 | Claude tool-use structured extraction |
| 5 | Pydantic v2 validation of all LLM output |
| 6 | Project Identification (solicitation number, type, org, contact, phone, fax, portal URL, location, budget) |
| 7 | Executive summary |
| 8 | Scope of work |
| 9 | Key dates and deadlines |
| 10 | Submission requirements |
| 11 | Required forms and documents |
| 12 | Legal, contractual, and compliance requirements |
| 13 | Insurance requirements (coverage type, limit, notes; includes explicitly not-required coverages) |
| 14 | Wage, labor, and employment requirements |
| 15 | Risks and ambiguities (severity, category, why it matters) |
| 16 | Missing information detection |
| 17 | Bidder action checklist |
| 18 | Compliance checklist (Present / Missing / Not Required / Conditional / Not Specified / Unclear) |
| 19 | First-Pass Review Score (0–100, deterministic) |
| 20 | Clean single-panel upload/analyze/download UI |
| 21 | Downloadable Markdown report |
| 22 | Downloadable HTML report (print-ready) |
| 23 | Downloadable JSON |
| 24 | Inline HTML report preview |
| 25 | Token-aware chunking for large documents |
| 26 | Fast Review / Deep Review mode selector in main app UI |
| 27 | Prompt caching for cost efficiency |
| 28 | Optional RFP/RFQ sections: Minimum Qualifications, Evaluation Criteria, Pricing Requirements, Contract Term |

### P1 — Next iteration

| # | Feature | Notes |
|---|---|---|
| 29 | PDF export | Use print-to-PDF from HTML for now |
| 30 | Session history | Analyze multiple docs in one session |
| 31 | Risk heat map | Visual severity breakdown |
| 32 | Custom checklist items | User-configurable |
| 33 | Pre-bid meeting calendar export | .ics file from extracted dates |

### P2 — Future

- Multi-document comparison
- Vendor scoring matrix
- RAG search over previous bids
- Cloud deployment
- User authentication
- Integration with SharePoint, Google Drive, or email
- Bid/no-bid recommendation engine
- Human annotation workflow

---

## 6. Data Model

All extracted data flows through `models/bid_analysis.py`. Key top-level fields:

```
BidAnalysis
├── document_title, issuing_organization
├── project_identification (ProjectIdentification)
│     └── solicitation_number, project_title, project_type, project_location,
│         estimated_value, issuing_organization,
│         contact_name, contact_title, contact_email, contact_phone, contact_fax,
│         portal_url
├── summary
├── scope (list[str])
├── key_dates (list[KeyDate])
│     └── label, date
├── submission_requirements (list[str])
├── required_forms (list[str])
├── legal_compliance (list[ComplianceItem])
│     └── requirement, category
├── insurance_requirements (list[InsuranceRequirement])
│     └── coverage_type, required_limit, notes
├── wage_labor_requirements (list[str])
├── risks_and_ambiguities (list[RiskItem])
│     └── description, why_it_matters, severity (High/Medium/Low), category
├── missing_information (list[str])
├── compliance_checklist (list[ChecklistItem])
│     └── item, status (Present/Missing/Not Required/Conditional/Not Specified/Unclear)
├── bidder_action_items (list[str])
├── minimum_qualifications (list[str], default=[])    # optional — RFP/RFQ
├── evaluation_criteria (list[str], default=[])       # optional — RFP/RFQ
├── pricing_requirements (list[str], default=[])      # optional — RFP/RFQ
├── contract_term (str, default="")                   # optional
├── review_score (ReviewScore)
│     └── score (0–100), label, rationale
├── extraction_confidence (High/Medium/Low)
└── raw_text_quality (Clean/Degraded/OCR)
```

---

## 7. Scoring

Score computed deterministically in `scoring/scorer.py` using `SCORE_WEIGHTS` from `config.py`. The LLM does not score.

### Philosophy

The First-Pass Review Score measures two things:

- **Extraction completeness (~70%)** — did the tool successfully pull core decision information from this document?
- **Unresolved material risk (~30%)** — are there high-severity issues or missing critical items a bidder cannot ignore?

It is **not** a bid quality score and does **not** recommend pursue/no-pursue. A document can score well even if it has gaps, as long as those gaps are clearly identified.

### Score weights

| Criterion | Points |
|---|---|
| Summary present | 8 |
| Project identification extracted (issuer + number + type) | 8 |
| Scope items present (≥ 2) | 8 |
| Key dates present | 10 |
| Submission requirements present | 10 |
| Legal compliance items present | 7 |
| Insurance requirements present | 5 |
| Contact name or email present | 4 |
| Bidder action items generated | 5 |
| High-severity risks (graduated: 0 = 12 pts, 1 = 6 pts, 2+ = 0) | 12 |
| Medium-severity risks (graduated: 0–2 = 8 pts, 3–4 = 4 pts, 5+ = 0) | 8 |
| Critical checklist items not Missing (scope + deadline only) | 10 |

**Maximum possible: 95 pts, capped at 100.**

### Checklist scoring rules

Only two checklist items reduce the score when marked *Missing*:
- Scope of work defined
- Submission deadline stated

All other checklist statuses — Not Required, Conditional, Not Specified, Unclear — **do not directly reduce the score**. They surface in the report and rationale for human review. Missing generic boilerplate (MBE goals, liquidated damages clause, Form 1295, payment bond) does not automatically penalize the score.

### Labels

| Score | Label |
|---|---|
| 85–100 | Strong First-Pass Review |
| 70–84 | Review Needed |
| 50–69 | Needs Clarification |
| 0–49 | High Risk / Incomplete |

A score in the 50–69 range means core information was extracted but notable gaps or ambiguities need resolution. A score below 50 indicates significant gaps, high-risk issues, or extraction failure.

---

## 8. Tech Stack

| Concern | Choice |
|---|---|
| UI | Streamlit |
| LLM | Claude API (Haiku default, Sonnet for deep mode) |
| PDF extraction | PyMuPDF + pymupdf4llm |
| OCR | pytesseract + pdf2image (optional) |
| Validation | Pydantic v2 |
| Token counting | tiktoken |
| Report export | Markdown (f-string) + Jinja2 HTML |
| Env config | python-dotenv |

---

## 9. Non-Goals

- Does not provide legal advice
- Does not make bid/no-bid decisions
- Does not store data between sessions
- Does not authenticate users
- Does not analyze contractor-submitted bids
- Does not replace estimators, lawyers, or operations reviewers
