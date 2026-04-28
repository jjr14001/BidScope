from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field


class ProjectIdentification(BaseModel):
    solicitation_number: str = Field(description="Solicitation/bid number as printed (e.g. 'ITB 26-19482-KM'). Use 'Not found' if absent.")
    project_title: str = Field(description="Official project title as stated in the document.")
    issuing_organization: str = Field(description="Full name of the agency or organization issuing this solicitation.")
    project_type: str = Field(description="Document type: ITB, RFP, RFQ, IFB, RFQQ, or other. Infer from document if not labeled.")
    project_location: str = Field(description="City, state, or site address of the project. Use 'Not stated' if absent.")
    estimated_value: str = Field(description="Budget or engineer's estimate if stated (e.g. '$275,000'). Use 'Not stated' if absent.")
    contact_name: str = Field(description="Procurement contact or buyer name if listed. Use 'Not found' if absent.")
    contact_title: str = Field(default="Not found", description="Title or role of the procurement contact (e.g. 'Purchasing Manager'). Use 'Not found' if absent.")
    contact_email: str = Field(description="Procurement contact email if listed. Use 'Not found' if absent.")
    contact_phone: str = Field(default="Not found", description="Direct phone number for the procurement contact. Do NOT use fax numbers here. Use 'Not found' if absent.")
    contact_fax: str = Field(default="Not found", description="Fax number if listed separately. Use 'Not found' if absent.")
    portal_url: str = Field(default="Not found", description="URL for the bid portal, document download site, or submission portal (e.g. Bonfire, IonWave, DemandStar). Use 'Not found' if absent.")


class KeyDate(BaseModel):
    label: str = Field(description="Human-readable label, e.g. 'Bid Submission Deadline', 'Pre-Bid Meeting'")
    date: str = Field(description="Date and time exactly as written in the document — do not paraphrase or alter.")


class InsuranceRequirement(BaseModel):
    coverage_type: str = Field(description="Type of coverage, e.g. 'Commercial General Liability', 'Workers Compensation', 'Auto Liability', 'Umbrella/Excess', 'Professional Liability'")
    required_limit: str = Field(description="Dollar limit as stated (e.g. '$1,000,000 per occurrence'). Use 'Not specified in document' if coverage is required but limit is absent. Use 'Not required — per document' if the document explicitly states this coverage is not required.")
    notes: str = Field(description="Additional insured requirements, waiver of subrogation, primary/non-contributory, certificate timing, or other relevant notes. Use 'None noted' if nothing applies.")


class ComplianceItem(BaseModel):
    requirement: str = Field(description="Description of the legal, contractual, or regulatory requirement")
    category: str = Field(description="Category: Legal, Bonding, Licensing, Safety, Wage, Ethics, or Other")


class ChecklistItem(BaseModel):
    item: str = Field(description="Checklist item name")
    status: Literal["Present", "Missing", "Not Required", "Conditional", "Not Specified", "Unclear"] = Field(
        description=(
            "Present: clearly stated in document. "
            "Missing: expected for this solicitation type but not found. "
            "Not Required: document explicitly states this is not required. "
            "Conditional: required only if a condition applies (e.g., contract value, project type, task order). "
            "Not Specified: standard for this solicitation type but not addressed — not necessarily a gap. "
            "Unclear: related language exists but the obligation is ambiguous."
        )
    )


class RiskItem(BaseModel):
    description: str = Field(description="Clear description of the risk or ambiguity")
    why_it_matters: str = Field(description="Practical explanation of why this risk matters to the bidder — what could go wrong, what exposure it creates")
    severity: Literal["Low", "Medium", "High"] = Field(description="High: could materially affect price, eligibility, or liability. Medium: needs attention before submitting. Low: minor or informational.")
    category: str = Field(description="Category: Scope, Legal, Insurance, Bonding, Timeline, Missing Info, Financial, or Other")


class ReviewScore(BaseModel):
    score: int = Field(ge=0, le=100, description="First-pass review score from 0 to 100")
    label: str = Field(description="One of: Strong First-Pass Review, Review Needed, Needs Clarification, High Risk / Incomplete")
    rationale: str = Field(description="2-3 sentence explanation focused on document completeness and key gaps, not contractor readiness")


class BidAnalysis(BaseModel):
    # Top-level identity (kept for quick access across the app)
    document_title: str = Field(description="Short document title suitable for a report header")
    issuing_organization: str = Field(description="Name of the issuing agency or organization")

    # Richer project identification
    project_identification: ProjectIdentification

    # Core sections
    summary: str = Field(description="3-5 sentence plain-English overview of the opportunity: what it is, who issued it, what work is requested, and the most important deadline. Written for a contractor executive, not a lawyer.")
    scope: list[str] = Field(description="Bulleted list of the main work items, deliverables, and site expectations. Do not fabricate technical details if plans/specs are referenced but not included — note them as missing instead.")
    key_dates: list[KeyDate] = Field(description="All important dates and deadlines. Include: bid due date/time, bid opening, pre-bid meeting, question deadline, addenda check recommendation, award timing, Notice to Proceed, and completion timeline if stated.")
    submission_requirements: list[str] = Field(description="How, where, format, and deadline for submitting the bid. Include: portal name, hard copy address, number of copies, envelope labeling, whether fax/email is allowed, late bid rule.")
    required_forms: list[str] = Field(description="Documents and forms the bidder must submit. Examples: bid form, addenda acknowledgments, insurance certificates, workers comp certificate, bid bond, performance bond, payment bond, Conflict of Interest Questionnaire, Form 1295/Certificate of Interested Parties, references, financial statements.")
    legal_compliance: list[ComplianceItem] = Field(description="Legal, contractual, and regulatory requirements NOT covered by insurance or wage sections. Include: governing law, right to reject, award basis, warranty/guarantee, payment terms, protest rules, anti-lobbying, conflict of interest, addenda rules, no verbal interpretations, price correction limits, liquidated damages.")
    insurance_requirements: list[InsuranceRequirement] = Field(description="All insurance coverage types mentioned in the document — including those explicitly stated as not required. If coverage is required but the limit is not specified, still list it and note 'Not specified in document'. If coverage is explicitly not required, set required_limit to 'Not required — per document'.")
    wage_labor_requirements: list[str] = Field(description="Prevailing wage rules, payroll record requirements, payment frequency, overtime/holiday rules, equal opportunity requirements, safety requirements, and associated penalties. Only include what is actually stated in this document.")
    risks_and_ambiguities: list[RiskItem] = Field(description="Practical risks, ambiguities, and issues a bidder needs to investigate. Be specific and business-focused. Avoid generic boilerplate. Each risk must explain why it matters.")
    missing_information: list[str] = Field(description="Information a bidder would typically need that is absent from this document. Include: referenced plans/specs/drawings not provided, referenced attachments not included, missing bond requirements, missing insurance limits, missing payment terms, missing liquidated damages amounts, missing general/special conditions.")
    compliance_checklist: list[ChecklistItem] = Field(description="Standard solicitation checklist. Evaluate each item against what is actually present in the document. Use all six status values correctly — do not default to Missing for items that are Not Required or not applicable to this solicitation type.")
    bidder_action_items: list[str] = Field(description="Concrete action items the bidder should complete before submitting. Written as imperative sentences. When referencing a specific date or time from the document, copy it exactly as written — do not paraphrase or invent times.")

    # Optional RFP/RFQ-specific sections — leave empty if not applicable
    minimum_qualifications: list[str] = Field(default=[], description="Mandatory experience, licensing, certifications, or firm requirements that bidders must meet to be eligible. Only populate if the document explicitly states minimum qualifications. Leave empty for ITBs and documents that do not specify them.")
    evaluation_criteria: list[str] = Field(default=[], description="Scoring criteria, evaluation factors, or selection methodology. Only populate if the document describes how proposals will be scored or evaluated (RFP/RFQ). Leave empty for ITBs.")
    pricing_requirements: list[str] = Field(default=[], description="Instructions for the cost proposal, unit price schedules, rate schedules, fee structures, or pricing format. Only populate when the document gives explicit pricing instructions. Leave empty if not present.")
    contract_term: str = Field(default="", description="Contract duration, renewal options, term limits, or option years as stated in the document. Use empty string if not stated.")

    # Metadata
    review_score: ReviewScore
    extraction_confidence: Literal["High", "Medium", "Low"] = Field(
        description="High: document is clean and complete. Medium: some sections unclear or missing. Low: heavily degraded text or major sections absent."
    )
    raw_text_quality: Literal["Clean", "Degraded", "OCR"] = Field(
        default="Clean",
        description="Clean: native PDF text extracted successfully. Degraded: partial or noisy text. OCR: optical character recognition was used."
    )
