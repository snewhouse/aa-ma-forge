"""`codemem refresh-commits` on an unsafe repo: exit 2, one stderr line, nothing inserted (p1 M3.4).

The post-commit worker runs refresh-commits after every commit; on a repo whose own git config
names a command (M3.1 matrix) it must refuse before any git-history call, not mine it.
"""

from __future__ import annotations

import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from codemem.storage import apply_schema, connect, migrate


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "r"
    root.mkdir()
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.email", "t@codemem.local"],
        ["config", "user.name", "t"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    (root / "a.py").write_text("def a():\n    return 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(
        ["git", "-C", str(root), "-c", "commit.gpgsign=false", "commit", "-qm", "seed"],
        check=True,
    )
    return root


def _db(tmp_path: Path) -> Path:
    db_path = tmp_path / "cm" / "index.db"
    db_path.parent.mkdir()
    conn = connect(db_path)
    apply_schema(conn)
    migrate(conn)
    conn.close()
    return db_path


def _count(db_path: Path) -> int:
    with sqlite3.connect(db_path) as conn:
        return conn.execute("SELECT count(*) FROM commits").fetchone()[0]


def _refresh_commits(db_path: Path, root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-I",
            "-m",
            "codemem.cli",
            "--db",
            str(db_path),
            "refresh-commits",
            "--repo-root",
            str(root),
        ],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("key", ["filter.x.clean", "gpg.program", "diff.x.textconv"])
def test_an_unsafe_repo_exits_2_with_one_line_and_inserts_nothing(
    tmp_path: Path, key: str
) -> None:
    root, db_path = _repo(tmp_path), _db(tmp_path)
    subprocess.run(
        ["git", "-C", str(root), "config", key, "VALUE-NEVER-SHOWN"], check=True
    )
    before = _count(db_path)
    r = _refresh_commits(db_path, root)
    assert r.returncode == 2, r.stderr
    assert len(r.stderr.strip().splitlines()) == 1
    assert "unsafe_repo" in r.stderr and "VALUE-NEVER-SHOWN" not in r.stderr
    assert _count(db_path) == before


def test_an_overridden_key_repo_still_refreshes(tmp_path: Path) -> None:
    root, db_path = _repo(tmp_path), _db(tmp_path)
    subprocess.run(
        ["git", "-C", str(root), "config", "core.fsmonitor", "VALUE"], check=True
    )
    r = _refresh_commits(db_path, root)
    assert r.returncode == 0, r.stderr
    assert _count(db_path) >= 1
