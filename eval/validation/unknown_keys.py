"""Detect keys in raw LLM `extracted` that are not in the known whitelist."""

from typing import Any, Iterator

from eval.config.schema_maps import KNOWN_LLM_EXTRACTED_KEYS_BY_CATEGORY, TENANT_KEY_PREFIX


class UnknownExtractedKeyScanner:
    """Finds keys in `extracted` that are not in the known whitelist for that document_category."""

    def unknown_keys_for_record(self, rec: dict[str, Any]) -> list[str]:
        cat = rec["document_category"]
        ext = rec["extracted"]
        known = KNOWN_LLM_EXTRACTED_KEYS_BY_CATEGORY[cat]
        out: list[str] = []
        for k in ext:
            if cat == "RENT_ROLL" and k.startswith(TENANT_KEY_PREFIX):
                continue
            if k not in known:
                out.append(k)
        return out

    def iter_issues(self, records: list[dict[str, Any]]) -> Iterator[tuple[str, list[str]]]:
        for rec in records:
            unk = self.unknown_keys_for_record(rec)
            if unk:
                yield rec["document_id"], unk
