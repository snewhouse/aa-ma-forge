"""The env-var-drift detection snippet does what EVD-01 says (ADR-0030, M3 review).

It runs the ```python block shipped in env-var-drift/SKILL.md against a scratch repo, so
the documented snippet is the tested one. It must find every read form, ignore writes,
scan every source directory (a package dir named `build` included), skip virtualenvs,
and never hang or crash on a FIFO, a symlink to a device, or a directory named `*.py`.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

from ._helpers import SKILLS_DIR

SKILL = SKILLS_DIR / "env-var-drift" / "SKILL.md"
BLOCK_RE = re.compile(r"```python\n(.*?)```", re.DOTALL)
SOURCE = """\
import os
from os import environ, getenv

a = os.getenv("A_GETENV")
b = getenv("B_FROM_IMPORT")
c = os.environ["C_SUBSCRIPT"]
d = environ.get("D_ENVIRON_GET")
e = os.environ.setdefault("E_SETDEFAULT", "x")
f = os.environ["F_COMPARED"] == "1"
os.environ["W_WRITE_ONLY"] = "1"
"""


def _run(repo: Path) -> list[str]:
    match = BLOCK_RE.search(SKILL.read_text(encoding="utf-8"))
    assert match, "env-var-drift: no fenced python block"
    out = subprocess.run(
        [sys.executable, "-I", "-c", match.group(1)],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=20,
        check=True,
    ).stdout
    return out.split()


def test_snippet_finds_every_read_and_no_write(tmp_path: Path) -> None:
    (tmp_path / "src/pkg/build").mkdir(parents=True)
    (tmp_path / "src/pkg/build/mod.py").write_text(SOURCE, encoding="utf-8")
    assert _run(tmp_path) == [
        "A_GETENV",
        "B_FROM_IMPORT",
        "C_SUBSCRIPT",
        "D_ENVIRON_GET",
        "E_SETDEFAULT",
        "F_COMPARED",
    ]


def test_snippet_skips_venvs_and_survives_hostile_files(tmp_path: Path) -> None:
    (tmp_path / ".venv/lib").mkdir(parents=True)
    (tmp_path / ".venv/lib/x.py").write_text('import os\nos.getenv("IN_VENV")\n')
    (tmp_path / "dir.py").mkdir()
    (tmp_path / "zero.py").symlink_to("/dev/zero")
    os.mkfifo(tmp_path / "pipe.py")
    (tmp_path / "ok.py").write_text('import os\nos.getenv("REAL")\n', encoding="utf-8")
    assert _run(tmp_path) == ["REAL"]
