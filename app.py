"""BidScope AI — Streamlit entry point."""
from __future__ import annotations

import json

import streamlit as st
import streamlit.components.v1 as components

from config import (
    ACCEPTED_FILE_TYPES,
    ANALYSIS_MODE,
    ANTHROPIC_API_KEY,
    APP_NAME,
    APP_TAGLINE,
    APP_VERSION,
    DISCLAIMER,
    MAX_UPLOAD_MB,
    MODEL,
    MODEL_DEEP,
    MODEL_FAST,
)
from pipeline.analyzer import analyze_from_extraction
from pipeline.extractor import extract_from_bytes
from reports.generator import generate_html, generate_markdown
from ui.components import render_disclaimer, render_header, render_key_findings, render_result_card
from ui.styles import CUSTOM_CSS

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title=APP_NAME,
    page_icon="📄",
    layout="centered",
    initial_sidebar_state="collapsed",
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ── Sidebar (minimal — mode selection is on the main page) ────────────────────
with st.sidebar:
    st.markdown(f"**{APP_NAME}** · v{APP_VERSION}")
    st.markdown("---")
    st.caption(DISCLAIMER)

# ── API key guard ──────────────────────────────────────────────────────────────
if not ANTHROPIC_API_KEY:
    render_header(APP_NAME, APP_TAGLINE)
    st.error(
        "**ANTHROPIC_API_KEY is not configured.** "
        "Create a `.env` file from `.env.example` and add your Anthropic API key, then restart the app."
    )
    st.stop()

# ── Upload screen ──────────────────────────────────────────────────────────────
if "analysis" not in st.session_state or st.session_state.analysis is None:
    render_header(APP_NAME, APP_TAGLINE)
    st.markdown(
        "Upload a public solicitation document — ITB, RFP, RFQ, bid package, or similar. "
        "BidScope AI extracts key requirements and generates a structured review report."
    )
    st.markdown("")

    # ── Analysis Mode selector ─────────────────────────────────────────────────
    st.markdown("**Analysis Mode**")
    st.caption("Choose how deeply BidScope AI should review this document.")

    _default_mode = "Deep Review" if ANALYSIS_MODE == "deep" else "Fast Review"
    selected_mode = st.segmented_control(
        "mode",
        options=["Fast Review", "Deep Review"],
        default=_default_mode,
        label_visibility="collapsed",
    )
    if not selected_mode:
        selected_mode = _default_mode

    selected_model = MODEL_DEEP if selected_mode == "Deep Review" else MODEL_FAST
    st.markdown("")

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=ACCEPTED_FILE_TYPES,
        help=f"PDF only · Max {MAX_UPLOAD_MB} MB · No files are stored permanently.",
        label_visibility="collapsed",
    )

    if uploaded_file is not None:
        file_mb = uploaded_file.size / (1024 * 1024)
        if file_mb > MAX_UPLOAD_MB:
            st.error(f"File is {file_mb:.1f} MB. Maximum allowed size is {MAX_UPLOAD_MB} MB.")
            st.stop()

        st.caption(f"📄 {uploaded_file.name}  ·  {file_mb:.2f} MB")
        st.markdown("")

        if st.button("Analyze Document", type="primary"):
            pdf_bytes = uploaded_file.read()

            status = st.empty()

            try:
                status.info("Extracting document text…")
                extraction = extract_from_bytes(pdf_bytes)
                st.session_state["extraction"] = extraction

                if extraction.total_chars == 0:
                    st.error(
                        "No text could be extracted from this PDF. "
                        "If it is a scanned document, install Tesseract OCR and restart."
                    )
                    st.stop()

                if not extraction.ocr_available and extraction.quality in ("Degraded", "OCR"):
                    st.warning(
                        "This document appears to be a scanned PDF and Tesseract OCR is not installed. "
                        "Text quality may be limited. Install Tesseract for better results."
                    )

                status.info("Analyzing bid requirements…")

                progress_msgs: list[str] = []

                def _progress(msg: str, _pct: float) -> None:
                    progress_msgs.append(msg)
                    if msg not in ("Extracting document text...", "Done."):
                        status.info(msg)

                analysis = analyze_from_extraction(extraction, progress_callback=_progress, model=selected_model)

                status.info("Generating report…")
                st.session_state["analysis"] = analysis
                st.session_state["uploaded_name"] = uploaded_file.name
                status.empty()
                st.rerun()

            except Exception as exc:
                status.empty()
                st.error(f"Analysis failed: {exc}")

    st.markdown("")
    render_disclaimer(DISCLAIMER)

# ── Result screen ──────────────────────────────────────────────────────────────
else:
    analysis = st.session_state.analysis
    extraction = st.session_state.get("extraction")
    doc_name = st.session_state.get("uploaded_name", "Document")

    st.markdown("#### Analysis Complete")
    st.caption(doc_name)
    st.markdown("")

    render_result_card(analysis)
    st.markdown("")
    render_key_findings(analysis)
    st.markdown("")
    st.markdown("---")

    # ── Download buttons ───────────────────────────────────────────────────────
    st.markdown("**Download Report**")
    md_report = generate_markdown(analysis)
    html_report = generate_html(analysis)
    json_report = analysis.model_dump_json(indent=2)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.download_button(
            label="Markdown",
            data=md_report.encode("utf-8"),
            file_name="bidscope_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with col2:
        st.download_button(
            label="HTML Report",
            data=html_report.encode("utf-8"),
            file_name="bidscope_report.html",
            mime="text/html",
            use_container_width=True,
        )
    with col3:
        st.download_button(
            label="JSON",
            data=json_report.encode("utf-8"),
            file_name="bidscope_data.json",
            mime="application/json",
            use_container_width=True,
        )

    st.caption("The HTML report is print-ready. Open it in your browser and use Print → Save as PDF.")

    # ── Report preview ─────────────────────────────────────────────────────────
    with st.expander("Preview Report"):
        components.html(html_report, height=900, scrolling=True)

    st.markdown("")

    if st.button("Analyze Another Document"):
        for key in ("analysis", "extraction", "uploaded_name"):
            st.session_state.pop(key, None)
        st.rerun()

    render_disclaimer(DISCLAIMER)
