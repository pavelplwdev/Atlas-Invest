"""
Shim: run from repo root as ``python eval/evaluate.py``.

Equivalent: ``python -m eval.cli.evaluate``.
"""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from eval.cli.evaluate import main

if __name__ == "__main__":
    main()
