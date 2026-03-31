"""Typed leaf-level comparison (numeric, date, string, categorical)."""

import math
from datetime import date, datetime
from typing import Any

from rapidfuzz import fuzz

from eval.config.eval_config import (
    FUZZY_STRING_THRESHOLD,
    ISO_DATE_RE,
    NUMERIC_ATOL,
    NUMERIC_RTOL,
)
from eval.evaluation.field_kinds import FieldKindResolver


class FieldComparator:
    def __init__(
        self,
        *,
        numeric_atol: float = NUMERIC_ATOL,
        numeric_rtol: float = NUMERIC_RTOL,
        fuzzy_threshold: int = FUZZY_STRING_THRESHOLD,
        iso_date_re: Any = ISO_DATE_RE,
        kind_resolver: FieldKindResolver | None = None,
    ) -> None:
        self._numeric_atol = numeric_atol
        self._numeric_rtol = numeric_rtol
        self._fuzzy_threshold = fuzzy_threshold
        self._iso_date_re = iso_date_re
        self._kinds = kind_resolver or FieldKindResolver()

    @staticmethod
    def _is_null(x: Any) -> bool:
        return x is None

    def compare_numeric(self, expected: Any, actual: Any) -> tuple[bool, str]:
        if self._is_null(expected) and self._is_null(actual):
            return True, "both_null"
        if self._is_null(expected) != self._is_null(actual):
            return False, "null_mismatch"
        try:
            e, a = float(expected), float(actual)
        except (TypeError, ValueError):
            return False, "non_numeric"
        if math.isnan(e) or math.isnan(a):
            return False, "nan"
        if math.isclose(e, a, rel_tol=self._numeric_rtol, abs_tol=self._numeric_atol):
            return True, "within_tol"
        return False, f"delta={a - e}"

    def compare_string(self, expected: Any, actual: Any, *, fuzzy: bool = False) -> tuple[bool, str]:
        if self._is_null(expected) and self._is_null(actual):
            return True, "both_null"
        if self._is_null(expected) or self._is_null(actual):
            return False, "null_mismatch"
        se, sa = str(expected).strip(), str(actual).strip()
        if se == sa:
            return True, "exact"
        if fuzzy:
            r = fuzz.ratio(se.lower(), sa.lower())
            if r >= self._fuzzy_threshold:
                return True, f"fuzzy_ok({r})"
            return False, f"fuzzy={r}"
        return False, "diff"

    def compare_date(self, expected: Any, actual: Any) -> tuple[bool, str]:
        if self._is_null(expected) and self._is_null(actual):
            return True, "both_null"
        if self._is_null(expected) or self._is_null(actual):
            return False, "null_mismatch"

        def to_iso(x: Any) -> str | None:
            if isinstance(x, str) and self._iso_date_re.match(x):
                return x
            if isinstance(x, (datetime, date)):
                return x.isoformat() if hasattr(x, "isoformat") else str(x)
            try:
                return datetime.fromisoformat(str(x)[:10]).date().isoformat()
            except Exception:
                return None

        e_iso = to_iso(expected)
        a_iso = to_iso(actual)
        if e_iso and a_iso and e_iso == a_iso:
            return True, "iso_match"
        return False, f"{actual!r} vs {expected!r}"

    def compare_categorical(self, expected: Any, actual: Any) -> tuple[bool, str]:
        if self._is_null(expected) and self._is_null(actual):
            return True, "both_null"
        if self._is_null(expected) or self._is_null(actual):
            return False, "null_mismatch"
        ne = str(expected).strip().lower().replace(" ", "_")
        na = str(actual).strip().lower().replace(" ", "_")
        if ne == na:
            return True, "norm_match"
        return False, "diff"

    def compare_leaf(self, path: str, doc_type: str, expected: Any, actual: Any) -> tuple[bool, str]:
        kind = self._kinds.resolve(path, doc_type)
        if kind == "date":
            return self.compare_date(expected, actual)
        if kind.startswith("numeric"):
            return self.compare_numeric(expected, actual)
        if kind == "categorical":
            return self.compare_categorical(expected, actual)
        if kind == "string_name":
            ok, d = self.compare_string(expected, actual, fuzzy=True)
            if ok:
                return ok, d
            return self.compare_string(expected, actual, fuzzy=False)
        return self.compare_string(expected, actual, fuzzy=False)
