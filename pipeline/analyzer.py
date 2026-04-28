"""Main orchestrator: PDF → ExtractionResult → BidAnalysis → scored BidAnalysis."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from config import MODEL
from models.bid_analysis import BidAnalysis
from pipeline.chunker import build_chunks, needs_chunking
from pipeline.extractor import ExtractionResult, extract, extract_from_bytes
from pipeline.llm_client import extract_analysis, merge_chunk_analyses
from scoring.scorer import apply_score


def analyze_pdf(
    pdf_path: str | Path,
    progress_callback: Callable[[str, float], None] | None = None,
    model: str = MODEL,
) -> BidAnalysis:
    """Analyze a PDF file at the given path."""

    def _progress(msg: str, pct: float) -> None:
        if progress_callback:
            progress_callback(msg, pct)

    _progress("Extracting document text...", 0.05)
    extraction = extract(pdf_path)
    return _run_analysis(extraction, _progress, model)


def analyze_pdf_bytes(
    pdf_bytes: bytes,
    progress_callback: Callable[[str, float], None] | None = None,
    model: str = MODEL,
) -> BidAnalysis:
    """Analyze a PDF supplied as raw bytes."""

    def _progress(msg: str, pct: float) -> None:
        if progress_callback:
            progress_callback(msg, pct)

    _progress("Extracting document text...", 0.05)
    extraction = extract_from_bytes(pdf_bytes)
    return _run_analysis(extraction, _progress, model)


def analyze_from_extraction(
    extraction: ExtractionResult,
    progress_callback: Callable[[str, float], None] | None = None,
    model: str = MODEL,
) -> BidAnalysis:
    """Analyze from an already-extracted result.

    Use this from app.py to avoid running PDF extraction twice.
    """
    def _progress(msg: str, pct: float) -> None:
        if progress_callback:
            progress_callback(msg, pct)

    return _run_analysis(extraction, _progress, model)


def _run_analysis(
    extraction: ExtractionResult,
    _progress: Callable[[str, float], None],
    model: str = MODEL,
) -> BidAnalysis:
    if extraction.total_chars == 0:
        raise ValueError(
            "No text could be extracted from this PDF. "
            "If it is a scanned document, please ensure Tesseract OCR is installed."
        )

    if needs_chunking(extraction):
        _progress("Document is large — splitting into sections...", 0.20)
        chunks = build_chunks(extraction)
        analyses: list[BidAnalysis] = []
        n = len(chunks)
        for i, chunk in enumerate(chunks):
            _progress(f"Analyzing bid requirements (section {i + 1} of {n})...", 0.25 + (0.50 * i / n))
            result = extract_analysis(chunk, model)
            result.raw_text_quality = extraction.quality
            analyses.append(result)

        _progress("Merging section results...", 0.80)
        analysis = merge_chunk_analyses(analyses, extraction.full_markdown, model)
    else:
        _progress("Analyzing bid requirements...", 0.30)
        analysis = extract_analysis(extraction.full_markdown, model)
        analysis.raw_text_quality = extraction.quality

    _progress("Generating report...", 0.90)
    analysis = apply_score(analysis)

    _progress("Done.", 1.0)
    return analysis
