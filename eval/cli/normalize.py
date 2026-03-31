"""CLI: write canonical JSON from raw LLM extractions."""

import argparse
import json
from pathlib import Path

from eval.config.eval_config import DEFAULT_LLM_INPUT_PATH, DEFAULT_NORMALIZED_OUTPUT_PATH
from eval.normalization import LlmToCanonicalNormalizer


def main() -> None:
    ap = argparse.ArgumentParser(description="Normalize LLM extractions to canonical schema.")
    ap.add_argument(
        "--in",
        dest="in_path",
        default=DEFAULT_LLM_INPUT_PATH,
        help="Input LLM JSON path",
    )
    ap.add_argument(
        "--out",
        dest="out_path",
        default=DEFAULT_NORMALIZED_OUTPUT_PATH,
        help="Output canonical JSON path",
    )
    args = ap.parse_args()
    in_path = Path(args.in_path)
    out_path = Path(args.out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.loads(in_path.read_text(encoding="utf-8"))
    out = LlmToCanonicalNormalizer().normalize_all(raw)
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(out)} documents to {out_path}")


if __name__ == "__main__":
    main()
