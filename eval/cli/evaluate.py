"""CLI: score normalized (or raw) extractions against ground truth."""

import argparse
import json
from pathlib import Path

from eval.config.eval_config import (
    DEFAULT_GAP_ANALYSIS_PATH,
    DEFAULT_GROUND_TRUTH_PATH,
    DEFAULT_LLM_INPUT_PATH,
)
from eval.evaluation.eval_reporter import EvaluationReporter
from eval.evaluation.ground_truth_evaluator import GroundTruthEvaluator
from eval.normalization import normalize_llm_extractions


def main() -> None:
    ap = argparse.ArgumentParser(description="Evaluate normalized extractions vs ground truth.")
    ap.add_argument("--gt", default=DEFAULT_GROUND_TRUTH_PATH, help="Ground truth JSON")
    ap.add_argument("--pred", default=None, help="Normalized predictions (if omitted, run normalizer on --llm)")
    ap.add_argument("--llm", default=DEFAULT_LLM_INPUT_PATH, help="Raw LLM JSON when --pred omitted")
    ap.add_argument("--report-file", default=DEFAULT_GAP_ANALYSIS_PATH, help="Write gap analysis markdown")
    args = ap.parse_args()
    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    if args.pred:
        pred = json.loads(Path(args.pred).read_text(encoding="utf-8"))
    else:
        llm = json.loads(Path(args.llm).read_text(encoding="utf-8"))
        pred = normalize_llm_extractions(llm)

    evaluator = GroundTruthEvaluator()
    agg = evaluator.evaluate(gt, pred)

    reporter = EvaluationReporter()
    reporter.print_report(agg)
    print()
    print(reporter.gap_analysis_markdown(agg))
    reporter.write_gap_analysis(args.report_file, agg)
    print(f"\nWrote {args.report_file}")


if __name__ == "__main__":
    main()
