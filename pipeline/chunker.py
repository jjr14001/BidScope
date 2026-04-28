"""Token-aware chunking for documents that exceed the LLM context threshold."""
from __future__ import annotations

import tiktoken

from config import CHUNK_TOKEN_THRESHOLD
from pipeline.extractor import ExtractionResult, PageText

_ENCODING = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    return len(_ENCODING.encode(text))


def needs_chunking(extraction: ExtractionResult) -> bool:
    return count_tokens(extraction.full_markdown) >= CHUNK_TOKEN_THRESHOLD


def build_chunks(extraction: ExtractionResult, overlap_pages: int = 2) -> list[str]:
    """Split pages into chunks that each fit within the threshold.

    Each chunk is a self-contained markdown string with page markers.
    Adjacent chunks share `overlap_pages` pages to avoid context gaps at boundaries.
    """
    budget = int(CHUNK_TOKEN_THRESHOLD * 0.85)
    chunks: list[str] = []
    current_pages: list[PageText] = []
    current_tokens = 0

    pages = [p for p in extraction.pages if p.text.strip()]

    for page in pages:
        page_md = f"## Page {page.page_number}\n\n{page.text}"
        page_tokens = count_tokens(page_md)

        if current_tokens + page_tokens > budget and current_pages:
            chunk_text = "\n\n".join(
                f"## Page {p.page_number}\n\n{p.text}" for p in current_pages
            )
            chunks.append(chunk_text)
            # keep overlap
            current_pages = current_pages[-overlap_pages:]
            current_tokens = count_tokens(
                "\n\n".join(f"## Page {p.page_number}\n\n{p.text}" for p in current_pages)
            )

        current_pages.append(page)
        current_tokens += page_tokens

    if current_pages:
        chunk_text = "\n\n".join(
            f"## Page {p.page_number}\n\n{p.text}" for p in current_pages
        )
        chunks.append(chunk_text)

    return chunks if chunks else [extraction.full_markdown]
