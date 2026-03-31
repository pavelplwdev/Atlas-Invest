"""CLI: print documents whose raw `extracted` contains unknown keys."""

import json
import sys
from pathlib import Path

from eval.config.eval_config import DEFAULT_LLM_INPUT_PATH
from eval.validation import UnknownExtractedKeyScanner


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_LLM_INPUT_PATH)
    data = json.loads(path.read_text(encoding="utf-8"))
    scanner = UnknownExtractedKeyScanner()
    for doc_id, keys in scanner.iter_issues(data):
        print(f"{doc_id}: unknown keys -> {keys}")


if __name__ == "__main__":
    main()
