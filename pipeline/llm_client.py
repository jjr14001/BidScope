"""Claude API wrapper using tool use for guaranteed structured extraction."""
from __future__ import annotations

import time

import anthropic

from config import ANTHROPIC_API_KEY, MAX_TOKENS_OUTPUT, MODEL
from models.bid_analysis import BidAnalysis

_SYSTEM_PROMPT = """You are an expert procurement analyst helping a contractor review a public solicitation document.

The document you are analyzing was ISSUED BY an owner, government agency, or public entity. \
It is a solicitation — such as an Invitation to Bid (ITB), Request for Proposals (RFP), \
Request for Qualifications (RFQ), or similar. Your job is to extract structured information \
that helps a prospective bidder or contractor understand the opportunity and prepare a response.

Use the extract_bid_analysis tool to return all findings. Be thorough, precise, and conservative.

## Critical extraction rules

**Scope of work:**
If the document references plans, drawings, specifications, general conditions, special conditions, \
or other attachments that are NOT included in the provided text, do NOT infer or fabricate technical \
details. List those referenced documents in missing_information as "Referenced but not provided: [name]."

**Insurance requirements:**
List every coverage type mentioned. If a coverage type is required but the dollar limit is not \
stated in the document, set required_limit to "Not specified in document" — this is a flaggable \
gap, not a reason to omit the item.

**Prevailing wage:**
Only mention Davis-Bacon Act if the document specifically references it. For Texas public projects, \
note Chapter 2258 of the Texas Government Code if the document references prevailing wage. \
Do not assume a wage law applies if it is not stated.

**Equal opportunity and diversity requirements:**
Distinguish between two separate checklist items:
- "Equal opportunity / nondiscrimination language" — mark Present if any EEO or nondiscrimination \
  language exists.
- "Specific MBE/WBE/DBE participation goals" — mark Present ONLY if numeric participation goals, \
  set-aside requirements, or mandatory subcontracting targets are explicitly stated.

**Risks and ambiguities:**
Each risk must include a why_it_matters explanation that is practical and specific to a bidder. \
Avoid generic boilerplate. Focus on: open-ended liability, missing specifications that affect pricing, \
unclear submission requirements, missing forms, one-sided contract terms, ambiguous insurance thresholds, \
and missing information that must be resolved before pricing.

**Page references:**
The page_refs fields have been removed from this schema. Do not attempt to include them.

**Missing information:**
Flag all of the following if not clearly present in the document: full plans and specifications, \
general conditions, special conditions, bid bond requirement and amount, performance bond requirement \
and amount, payment bond requirement and amount, insurance dollar limits, liquidated damages amount, \
payment terms, change order process, addenda that may exist but are not included.

## Compliance checklist status definitions

Use the following six status values — do not default to Missing for items that are inapplicable:
- **Present**: clearly and explicitly stated in the document.
- **Missing**: expected for this type of solicitation and not found at all.
- **Not Required**: the document explicitly states this item is not required.
- **Conditional**: required only if a condition applies (e.g., contract value threshold, project type, task order). "May be required if..." → Conditional.
- **Not Specified**: standard for this solicitation type but not addressed. Not necessarily a gap.
- **Unclear**: related language exists but the obligation is ambiguous.

Do NOT mark an item as Present if the document only says it "may" be required.
Do NOT mark an item as Missing if the document explicitly says it is not required.
Do NOT mark all absent boilerplate as Missing — use Not Specified or Not Required where appropriate.

## Compliance checklist items to evaluate

Evaluate each of the following using the six status values above:
- Scope of work defined
- Submission deadline stated
- Bid bond / bid security requirement
- Performance bond requirement
- Payment bond requirement
- Insurance requirements referenced
- Prevailing wage requirements
- Equal opportunity / nondiscrimination language
- Specific MBE/WBE/DBE participation goals
- Liquidated damages clause
- Indemnification / hold harmless clause
- Conflict of interest / ethics disclosure requirement
- Addenda acknowledgment requirement
- Certificate of Interested Parties (Form 1295) requirement
- References or past project experience required
- Licensing or registration requirements

## Modality and precision

Preserve the exact obligation language from the document. Do not upgrade:
- "recommended" to "required" or "must"
- "may" to "shall" or "must"
- "optional" to "mandatory"

If the document says a meeting is optional or recommended, say so explicitly in the relevant sections.
If a form or requirement "may be required depending on [condition]", mark it Conditional in the checklist — not Present and not Missing.
If the document says an item "is not required", mark it Not Required — do not omit it from the relevant section.

## Contact fields

Extract phone and fax separately. A fax number is NOT a phone number — do not label a fax as "phone."
If a bid portal URL is provided (e.g., Bonfire, IonWave, DemandStar, city procurement portal), include it in portal_url.
If the contact has a title or role, include it in contact_title.

## Action item date accuracy

When an action item references a specific date or time extracted from the document, copy the date and time string exactly as written in the document. Do not paraphrase, round, or invent times. If the document says "9:30 AM", write "9:30 AM" — not "9:00 AM."

## Legal and construction terminology

Copy common procurement and construction terms exactly as they appear. Do not substitute:
- "substantial completion" with "project completion" or "completion date"
- "verbal interpretations" or "oral interpretations" with any paraphrase
- "Notice to Proceed" with "start date" or "start of work"
- "bid security" with "bid bond" unless the document uses that specific term
- "final completion" with "substantial completion"

## Insurance requirements — include not-required coverages

If the document explicitly states a coverage type is NOT required, still list it in insurance_requirements with required_limit = "Not required — per document". This tells the bidder the item was evaluated and confirmed not required.

## Optional sections — populate only when present

The following fields should only be populated when the document explicitly addresses them:

**minimum_qualifications**: List any mandatory experience, certifications, licensing, financial capacity, or firm requirements a bidder must meet to be eligible. Leave as empty list for ITBs and documents that do not state minimums.

**evaluation_criteria**: List scoring criteria, evaluation factors, or selection methodology (e.g., "Technical Approach — 40 points"). Only populate for RFPs and RFQs that describe how proposals are scored. Leave empty for ITBs.

**pricing_requirements**: List explicit instructions for the cost proposal, unit price schedules, rate schedules, not-to-exceed amounts, or pricing format requirements. Leave empty if not present.

**contract_term**: State the contract duration, option years, renewal terms, or maximum term as written in the document. Use empty string if not stated."""

_TOOL_DEF = {
    "name": "extract_bid_analysis",
    "description": "Extract all structured bid analysis data from the solicitation document.",
    "input_schema": BidAnalysis.model_json_schema(),
}


def _call_claude(text: str, client: anthropic.Anthropic, model: str = MODEL, is_retry: bool = False) -> BidAnalysis:
    system = _SYSTEM_PROMPT
    if is_retry:
        system += "\n\nIMPORTANT: You must call the extract_bid_analysis tool. Do not respond with plain text."

    response = client.messages.create(
        model=model,
        max_tokens=MAX_TOKENS_OUTPUT,
        system=[
            {
                "type": "text",
                "text": system,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        tools=[_TOOL_DEF],
        tool_choice={"type": "tool", "name": "extract_bid_analysis"},
        messages=[{"role": "user", "content": text}],
    )

    for block in response.content:
        if block.type == "tool_use" and block.name == "extract_bid_analysis":
            return BidAnalysis.model_validate(block.input)

    raise ValueError("Claude did not return a tool_use block")


def extract_analysis(document_text: str, model: str = MODEL) -> BidAnalysis:
    """Send document text to Claude and return a validated BidAnalysis."""
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    try:
        return _call_claude(document_text, client, model)
    except Exception:
        time.sleep(2)
        return _call_claude(document_text, client, model, is_retry=True)


def merge_chunk_analyses(analyses: list[BidAnalysis], full_text: str, model: str = MODEL) -> BidAnalysis:
    """Merge results from multiple chunk extractions into one coherent BidAnalysis."""
    if len(analyses) == 1:
        return analyses[0]

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    seen_dates: set[str] = set()
    all_dates = []
    for a in analyses:
        for d in a.key_dates:
            key = d.label.lower() + d.date.lower()
            if key not in seen_dates:
                seen_dates.add(key)
                all_dates.append(d)

    seen_risks: set[str] = set()
    all_risks = []
    for a in analyses:
        for r in a.risks_and_ambiguities:
            if r.description not in seen_risks:
                seen_risks.add(r.description)
                all_risks.append(r)

    seen_compliance: set[str] = set()
    all_compliance = []
    for a in analyses:
        for c in a.legal_compliance:
            if c.requirement not in seen_compliance:
                seen_compliance.add(c.requirement)
                all_compliance.append(c)

    seen_insurance: set[str] = set()
    all_insurance = []
    for a in analyses:
        for i in a.insurance_requirements:
            if i.coverage_type not in seen_insurance:
                seen_insurance.add(i.coverage_type)
                all_insurance.append(i)

    seen_scope: set[str] = set()
    all_scope = []
    for a in analyses:
        for s in a.scope:
            if s not in seen_scope:
                seen_scope.add(s)
                all_scope.append(s)

    seen_sub: set[str] = set()
    all_sub = []
    for a in analyses:
        for s in a.submission_requirements:
            if s not in seen_sub:
                seen_sub.add(s)
                all_sub.append(s)

    seen_forms: set[str] = set()
    all_forms = []
    for a in analyses:
        for f in a.required_forms:
            if f not in seen_forms:
                seen_forms.add(f)
                all_forms.append(f)

    seen_wage: set[str] = set()
    all_wage = []
    for a in analyses:
        for w in a.wage_labor_requirements:
            if w not in seen_wage:
                seen_wage.add(w)
                all_wage.append(w)

    seen_missing: set[str] = set()
    all_missing = []
    for a in analyses:
        for m in a.missing_information:
            if m not in seen_missing:
                seen_missing.add(m)
                all_missing.append(m)

    seen_actions: set[str] = set()
    all_actions = []
    for a in analyses:
        for ac in a.bidder_action_items:
            if ac not in seen_actions:
                seen_actions.add(ac)
                all_actions.append(ac)

    base = analyses[0]

    partial_summaries = "\n".join(f"- {a.summary}" for a in analyses)
    merge_prompt = (
        f"The following solicitation document was analyzed in chunks. Partial summaries:\n"
        f"{partial_summaries}\n\n"
        f"Write a single cohesive 3-5 sentence plain-English summary of the overall solicitation "
        f"for a contractor executive. Include: what it is, who issued it, what work is requested, "
        f"and the most important deadline."
    )
    summary_resp = client.messages.create(
        model=model,
        max_tokens=512,
        messages=[{"role": "user", "content": merge_prompt}],
    )
    merged_summary = summary_resp.content[0].text.strip() if summary_resp.content else base.summary

    worst_quality = max(
        (a.raw_text_quality for a in analyses),
        key=lambda q: {"Clean": 0, "Degraded": 1, "OCR": 2}[q],
    )
    worst_confidence = min(
        (a.extraction_confidence for a in analyses),
        key=lambda c: {"High": 2, "Medium": 1, "Low": 0}[c],
    )

    return BidAnalysis(
        document_title=base.document_title,
        issuing_organization=base.issuing_organization,
        project_identification=base.project_identification,
        summary=merged_summary,
        scope=all_scope,
        key_dates=all_dates,
        submission_requirements=all_sub,
        required_forms=all_forms,
        legal_compliance=all_compliance,
        insurance_requirements=all_insurance,
        wage_labor_requirements=all_wage,
        risks_and_ambiguities=all_risks,
        missing_information=all_missing,
        compliance_checklist=base.compliance_checklist,
        bidder_action_items=all_actions,
        review_score=base.review_score,
        extraction_confidence=worst_confidence,
        raw_text_quality=worst_quality,
    )
