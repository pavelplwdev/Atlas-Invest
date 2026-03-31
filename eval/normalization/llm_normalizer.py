"""Transform raw LLM extraction records into the canonical ground-truth document shape."""

import calendar
import re
from datetime import datetime
from typing import Any

from dateutil import parser as date_parser

from eval.config.schema_maps import (
    APPROACH_ALIASES,
    DOC_TYPE_MAP,
    EXPENSE_TO_LINE_ITEM,
    MONTH_ABBREV_TO_NUM,
    NA_STRINGS,
    PERCENT_SCALE_THRESHOLD,
    US_DATE_FORMAT,
)


class LlmToCanonicalNormalizer:
    """Single responsibility: LLM `extracted` blobs -> `fields` matching ground truth."""

    @staticmethod
    def _is_na(val: Any) -> bool:
        if val is None:
            return True
        if isinstance(val, str):
            return val.strip().upper() in {s.upper() for s in NA_STRINGS}
        return False

    def normalize_all(self, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [self.normalize_record(r) for r in records]

    def normalize_record(self, rec: dict[str, Any]) -> dict[str, Any]:
        cat = rec["document_category"]
        doc_type = DOC_TYPE_MAP[cat]
        ext = rec["extracted"]
        if doc_type == "rent_roll":
            fields = self._normalize_rent_roll(ext)
        elif doc_type == "t12_financial":
            fields = self._normalize_t12(ext)
        elif doc_type == "appraisal":
            fields = self._normalize_appraisal(ext)
        else:
            raise ValueError(f"Unknown doc_type {doc_type!r}")
        return {
            "doc_id": rec["document_id"],
            "doc_type": doc_type,
            "fields": fields,
        }

    def _normalize_vacancy_rate(self, raw: Any) -> float:
        v = float(raw)
        if v > PERCENT_SCALE_THRESHOLD:
            return v / 100.0
        return v

    def _parse_us_date(self, s: str | None) -> str | None:
        if not s or not isinstance(s, str):
            return None
        dt = datetime.strptime(s.strip(), US_DATE_FORMAT)
        return dt.date().isoformat()

    def _parse_period_range(self, period: str) -> tuple[str, str]:
        normalized = period.strip().replace("\u2013", "-").replace("–", "-")
        parts = re.split(r"\s*-\s*", normalized, maxsplit=1)
        if len(parts) != 2:
            raise ValueError(f"Unparseable period: {period!r}")

        def month_year_to_start(y: int, m: int) -> str:
            return f"{y:04d}-{m:02d}-01"

        def month_year_to_end(y: int, m: int) -> str:
            last = calendar.monthrange(y, m)[1]
            return f"{y:04d}-{m:02d}-{last:02d}"

        def parse_month_year_token(token: str) -> tuple[int, int]:
            token = token.strip()
            m = re.match(r"^([A-Za-z]+)\s+(\d{4})$", token)
            if not m:
                raise ValueError(f"Unparseable month-year: {token!r}")
            mon_s, y_s = m.group(1), m.group(2)
            y = int(y_s)
            key = mon_s[:3].lower()
            if key not in MONTH_ABBREV_TO_NUM:
                if mon_s.lower().startswith("sept"):
                    mo = 9
                else:
                    raise ValueError(f"Unknown month: {mon_s!r}")
            else:
                mo = MONTH_ABBREV_TO_NUM[key]
            return y, mo

        y1, m1 = parse_month_year_token(parts[0])
        y2, m2 = parse_month_year_token(parts[1])
        return month_year_to_start(y1, m1), month_year_to_end(y2, m2)

    def _parse_appraisal_date(self, raw: str | None) -> str | None:
        if not raw or not isinstance(raw, str):
            return None
        s = raw.strip()
        if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
            return s
        dt = date_parser.parse(s, fuzzy=False)
        return dt.date().isoformat()

    def _normalize_cap_rate_applied(self, raw: Any) -> float | None:
        if self._is_na(raw):
            return None
        v = float(raw)
        if v > PERCENT_SCALE_THRESHOLD:
            return v / 100.0
        return v

    def _normalize_stabilized_noi(self, raw: Any) -> float | None:
        if self._is_na(raw):
            return None
        return float(raw)

    def _normalize_approach(self, raw: str | None) -> str | None:
        if not raw:
            return None
        key = raw.strip().lower()
        return APPROACH_ALIASES.get(key, key.replace(" ", "_"))

    def _collect_tenants(self, ext: dict[str, Any]) -> list[dict[str, Any]]:
        tenants: list[dict[str, Any]] = []
        i = 1
        while True:
            name_key = f"tenant_{i}_full_name"
            if name_key not in ext:
                break
            cents = ext.get(f"tenant_{i}_rent_cents")
            monthly = float(cents) / 100.0 if cents is not None else None
            tenants.append(
                {
                    "name": ext[name_key],
                    "unit": ext.get(f"tenant_{i}_unit_id"),
                    "monthly_rent": monthly,
                    "lease_start": self._parse_us_date(ext.get(f"tenant_{i}_lease_from")),
                    "lease_end": self._parse_us_date(ext.get(f"tenant_{i}_lease_to")),
                }
            )
            i += 1
        return tenants

    def _collect_comps(self, ext: dict[str, Any]) -> list[dict[str, Any]]:
        comps: list[dict[str, Any]] = []
        i = 1
        while True:
            addr = ext.get(f"comp_{i}_address")
            if addr is None:
                break
            comps.append(
                {
                    "address": addr,
                    "sale_price": ext.get(f"comp_{i}_sale_price_usd"),
                    "sale_date": ext.get(f"comp_{i}_sale_date"),
                }
            )
            i += 1
        return comps

    def _normalize_rent_roll(self, ext: dict[str, Any]) -> dict[str, Any]:
        return {
            "property_name": ext["asset_name"],
            "total_units": ext["unit_count_total"],
            "occupied_units": ext["unit_count_occupied"],
            "vacancy_rate": self._normalize_vacancy_rate(ext["vacancy_pct"]),
            "gross_potential_rent": ext["gpr_annual"],
            "effective_gross_income": ext["egi_annual"],
            "tenants": self._collect_tenants(ext),
        }

    def _normalize_t12(self, ext: dict[str, Any]) -> dict[str, Any]:
        start, end = self._parse_period_range(ext["period"])
        line_items: dict[str, Any] = {}
        for src, dst in EXPENSE_TO_LINE_ITEM.items():
            if src in ext:
                line_items[dst] = ext[src]
        return {
            "property_name": ext["asset_name"],
            "reporting_period_start": start,
            "reporting_period_end": end,
            "net_operating_income": ext["noi"],
            "total_revenue": ext["gross_revenue"],
            "operating_expenses": ext["opex"],
            "expense_ratio": ext["opex_ratio"],
            "cap_rate": ext["cap_rate"],
            "line_items": line_items,
        }

    def _normalize_appraisal(self, ext: dict[str, Any]) -> dict[str, Any]:
        return {
            "property_name": ext["asset_name"],
            "appraised_value": ext["valuation_usd"],
            "appraisal_date": self._parse_appraisal_date(ext.get("valuation_date")),
            "approach": self._normalize_approach(ext.get("valuation_method")),
            "stabilized_noi": self._normalize_stabilized_noi(ext.get("stabilized_noi")),
            "cap_rate_applied": self._normalize_cap_rate_applied(ext.get("cap_rate_pct")),
            "comparable_sales": self._collect_comps(ext),
        }
