"""Walk ground-truth trees and aggregate per-field comparison outcomes."""

from typing import Any

from eval.evaluation.field_comparator import FieldComparator
from eval.evaluation.field_kinds import FieldKindResolver
from eval.models.aggregates import EvaluationAggregates, FieldResult


class GroundTruthEvaluator:
    """Compares predictions to ground truth using a FieldComparator."""

    def __init__(
        self,
        comparator: FieldComparator | None = None,
        kind_resolver: FieldKindResolver | None = None,
    ) -> None:
        self._kinds = kind_resolver or FieldKindResolver()
        self._cmp = comparator or FieldComparator(kind_resolver=self._kinds)

    def evaluate(
        self,
        ground_truth: list[dict[str, Any]],
        predictions: list[dict[str, Any]],
    ) -> EvaluationAggregates:
        pred_by_id = {p["doc_id"]: p for p in predictions}
        agg = EvaluationAggregates()
        for doc in ground_truth:
            doc_id = doc["doc_id"]
            doc_type = doc["doc_type"]
            if doc_id not in pred_by_id:
                agg.failures.append(
                    FieldResult(
                        "",
                        doc_id,
                        doc_type,
                        "document",
                        False,
                        doc,
                        None,
                        "missing_document",
                    )
                )
                continue
            self._walk(
                "fields",
                doc_id,
                doc_type,
                doc["fields"],
                pred_by_id[doc_id]["fields"],
                agg,
            )
        return agg

    def _record(self, agg: EvaluationAggregates, path: str, doc_type: str, kind: str, ok: bool) -> None:
        agg.by_kind[kind].append(ok)
        agg.by_path[path].append(ok)
        agg.by_doc_type[doc_type].append(ok)

    def _walk(
        self,
        path: str,
        doc_id: str,
        doc_type: str,
        expected: Any,
        actual: Any,
        agg: EvaluationAggregates,
    ) -> None:
        if isinstance(expected, dict):
            if not isinstance(actual, dict):
                agg.failures.append(
                    FieldResult(path, doc_id, doc_type, "structure", False, expected, actual, "expected_dict")
                )
                return
            for k, v in expected.items():
                child = f"{path}.{k}" if path else k
                if k not in actual:
                    agg.failures.append(
                        FieldResult(child, doc_id, doc_type, "missing", False, v, None, "missing_in_pred")
                    )
                    self._record(agg, child, doc_type, "missing", False)
                else:
                    self._walk(child, doc_id, doc_type, v, actual[k], agg)
            return

        if isinstance(expected, list):
            if not isinstance(actual, list):
                agg.failures.append(
                    FieldResult(path, doc_id, doc_type, "structure", False, expected, actual, "expected_list")
                )
                return
            if len(expected) != len(actual):
                agg.failures.append(
                    FieldResult(path, doc_id, doc_type, "structure", False, len(expected), len(actual), "list_len")
                )
                self._record(agg, path, doc_type, "list", False)
                return
            for i, (e_item, a_item) in enumerate(zip(expected, actual)):
                self._walk(f"{path}[{i}]", doc_id, doc_type, e_item, a_item, agg)
            return

        kind = self._kinds.resolve(path, doc_type)
        ok, detail = self._cmp.compare_leaf(path, doc_type, expected, actual)
        self._record(agg, path, doc_type, kind, ok)
        if not ok:
            agg.failures.append(FieldResult(path, doc_id, doc_type, kind, ok, expected, actual, detail))
