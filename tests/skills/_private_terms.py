"""Re-export of the private-terms scanner, which ships with /sole-dev-merge (adopt-local-skills M4).

The code lives in ``claude-code/skills/sole-dev-merge/scripts/private_terms.py`` so that
``sdm.sh ship`` can run it in any repo; this shim keeps the test imports and the ad hoc
command ``uv run python -I tests/skills/_private_terms.py [--nickname] PATH...`` working.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_PATH = (
    Path(__file__).resolve().parents[2]
    / "claude-code/skills/sole-dev-merge/scripts/private_terms.py"
)
_spec = importlib.util.spec_from_file_location("private_terms", _PATH)
assert _spec and _spec.loader, _PATH  # why: a missing scanner must fail loudly
_mod = importlib.util.module_from_spec(_spec)
sys.modules.setdefault(
    "private_terms", _mod
)  # why: dataclasses resolve the module by name
_spec.loader.exec_module(_mod)

DEFAULT_TERMS = _mod.DEFAULT_TERMS
Hit = _mod.Hit
TermsUnreadable = _mod.TermsUnreadable
GitFailed = _mod.GitFailed
scan = _mod.scan
scan_range = _mod.scan_range
main = _mod.main
_HOME_RE = _mod._HOME_RE
_SKIP_DIRS = _mod._SKIP_DIRS
_EMAIL_RE = _mod._EMAIL_RE

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
