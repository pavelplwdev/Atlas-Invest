"""
Map JSON field paths (during GT walk) to evaluation comparison kinds.
"""

from typing import ClassVar


class FieldKindResolver:
    """Derives comparison strategy from dotted path (e.g. fields.tenants[0].monthly_rent)."""

    DATE_PATH_CONTAINS: ClassVar[frozenset[str]] = frozenset({"lease_", "reporting_period"})
    DATE_PATH_ENDSWITH: ClassVar[frozenset[str]] = frozenset({"appraisal_date", "sale_date"})

    RATIO_PATH_ENDSWITH: ClassVar[frozenset[str]] = frozenset(
        {"vacancy_rate", "expense_ratio", "cap_rate", "cap_rate_applied"}
    )

    NUMERIC_MONEY_PATH_CONTAINS: ClassVar[frozenset[str]] = frozenset(
        {
            "monthly_rent",
            "gross_potential_rent",
            "effective_gross_income",
            "net_operating_income",
            "total_revenue",
            "operating_expenses",
            "appraised_value",
            "stabilized_noi",
            "sale_price",
            "total_units",
            "occupied_units",
        }
    )

    CATEGORICAL_PATH_ENDSWITH: ClassVar[frozenset[str]] = frozenset({"approach", "doc_type"})

    STRING_NAME_MARKERS: ClassVar[tuple[str, ...]] = (".name", "property_name", "address")

    def resolve(self, path: str, doc_type: str) -> str:
        del doc_type  # reserved for doc-type-specific rules later
        p = path.lower()
        if any(s in p for s in self.DATE_PATH_CONTAINS) or any(p.endswith(s) for s in self.DATE_PATH_ENDSWITH):
            return "date"
        if any(p.endswith(s) for s in self.RATIO_PATH_ENDSWITH):
            return "numeric_ratio"
        if any(m in p for m in self.NUMERIC_MONEY_PATH_CONTAINS) or "line_items." in p:
            return "numeric_money"
        if any(p.endswith(s) for s in self.CATEGORICAL_PATH_ENDSWITH):
            return "categorical"
        if any(m in p for m in self.STRING_NAME_MARKERS):
            return "string_name"
        return "string"


_DEFAULT_RESOLVER = FieldKindResolver()


def field_kind(path: str, doc_type: str) -> str:
    """Backward-compatible wrapper."""
    return _DEFAULT_RESOLVER.resolve(path, doc_type)
