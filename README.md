# LLM extraction evaluation (Atlas Invest take-home)

This repo implements **Phase 1** (schema normalization) and **Phase 2** (typed evaluation + gap analysis) for the provided 12-document fixture set.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Run all commands from the repository root (`Atlas-Invest_home_assignment`).

## Run

```bash
# Canonical JSON (writes out/normalized.json)
python eval/normalize.py --in data/llm_extractions.json --out out/normalized.json

# Same via module (from repo root)
python -m eval.cli.normalize --in data/llm_extractions.json --out out/normalized.json

# Metrics + stdout report; writes out/gap_analysis.md
python eval/evaluate.py --gt data/ground_truth.json --pred out/normalized.json

# Or evaluate without writing normalized file first (normalizes in memory)
python eval/evaluate.py --gt data/ground_truth.json --llm data/llm_extractions.json
```

**Stretch (optional):** list keys in raw LLM output that the canonical schema does not define:

```bash
python eval/stretch_validation.py data/llm_extractions.json
```

## Normalization decisions

Authoritative overview: `eval/normalization/__init__.py`. Summary:

| LLM | Canonical |
|-----|-----------|
| `document_id` | `doc_id` |
| `RENT_ROLL` / `T12` / `APPRAISAL` | `rent_roll` / `t12_financial` / `appraisal` |
| `asset_name` | `fields.property_name` |
| `vacancy_pct` | `vacancy_rate`: if value `> 1`, treat as percent and divide by 100 |
| `tenant_N_rent_cents` | `monthly_rent` = cents / 100 |
| `tenant_N_lease_from/to` | `lease_start` / `lease_end` as ISO from `MM/DD/YYYY` |
| `period` (e.g. `Jan 2023 – Dec 2023`) | `reporting_period_start` / `end` (first/last day of months) |
| `noi`, `gross_revenue`, `opex`, `opex_ratio` | `net_operating_income`, `total_revenue`, `operating_expenses`, `expense_ratio` |
| `expense_*` | `line_items` with keys matching ground truth |
| Non-mapped `expense_*` (e.g. landscaping) | **Dropped** (not in canonical schema) |
| `valuation_usd`, `valuation_date` | `appraised_value`, `appraisal_date` (ISO; long dates via `dateutil`) |
| `valuation_method` | `approach`: `income` / `sales_comparison` |
| `cap_rate_pct` | `cap_rate_applied`: if `> 1`, divide by 100; `"N/A"` → `null` |
| `stabilized_noi` `"N/A"` | `null` |
| `comp_N_*` | `comparable_sales[]` |

## Scoring approach

`GroundTruthEvaluator` walks the **ground-truth** tree and compares leaves to the normalized prediction:

- **Numeric (money):** `math.isclose` with `rel_tol=1e-4`, `abs_tol=0.5`
- **Numeric (rates):** same helper (vacancy, expense ratio, cap rates)
- **Dates:** ISO equality after normalization
- **Categories:** case-insensitive, spaces -> underscores
- **Names / addresses:** RapidFuzz ratio ≥ 88 counts as match, else exact match required
- **Nulls:** both null = match; null vs value = mismatch

## Findings (current fixture)

After normalization, **191 / 192** leaf comparisons match. The only residual error is **value-level**: `doc_011` third tenant monthly rent (2150 vs 1900 in ground truth)—normalization is correct; the model misread cents.

Systematic **schema-level** issues in raw LLM output (handled by the normalizer) include: percent vs fraction for vacancy and cap rate, US vs ISO dates, flat tenant/comp keys vs arrays, `N/A` strings vs JSON null, and extra expense fields not in the schema.

## Code layout (`eval/` package)

| Path | Role |
|------|------|
| `config/` | `eval_config.py` (paths, thresholds, gap bullets), `schema_maps.py` (LLM→canonical tables, known keys) |
| `models/` | `aggregates.py` — `FieldResult`, `EvaluationAggregates`, `accuracy_ratio` |
| `normalization/` | `LlmToCanonicalNormalizer`, `normalize_llm_extractions()` |
| `evaluation/` | `FieldKindResolver`, `FieldComparator`, `GroundTruthEvaluator`, `EvaluationReporter` |
| `validation/` | `UnknownExtractedKeyScanner` (stretch) |
| `cli/` | `normalize`, `evaluate`, `stretch_validation` argparse entry points |
| `normalize.py`, `evaluate.py`, `stretch_validation.py` (top level) | Thin shims: prepend repo root to `sys.path`, then run `eval.cli.*` |

Import API: `from eval.normalization import normalize_llm_extractions`, `from eval.evaluation import GroundTruthEvaluator`, etc.

## Data layout

- `data/ground_truth.json`, `data/llm_extractions.json` - working copies of the assignment fixtures
- `Atlas-Invest home assignment/` - original brief + files (unchanged)
