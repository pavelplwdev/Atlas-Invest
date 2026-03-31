"""
LLM category -> canonical doc_type, expense renames, approach aliases, and known extracted keys.
"""

DOC_TYPE_MAP: dict[str, str] = {
    "RENT_ROLL": "rent_roll",
    "T12": "t12_financial",
    "APPRAISAL": "appraisal",
}

# LLM flat expense_* -> ground truth line_items keys
EXPENSE_TO_LINE_ITEM: dict[str, str] = {
    "expense_repairs": "repairs_and_maintenance",
    "expense_mgmt_fee": "property_management_fee",
    "expense_insurance": "insurance",
    "expense_taxes": "property_tax",
    "expense_utilities": "utilities",
}

APPROACH_ALIASES: dict[str, str] = {
    "income approach": "income",
    "income": "income",
    "sales comparison": "sales_comparison",
    "sales comparison approach": "sales_comparison",
    "sales_comparison": "sales_comparison",
}

# Strings treated as missing numeric / optional fields after extraction
NA_STRINGS: frozenset[str] = frozenset({"N/A", "NA", ""})

# T12 period line: "Jan 2023 - Dec 2023" token -> month number (first three letters of month word)
MONTH_ABBREV_TO_NUM: dict[str, int] = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

# Threshold: vacancy / cap_rate values strictly greater than this are treated as percents (÷ 100)
PERCENT_SCALE_THRESHOLD: float = 1.0

US_DATE_FORMAT: str = "%m/%d/%Y"

# Keys expected in `extracted` per document_category (stretch / validation)

RENT_ROLL_FIXED_KEYS: frozenset[str] = frozenset(
    {
        "asset_name",
        "unit_count_total",
        "unit_count_occupied",
        "vacancy_pct",
        "gpr_annual",
        "egi_annual",
    }
)

T12_FIXED_KEYS: frozenset[str] = frozenset(
    {
        "asset_name",
        "period",
        "noi",
        "gross_revenue",
        "opex",
        "opex_ratio",
        "cap_rate",
    }
) | frozenset(EXPENSE_TO_LINE_ITEM.keys())

TENANT_KEY_PREFIX: str = "tenant_"

DEFAULT_MAX_COMPS_FOR_KEYSET: int = 8


def appraisal_extracted_keyset(max_comps: int = DEFAULT_MAX_COMPS_FOR_KEYSET) -> frozenset[str]:
    keys: set[str] = {
        "asset_name",
        "valuation_usd",
        "valuation_date",
        "valuation_method",
        "stabilized_noi",
        "cap_rate_pct",
    }
    for i in range(1, max_comps + 1):
        keys.add(f"comp_{i}_address")
        keys.add(f"comp_{i}_sale_price_usd")
        keys.add(f"comp_{i}_sale_date")
    return frozenset(keys)


KNOWN_LLM_EXTRACTED_KEYS_BY_CATEGORY: dict[str, frozenset[str]] = {
    "RENT_ROLL": RENT_ROLL_FIXED_KEYS,
    "T12": T12_FIXED_KEYS,
    "APPRAISAL": appraisal_extracted_keyset(),
}
