"""Deterministic first-pass review scoring based on the validated BidAnalysis model."""
from __future__ import annotations

from config import CRITICAL_CHECKLIST_ITEMS, SCORE_WEIGHTS
from models.bid_analysis import BidAnalysis, ReviewScore

_NOT_FOUND = {"", "not found", "not stated", "n/a"}


def _is_absent(val: str) -> bool:
    return val.strip().lower() in _NOT_FOUND


def compute_score(analysis: BidAnalysis) -> int:
    score = 0
    w = SCORE_WEIGHTS

    if analysis.summary and len(analysis.summary.strip()) > 20:
        score += w["summary"]

    pid = analysis.project_identification
    if (
        not _is_absent(pid.solicitation_number)
        and not _is_absent(pid.project_type)
        and not _is_absent(pid.issuing_organization)
    ):
        score += w["project_identification"]

    if len(analysis.scope) >= 2:
        score += w["scope"]

    if analysis.key_dates:
        score += w["key_dates"]

    if analysis.submission_requirements:
        score += w["submission_requirements"]

    if analysis.legal_compliance:
        score += w["legal_compliance"]

    if analysis.insurance_requirements:
        score += w["insurance_requirements"]

    if not _is_absent(pid.contact_name) or not _is_absent(pid.contact_email):
        score += w["contact_present"]

    if analysis.bidder_action_items:
        score += w["action_items"]

    # Graduated: high risks
    high_risks = [r for r in analysis.risks_and_ambiguities if r.severity == "High"]
    if len(high_risks) == 0:
        score += w["no_high_risks"]
    elif len(high_risks) == 1:
        score += w["no_high_risks"] // 2

    # Graduated: medium risks
    medium_risks = [r for r in analysis.risks_and_ambiguities if r.severity == "Medium"]
    if len(medium_risks) <= 2:
        score += w["few_medium_risks"]
    elif len(medium_risks) <= 4:
        score += w["few_medium_risks"] // 2

    # Critical checklist: only penalize when truly critical items are Missing
    # Not Required / Conditional / Not Specified do not reduce score
    critical_missing = [
        c for c in analysis.compliance_checklist
        if c.item in CRITICAL_CHECKLIST_ITEMS and c.status == "Missing"
    ]
    if not critical_missing:
        score += w["critical_checklist"]

    return min(score, 100)


def score_to_label(score: int) -> str:
    if score >= 85:
        return "Strong First-Pass Review"
    if score >= 70:
        return "Review Needed"
    if score >= 50:
        return "Needs Clarification"
    return "High Risk / Incomplete"


def build_rationale(analysis: BidAnalysis, score: int) -> str:
    high_risks = [r for r in analysis.risks_and_ambiguities if r.severity == "High"]
    medium_risks = [r for r in analysis.risks_and_ambiguities if r.severity == "Medium"]
    critical_missing = [
        c for c in analysis.compliance_checklist
        if c.item in CRITICAL_CHECKLIST_ITEMS and c.status == "Missing"
    ]
    conditional_items = [
        c for c in analysis.compliance_checklist if c.status == "Conditional"
    ]
    unclear_items = [
        c for c in analysis.compliance_checklist if c.status == "Unclear"
    ]
    parts: list[str] = []

    if score >= 85:
        parts.append(
            f"This solicitation scored {score}/100 — core requirements are well-documented "
            f"and the document provides sufficient information for a first-pass review."
        )
    elif score >= 70:
        parts.append(
            f"This solicitation scored {score}/100 — key sections are present but several "
            f"items require clarification or follow-up before pursuing."
        )
    elif score >= 50:
        parts.append(
            f"This solicitation scored {score}/100 — core information was extracted but "
            f"notable gaps or ambiguities require resolution before bidding."
        )
    else:
        parts.append(
            f"This solicitation scored {score}/100 — significant gaps or high-risk issues "
            f"were identified that require resolution before this document is actionable."
        )

    if critical_missing:
        items = ", ".join(c.item for c in critical_missing)
        parts.append(f"Critical missing: {items}.")

    if high_risks:
        cats = ", ".join(dict.fromkeys(r.category for r in high_risks[:3]))
        parts.append(f"High-severity issues flagged in: {cats}.")

    if conditional_items or unclear_items:
        count = len(conditional_items) + len(unclear_items)
        parts.append(
            f"{count} checklist item(s) are conditional or unclear and should be confirmed "
            f"before submission."
        )
    elif medium_risks:
        parts.append(
            f"{len(medium_risks)} medium-severity issue(s) noted — review before finalizing bid."
        )

    if analysis.missing_information:
        parts.append(
            f"{len(analysis.missing_information)} referenced item(s) were not included in this document "
            f"and should be obtained prior to pricing."
        )

    parts.append("Human review is required before making a pursuit decision.")
    return " ".join(parts)


def apply_score(analysis: BidAnalysis) -> BidAnalysis:
    """Compute and overwrite review_score with the deterministic score."""
    score = compute_score(analysis)
    label = score_to_label(score)
    rationale = build_rationale(analysis, score)

    analysis.review_score = ReviewScore(
        score=score,
        label=label,
        rationale=rationale,
    )
    return analysis
