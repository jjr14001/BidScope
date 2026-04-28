"""Generate Markdown and HTML reports from a BidAnalysis result."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from config import APP_NAME, APP_VERSION, DISCLAIMER
from models.bid_analysis import BidAnalysis

_TEMPLATE_DIR = Path(__file__).parent / "templates"

_SEVERITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}

_CHECKLIST_STATUS_ORDER = {
    "Missing": 0,
    "Unclear": 1,
    "Conditional": 2,
    "Not Specified": 3,
    "Not Required": 4,
    "Present": 5,
}

_NOT_FOUND = {"", "not found", "not stated", "n/a"}


def _sorted_risks(analysis: BidAnalysis):
    return sorted(analysis.risks_and_ambiguities, key=lambda r: _SEVERITY_ORDER.get(r.severity, 9))


def _sorted_checklist(analysis: BidAnalysis):
    return sorted(analysis.compliance_checklist, key=lambda c: _CHECKLIST_STATUS_ORDER.get(c.status, 9))


def _contact_rows(pid) -> list[tuple[str, str]]:
    """Return non-empty contact fields as (label, value) pairs."""
    rows = []
    fields = [
        ("Procurement Contact", pid.contact_name),
        ("Contact Title", pid.contact_title),
        ("Contact Email", pid.contact_email),
        ("Contact Phone", pid.contact_phone),
        ("Contact Fax", pid.contact_fax),
        ("Bid Portal / URL", pid.portal_url),
    ]
    for label, val in fields:
        if val and val.strip().lower() not in _NOT_FOUND:
            rows.append((label, val))
    return rows


def generate_markdown(analysis: BidAnalysis) -> str:
    s = analysis
    r = s.review_score
    pid = s.project_identification
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines: list[str] = [
        f"# {APP_NAME} — Solicitation Review Report",
        f"*Generated: {ts} | Version: {APP_VERSION}*",
        "",
        f"> {DISCLAIMER}",
        "",
        "---",
        "",
        f"## {s.document_title}",
        f"**Issued by:** {s.issuing_organization}",
        f"**Text Quality:** {s.raw_text_quality} | **Extraction Confidence:** {s.extraction_confidence}",
        "",
        f"## First-Pass Review Score: {r.score}/100 — {r.label}",
        "",
        r.rationale,
        "",
        "---",
        "",
        "## 1. Project Identification",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Solicitation Number | {pid.solicitation_number} |",
        f"| Document Type | {pid.project_type} |",
        f"| Project Title | {pid.project_title} |",
        f"| Issuing Organization | {pid.issuing_organization} |",
        f"| Project Location | {pid.project_location} |",
        f"| Estimated Value | {pid.estimated_value} |",
    ]
    for label, val in _contact_rows(pid):
        lines.append(f"| {label} | {val} |")

    lines += ["", "---", "", "## 2. Executive Summary", "", s.summary, "", "---", "", "## 3. Scope of Work", ""]
    if s.scope:
        for item in s.scope:
            lines.append(f"- {item}")
    else:
        lines.append("*No scope items identified. Plans and specifications may be referenced but not included.*")

    lines += ["", "---", "", "## 4. Key Dates and Deadlines", ""]
    if s.key_dates:
        lines.append("| Date/Time | Description |")
        lines.append("|---|---|")
        for d in s.key_dates:
            lines.append(f"| {d.date} | {d.label} |")
    else:
        lines.append("*No key dates identified.*")

    lines += ["", "---", "", "## 5. Submission Requirements", ""]
    if s.submission_requirements:
        for item in s.submission_requirements:
            lines.append(f"- {item}")
    else:
        lines.append("*No submission requirements identified.*")

    lines += ["", "---", "", "## 6. Required Forms and Documents", ""]
    if s.required_forms:
        for item in s.required_forms:
            lines.append(f"- {item}")
    else:
        lines.append("*No required forms identified.*")

    # Optional RFP/RFQ sections
    sec = 7
    if s.minimum_qualifications:
        lines += ["", "---", "", f"## {sec}. Minimum Qualifications", ""]
        for item in s.minimum_qualifications:
            lines.append(f"- {item}")
        sec += 1

    if s.evaluation_criteria:
        lines += ["", "---", "", f"## {sec}. Evaluation Criteria", ""]
        for item in s.evaluation_criteria:
            lines.append(f"- {item}")
        sec += 1

    if s.pricing_requirements:
        lines += ["", "---", "", f"## {sec}. Pricing Requirements", ""]
        for item in s.pricing_requirements:
            lines.append(f"- {item}")
        sec += 1

    if s.contract_term:
        lines += ["", "---", "", f"## {sec}. Contract Term", "", s.contract_term]
        sec += 1

    lines += ["", "---", "", f"## {sec}. Legal, Contractual & Compliance Requirements", ""]
    if s.legal_compliance:
        for c in s.legal_compliance:
            lines.append(f"- **[{c.category}]** {c.requirement}")
    else:
        lines.append("*No legal or compliance requirements identified.*")
    sec += 1

    lines += ["", "---", "", f"## {sec}. Insurance Requirements", ""]
    if s.insurance_requirements:
        lines.append("| Coverage Type | Required Limit | Notes |")
        lines.append("|---|---|---|")
        for ins in s.insurance_requirements:
            lines.append(f"| {ins.coverage_type} | {ins.required_limit} | {ins.notes} |")
    else:
        lines.append("*No insurance requirements identified.*")
    sec += 1

    lines += ["", "---", "", f"## {sec}. Wage, Labor & Employment Requirements", ""]
    if s.wage_labor_requirements:
        for item in s.wage_labor_requirements:
            lines.append(f"- {item}")
    else:
        lines.append("*No wage or labor requirements identified.*")
    sec += 1

    lines += ["", "---", "", f"## {sec}. Risks and Ambiguities", ""]
    if s.risks_and_ambiguities:
        lines.append("| Severity | Category | Description | Why It Matters |")
        lines.append("|---|---|---|---|")
        for risk in _sorted_risks(s):
            lines.append(
                f"| **{risk.severity}** | {risk.category} | {risk.description} | {risk.why_it_matters} |"
            )
    else:
        lines.append("*No significant risks or ambiguities identified.*")
    sec += 1

    lines += ["", "---", "", f"## {sec}. Missing Information", ""]
    if s.missing_information:
        for item in s.missing_information:
            lines.append(f"- {item}")
    else:
        lines.append("*No critical missing information identified.*")
    sec += 1

    lines += ["", "---", "", f"## {sec}. Bidder Action Checklist", ""]
    if s.bidder_action_items:
        for item in s.bidder_action_items:
            lines.append(f"- [ ] {item}")
    else:
        lines.append("*No action items generated.*")
    sec += 1

    lines += ["", "---", "", f"## {sec}. Compliance Checklist", ""]
    if s.compliance_checklist:
        lines.append("| Status | Item |")
        lines.append("|---|---|")
        icons = {
            "Present": "✓",
            "Missing": "✗",
            "Not Required": "—",
            "Conditional": "?",
            "Not Specified": "·",
            "Unclear": "~",
        }
        for c in _sorted_checklist(s):
            icon = icons.get(c.status, "?")
            lines.append(f"| {icon} {c.status} | {c.item} |")
    else:
        lines.append("*No checklist data available.*")

    lines += ["", "---", "", f"*{DISCLAIMER}*", ""]
    return "\n".join(lines)


def generate_html(analysis: BidAnalysis) -> str:
    env = Environment(loader=FileSystemLoader(str(_TEMPLATE_DIR)), autoescape=True)
    template = env.get_template("report.html.j2")
    return template.render(
        analysis=analysis,
        app_name=APP_NAME,
        app_version=APP_VERSION,
        disclaimer=DISCLAIMER,
        generated_at=datetime.now().strftime("%B %d, %Y at %H:%M"),
        sorted_risks=_sorted_risks(analysis),
        sorted_checklist=_sorted_checklist(analysis),
        contact_rows=_contact_rows(analysis.project_identification),
    )
