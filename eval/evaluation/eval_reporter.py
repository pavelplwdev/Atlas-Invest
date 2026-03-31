"""Console and Markdown reporting for EvaluationAggregates."""

from pathlib import Path

from eval.config.eval_config import GAP_ANALYSIS_FIX_BULLETS
from eval.models.aggregates import EvaluationAggregates, accuracy_ratio


class EvaluationReporter:
    def print_report(self, agg: EvaluationAggregates) -> None:
        print("=== Per-field-type accuracy (leaf / scalar comparisons) ===")
        for kind in sorted(agg.by_kind.keys()):
            xs = agg.by_kind[kind]
            print(f"  {kind:20s}  n={len(xs):4d}  acc={accuracy_ratio(xs):.3f}")
        print()
        print("=== Per doc_type ===")
        for dt in sorted(agg.by_doc_type.keys()):
            xs = agg.by_doc_type[dt]
            print(f"  {dt:20s}  n={len(xs):4d}  acc={accuracy_ratio(xs):.3f}")
        print()
        worst_paths = sorted(agg.by_path.items(), key=lambda kv: (accuracy_ratio(kv[1]), -len(kv[1])))[:12]
        print("=== Lowest-accuracy paths (sample) ===")
        for path, xs in worst_paths:
            if len(xs) < 1:
                continue
            acc = accuracy_ratio(xs)
            if acc >= 1.0:
                continue
            print(f"  {acc:.2f}  ({sum(xs)}/{len(xs)})  {path}")
        print()
        print("=== Sample failures (up to 25) ===")
        for f in agg.failures[:25]:
            print(
                f"  [{f.doc_id}] {f.path}  ({f.kind})  "
                f"expected={f.expected!r}  got={f.actual!r}  {f.detail}"
            )

    def gap_analysis_markdown(self, agg: EvaluationAggregates) -> str:
        lines: list[str] = []
        lines.append("## Gap analysis (automated summary)\n")
        kinds_sorted = sorted(agg.by_kind.keys(), key=lambda k: accuracy_ratio(agg.by_kind[k]))
        below = [k for k in kinds_sorted if accuracy_ratio(agg.by_kind[k]) < 1.0]
        if below:
            lines.append(
                "**Weakest field kinds:** "
                + ", ".join(f"{k} ({accuracy_ratio(agg.by_kind[k]):.0%})" for k in below[:5])
            )
        else:
            lines.append("**Field kinds:** all categories at 100% on this run.")
        lines.append("")
        by_dt = {dt: accuracy_ratio(agg.by_doc_type[dt]) for dt in agg.by_doc_type}
        lines.append(
            "**Accuracy by document type:** "
            + ", ".join(f"{dt}: {by_dt[dt]:.0%}" for dt in sorted(by_dt))
        )
        lines.append("")
        name_fails = [f for f in agg.failures if "name" in f.path and f.kind == "string_name"]
        if name_fails:
            lines.append(
                f"**Name / fuzzy string issues:** {len(name_fails)} "
                "(nickname spelling, hyphens in surnames)."
            )
        null_fails = [f for f in agg.failures if "null" in f.detail]
        if null_fails:
            lines.append(
                f"**Null vs value mismatches:** {len(null_fails)} "
                "(e.g. N/A vs null, or missing cap rate)."
            )
        lines.append("")
        lines.append("**Suggested fixes (priority):**")
        lines.extend(GAP_ANALYSIS_FIX_BULLETS)
        return "\n".join(lines)

    def write_gap_analysis(self, path: Path | str, agg: EvaluationAggregates) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.gap_analysis_markdown(agg) + "\n", encoding="utf-8")
