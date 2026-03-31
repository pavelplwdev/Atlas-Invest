"""
CLI defaults and evaluation thresholds / report snippets.
"""

import re

# normalize CLI
DEFAULT_LLM_INPUT_PATH: str = "data/llm_extractions.json"
DEFAULT_NORMALIZED_OUTPUT_PATH: str = "out/normalized.json"

# evaluate CLI
DEFAULT_GROUND_TRUTH_PATH: str = "data/ground_truth.json"
DEFAULT_GAP_ANALYSIS_PATH: str = "out/gap_analysis.md"

# numeric comparison
NUMERIC_ATOL: float = 0.5
NUMERIC_RTOL: float = 1e-4

# fuzzy string (names / addresses)
FUZZY_STRING_THRESHOLD: int = 88

ISO_DATE_RE: re.Pattern[str] = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Markdown gap-analysis bullets (keep in one place)
GAP_ANALYSIS_FIX_BULLETS: tuple[str, ...] = (
    "1. **Prompt / schema:** Ask the model for ISO dates, decimal rates (0-1), and canonical enums; forbid literal 'N/A' for missing numerics.",
    "2. **Post-process:** Map 'N/A' to null; normalize cap rate whether given as 6.25 or 0.0625; tenant rent cents -> dollars.",
    "3. **Validation:** Reject extra expense lines not in schema or flag for human review (e.g. landscaping split from R&M).",
)
