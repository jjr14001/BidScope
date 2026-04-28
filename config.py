import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "BidScope AI"
APP_TAGLINE = "Turn bid solicitation PDFs into structured review reports."
APP_VERSION = "1.1.0"

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Fast mode (default): Haiku — cheaper, faster, good for first-pass review
# Deep mode: Sonnet — slower, more thorough, better for complex legal review
# Override with BIDSCOPE_MODEL env var, or set BIDSCOPE_MODE=deep to use Sonnet automatically
ANALYSIS_MODE = os.getenv("BIDSCOPE_MODE", "fast").lower()
MODEL_FAST = "claude-haiku-4-5-20251001"
MODEL_DEEP = os.getenv("BIDSCOPE_MODEL_DEEP", "claude-sonnet-4-6")
MODEL = os.getenv("BIDSCOPE_MODEL", MODEL_DEEP if ANALYSIS_MODE == "deep" else MODEL_FAST)

MAX_TOKENS_OUTPUT = 8192
CHUNK_TOKEN_THRESHOLD = int(os.getenv("BIDSCOPE_MAX_TOKENS", "150000"))

MAX_UPLOAD_MB = 50
ACCEPTED_FILE_TYPES = ["pdf"]

# Characters per page below which we suspect a scanned/image PDF
OCR_TRIGGER_CHARS_PER_PAGE = 100

DISCLAIMER = (
    "BidScope AI is a human-in-the-loop first-pass review tool. "
    "It does not provide legal advice and does not make bid or no-bid decisions. "
    "All findings require review by qualified legal, estimating, and operations professionals."
)

# Scoring weights — completeness ~70, risk/ambiguity ~30
SCORE_WEIGHTS = {
    # Extraction completeness
    "summary": 8,
    "project_identification": 8,
    "scope": 8,
    "key_dates": 10,
    "submission_requirements": 10,
    "legal_compliance": 7,
    "insurance_requirements": 5,
    "contact_present": 4,
    "action_items": 5,
    # Risk / ambiguity (graduated)
    "no_high_risks": 12,
    "few_medium_risks": 8,
    "critical_checklist": 10,
}

# Only these checklist items trigger the critical_checklist score penalty when Missing
CRITICAL_CHECKLIST_ITEMS = {"Scope of work defined", "Submission deadline stated"}
