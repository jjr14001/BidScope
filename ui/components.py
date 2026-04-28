"""Reusable Streamlit UI components for BidScope AI."""
from __future__ import annotations

import streamlit as st

from models.bid_analysis import BidAnalysis


def render_header(app_name: str, tagline: str) -> None:
    st.markdown(f"## {app_name}")
    st.caption(tagline)


def render_result_card(analysis: BidAnalysis) -> None:
    score = analysis.review_score.score
    label = analysis.review_score.label
    pid = analysis.project_identification

    if score >= 85:
        color = "#2e7d32"
        bg = "#f0f7f0"
        border = "#2e7d32"
    elif score >= 70:
        color = "#bf6000"
        bg = "#fff8f0"
        border = "#bf6000"
    elif score >= 50:
        color = "#a07800"
        bg = "#fffbf0"
        border = "#a07800"
    else:
        color = "#a50000"
        bg = "#fff0f0"
        border = "#a50000"

    st.markdown(
        f"""
        <div style="
            background:{bg};
            border-left:4px solid {border};
            border-radius:5px;
            padding:16px 20px;
            margin-bottom:16px;
        ">
          <div style="font-size:0.75rem;color:#666;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:4px;">
            First-Pass Review Score
          </div>
          <div style="display:flex;align-items:baseline;gap:10px;margin-bottom:6px;">
            <span style="font-size:2.2rem;font-weight:800;color:{color};">{score}</span>
            <span style="font-size:1rem;font-weight:700;color:#1e3a5f;">{label}</span>
          </div>
          <div style="font-size:0.8rem;color:#444;">{analysis.review_score.rationale}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Document**")
        st.write(analysis.document_title)
        st.markdown("**Issuing Organization**")
        st.write(analysis.issuing_organization)
        st.markdown("**Solicitation Number**")
        st.write(pid.solicitation_number)
    with col2:
        st.markdown("**Document Type**")
        st.write(pid.project_type)
        st.markdown("**Estimated Value**")
        st.write(pid.estimated_value)
        st.markdown("**Text Quality / Confidence**")
        st.write(f"{analysis.raw_text_quality} / {analysis.extraction_confidence}")


def render_key_findings(analysis: BidAnalysis) -> None:
    top = sorted(
        analysis.risks_and_ambiguities,
        key=lambda r: {"High": 0, "Medium": 1, "Low": 2}.get(r.severity, 3),
    )[:3]

    if not top and not analysis.missing_information:
        st.success("No significant issues identified in this document.")
        return

    st.markdown("**Key Findings**")
    for risk in top:
        color = {"High": "#a50000", "Medium": "#bf6000", "Low": "#2e7d32"}.get(risk.severity, "#444")
        st.markdown(
            f'<span style="color:{color};font-weight:700;">[{risk.severity}]</span> '
            f'**{risk.category}** — {risk.description}',
            unsafe_allow_html=True,
        )

    if analysis.missing_information:
        st.markdown(
            f'<span style="color:#bf6000;font-weight:700;">[Missing]</span> '
            f'{len(analysis.missing_information)} expected item(s) not found in this document.',
            unsafe_allow_html=True,
        )


def render_disclaimer(disclaimer: str) -> None:
    st.markdown(
        f'<div style="font-size:0.72rem;color:#999;border-top:1px solid #e8e8e8;'
        f'padding-top:10px;margin-top:16px;line-height:1.6;">{disclaimer}</div>',
        unsafe_allow_html=True,
    )
