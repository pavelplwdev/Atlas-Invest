"""
Phase 1: map LLM extraction records to the canonical ground-truth schema.

Decisions (maintain when changing the pipeline):
- document_id -> doc_id; document_category -> doc_type (see eval.config.schema_maps.DOC_TYPE_MAP)
- asset_name -> fields.property_name
- Rent roll: unit counts, vacancy_pct -> vacancy_rate (percent if > 1), gpr/egi annual,
  tenant_N_* -> tenants[] with rent cents÷100, US lease dates -> ISO
- T12: human period string -> reporting_period_start/end; expense_* -> line_items; extras dropped
- Appraisal: valuation_* -> appraised_* / approach; N/A -> null; cap rate percent scale; comp_N_* -> array

Tables: eval.config.schema_maps; thresholds: eval.config.eval_config (paths only).
"""

from typing import Any

from eval.normalization.llm_normalizer import LlmToCanonicalNormalizer


def normalize_llm_extractions(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Stable entry point for callers (e.g. evaluation CLI)."""
    return LlmToCanonicalNormalizer().normalize_all(records)


__all__ = ["LlmToCanonicalNormalizer", "normalize_llm_extractions"]
