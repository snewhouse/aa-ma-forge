"""Tests for codemem.indexer — Task 1.5 (file discovery + indexer driver)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from codemem.indexer import (
    BuildStats,
    build_index,
    discover_files,
)
from codemem.parser.ast_grep import resolve_ast_grep_bin
from codemem.storage import db


def _init_git_repo(root: Path) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(
        ["git", "-C", str(root), "config", "user.email", "test@codemem.local"],
        check=True,
    )
    subprocess.run(
        ["git", "-C", str(root), "config", "user.name", "Tester"], check=True
    )


def _git_add_commit(root: Path, msg: str = "add") -> None:
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(
        ["git", "-C", str(root), "commit", "-qm", msg, "--allow-empty"], check=True
    )


@pytest.fixture
def tiny_repo(tmp_path: Path) -> Path:
    """Git repo with a mix of tracked + ignored Python and TypeScript files."""
    _init_git_repo(tmp_path)
    (tmp_path / ".gitignore").write_text(".codemem/\n*.pyc\nignored_dir/\n")
    (tmp_path / "app.py").write_text(
        "def greet(name):\n"
        "    return f'hi {name}'\n"
        "\n"
        "def main():\n"
        "    return greet('world')\n"
    )
    (tmp_path / "lib.ts").write_text(
        "export function double(n: number): number {\n"
        "    return n * 2;\n"
        "}\n"
        "\n"
        "export class Counter {\n"
        "    inc() { return 1; }\n"
        "}\n"
    )
    (tmp_path / "README.md").write_text("# tiny\n")
    # Gitignored:
    (tmp_path / "ignored_dir").mkdir()
    (tmp_path / "ignored_dir" / "secret.py").write_text("def secret(): return 1\n")
    (tmp_path / "build.pyc").write_text("binary garbage")
    _git_add_commit(tmp_path)
    return tmp_path


# ---------------------------------------------------------------------
# discover_files
# ---------------------------------------------------------------------


class TestDiscoverFiles:
    def test_returns_tracked_indexable_files(self, tiny_repo):
        # discover_files returns only files with parseable extensions —
        # .py and ast-grep-supported langs. Markdown is tracked but not
        # indexable.
        files = discover_files(tiny_repo)
        names = sorted(f.name for f in files)
        assert "app.py" in names
        assert "lib.ts" in names
        assert "README.md" not in names

    def test_respects_gitignore(self, tiny_repo):
        files = discover_files(tiny_repo)
        paths = [f.as_posix() for f in files]
        assert not any("ignored_dir" in p for p in paths), paths
        assert not any(p.endswith(".pyc") for p in paths), paths

    def test_returns_absolute_paths(self, tiny_repo):
        files = discover_files(tiny_repo)
        assert all(f.is_absolute() for f in files), files

    def test_non_git_directory_falls_back_to_walk(self, tmp_path):
        # No git init. Should still discover files via walk.
        (tmp_path / "a.py").write_text("def x(): pass\n")
        (tmp_path / "b.ts").write_text("function y() {}\n")
        files = discover_files(tmp_path)
        names = {f.name for f in files}
        assert {"a.py", "b.ts"}.issubset(names)


# ---------------------------------------------------------------------
# build_index — end-to-end
# ---------------------------------------------------------------------


class TestBuildIndex:
    def test_stats_shape(self, tiny_repo, tmp_path):
        db_path = tmp_path / ".codemem" / "index.db"
        stats = build_index(tiny_repo, db_path, package=".")
        assert isinstance(stats, BuildStats)
        assert stats.files_indexed >= 2  # app.py + lib.ts at minimum

    def test_creates_db_at_current_schema_version(self, tiny_repo, tmp_path):
        # build_index must land the DB at CURRENT_SCHEMA_VERSION (not just v1)
        # so M3 tools (hot_spots, co_changes, owners, symbol_history, aa_ma_context)
        # can read their tables the moment a fresh DB is created — e.g. via
        # Task 3.5.3's ensure_built auto-build path on first MCP query.
        # Regression guard for L-253: apply_schema alone is NOT sufficient;
        # migrate() must run too. Both must be wired via db.ensure_schema().
        db_path = tmp_path / ".codemem" / "index.db"
        build_index(tiny_repo, db_path, package=".")
        assert db_path.exists()
        with db.connect(db_path, read_only=True) as conn:
            assert db.is_codemem_db(conn)
            assert (
                conn.execute("PRAGMA user_version").fetchone()[0]
                == db.CURRENT_SCHEMA_VERSION
            )
            tables = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            # M3 Task 3.8 v2 tables must be present after build_index
            assert {"commits", "commit_files", "ownership", "co_change_pairs"}.issubset(
                tables
            )

    def test_inserts_files_rows(self, tiny_repo, tmp_path):
        db_path = tmp_path / ".codemem" / "index.db"
        build_index(tiny_repo, db_path, package=".")
        with db.connect(db_path, read_only=True) as conn:
            langs = {row[0] for row in conn.execute("SELECT lang FROM files")}
            assert "python" in langs
            assert "typescript" in langs
            # Gitignored files absent
            paths = [row[0] for row in conn.execute("SELECT path FROM files")]
            assert not any("ignored_dir" in p for p in paths)

    def test_inserts_python_symbols(self, tiny_repo, tmp_path):
        db_path = tmp_path / ".codemem" / "index.db"
        build_index(tiny_repo, db_path, package=".")
        with db.connect(db_path, read_only=True) as conn:
            names = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM symbols WHERE kind IN ('function','method','class')"
                )
            }
            assert {"greet", "main"}.issubset(names)

    def test_inserts_typescript_symbols(self, tiny_repo, tmp_path):
        # skip if sg binary unavailable
        if resolve_ast_grep_bin() is None:
            pytest.skip("ast-grep not on PATH")
        db_path = tmp_path / ".codemem" / "index.db"
        build_index(tiny_repo, db_path, package=".")
        with db.connect(db_path, read_only=True) as conn:
            names = {row[0] for row in conn.execute("SELECT name FROM symbols")}
            assert {"double", "Counter", "inc"}.issubset(names)

    def test_parent_id_resolved_for_methods(self, tiny_repo, tmp_path):
        if resolve_ast_grep_bin() is None:
            pytest.skip("ast-grep not on PATH")
        db_path = tmp_path / ".codemem" / "index.db"
        build_index(tiny_repo, db_path, package=".")
        with db.connect(db_path, read_only=True) as conn:
            row = conn.execute(
                "SELECT s.parent_id, p.name "
                "FROM symbols s JOIN symbols p ON p.id = s.parent_id "
                "WHERE s.kind = 'method' AND s.name = 'inc'"
            ).fetchone()
            assert row is not None
            assert row[1] == "Counter"  # parent is the class

    def test_integrity_check_passes_after_build(self, tiny_repo, tmp_path):
        db_path = tmp_path / ".codemem" / "index.db"
        build_index(tiny_repo, db_path, package=".")
        with db.connect(db_path, read_only=True) as conn:
            result = conn.execute("PRAGMA integrity_check").fetchall()
            assert result == [("ok",)]

    def test_fk_check_passes(self, tiny_repo, tmp_path):
        # AC: "integrity check post-insert" — using foreign_key_check as
        # the more specific form for FK validation.
        db_path = tmp_path / ".codemem" / "index.db"
        build_index(tiny_repo, db_path, package=".")
        with db.connect(db_path, read_only=False) as conn:
            violations = conn.execute("PRAGMA foreign_key_check").fetchall()
            assert violations == [], violations

    def test_intra_file_edges_persisted(self, tiny_repo, tmp_path):
        db_path = tmp_path / ".codemem" / "index.db"
        build_index(tiny_repo, db_path, package=".")
        with db.connect(db_path, read_only=True) as conn:
            # main() calls greet() — should persist as a call edge
            rows = conn.execute(
                "SELECT src.name, dst.name "
                "FROM edges e "
                "JOIN symbols src ON src.id = e.src_symbol_id "
                "JOIN symbols dst ON dst.id = e.dst_symbol_id "
                "WHERE e.kind = 'call'"
            ).fetchall()
            assert ("main", "greet") in rows

    def test_idempotent_rebuild(self, tiny_repo, tmp_path):
        db_path = tmp_path / ".codemem" / "index.db"
        build_index(tiny_repo, db_path, package=".")
        with db.connect(db_path, read_only=True) as conn:
            before_files = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
            before_syms = conn.execute("SELECT COUNT(*) FROM symbols").fetchone()[0]

        build_index(tiny_repo, db_path, package=".")
        with db.connect(db_path, read_only=True) as conn:
            after_files = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
            after_syms = conn.execute("SELECT COUNT(*) FROM symbols").fetchone()[0]

        # Same content → same counts (idempotent — no duplicates).
        assert after_files == before_files
        assert after_syms == before_syms

    def test_unparseable_source_does_not_crash(self, tmp_path):
        _init_git_repo(tmp_path)
        (tmp_path / ".gitignore").write_text(".codemem/\n")
        (tmp_path / "broken.py").write_text("def ::: broken\n")
        _git_add_commit(tmp_path)
        db_path = tmp_path / ".codemem" / "index.db"
        # Should not raise — empty ParseResult is tolerated.
        stats = build_index(tmp_path, db_path, package=".")
        assert stats.files_indexed >= 1
        with db.connect(db_path, read_only=True) as conn:
            # file row exists, just no symbols for it
            paths = [r[0] for r in conn.execute("SELECT path FROM files")]
            assert any("broken.py" in p for p in paths)


# ---------------------------------------------------------------------
# Rebuild integrity (diagram-generation M3 Sub-step 3.5)
#
# build_index turned FK enforcement OFF before `DELETE FROM files`, so the
# cascade never ran; orphaned symbols/edges were then re-attached to whatever
# path reused their file id. Adding one early-sorting file was enough.
# ---------------------------------------------------------------------


def _git_repo(root: Path, files: dict[str, str]) -> None:
    import subprocess

    (root / ".gitignore").write_text(".codemem/\n")
    for name, body in files.items():
        (root / name).write_text(body)

    def run(*a: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            ["git", "-C", str(root), *a], check=True, capture_output=True
        )

    if not (root / ".git").exists():
        run("init", "-q")
        run("config", "user.email", "t@x")
        run("config", "user.name", "T")
    run("add", "-A")
    run("commit", "-qm", "c", "--allow-empty")


def _misattributed(db_path: Path) -> list[tuple[str, str]]:
    """Symbols whose SCIP id names a different file than the row they hang off."""
    with db.connect(db_path, read_only=True) as conn:
        return [
            (path, scip)
            for path, scip in conn.execute(
                "SELECT f.path, s.scip_id FROM symbols s JOIN files f ON f.id = s.file_id"
            )
            if f"{path}#" not in scip
        ]


class TestRebuildIntegrity:
    B = "def beta():\n    return 1\n"
    C = "from b import beta\n\ndef gamma():\n    return beta()\n"

    def test_rebuild_after_adding_early_file_keeps_attribution(
        self, tmp_path: Path
    ) -> None:
        root, db_path = tmp_path / "r", tmp_path / "idx.db"
        root.mkdir()
        _git_repo(root, {"b.py": self.B, "c.py": self.C})
        build_index(root, db_path, package=".")
        _git_repo(
            root, {"a.py": "def alpha():\n    return 0\n"}
        )  # sorts first: shifts ids
        build_index(root, db_path, package=".")
        assert _misattributed(db_path) == []
        with db.connect(db_path, read_only=True) as conn:
            assert conn.execute("SELECT count(*) FROM symbols").fetchone()[0] == 3

    def test_rebuild_drops_files_deleted_from_disk(self, tmp_path: Path) -> None:
        root, db_path = tmp_path / "r", tmp_path / "idx.db"
        root.mkdir()
        _git_repo(root, {"b.py": self.B, "c.py": self.C})
        build_index(root, db_path, package=".")
        (root / "c.py").unlink()
        _git_repo(root, {})
        build_index(root, db_path, package=".")
        with db.connect(db_path, read_only=True) as conn:
            assert [r[0] for r in conn.execute("SELECT path FROM files")] == ["b.py"]
            assert conn.execute("SELECT count(*) FROM edges").fetchone()[0] == 0
            assert conn.execute("SELECT count(*) FROM file_edges").fetchone()[0] == 0

    def test_build_heals_already_corrupted_index(self, tmp_path: Path) -> None:
        """An index corrupted by the old build is repaired by the next build."""
        root, db_path = tmp_path / "r", tmp_path / "idx.db"
        root.mkdir()
        _git_repo(root, {"b.py": self.B, "c.py": self.C})
        build_index(root, db_path, package=".")
        with db.connect(db_path) as conn:  # plant an orphan attached to the wrong file
            fid = conn.execute("SELECT id FROM files WHERE path = 'b.py'").fetchone()[0]
            conn.execute(
                "INSERT INTO symbols(file_id, scip_id, name, kind) "
                "VALUES (?, 'codemem . /gone.py#ghost', 'ghost', 'function')",
                (fid,),
            )
        assert _misattributed(db_path)
        build_index(root, db_path, package=".")
        assert _misattributed(db_path) == []


# ---------------------------------------------------------------------
# p1 M4.1: tracked symlinks resolving outside the repo
# ---------------------------------------------------------------------

_SKIP_LINE = "codemem: skipped {n} tracked symlink(s) resolving outside the repo"


def _link_repo(tiny_repo: Path, outside: Path) -> Path:
    """tiny_repo plus x.py -> <outside>/evil.py, y.py -> src/real.py, gone.py -> missing."""
    (outside / "evil.py").write_text("def stolen(): return 'secret'\n")
    (tiny_repo / "src").mkdir()
    (tiny_repo / "src" / "real.py").write_text("def real(): return 1\n")
    (tiny_repo / "x.py").symlink_to(outside / "evil.py")
    (tiny_repo / "y.py").symlink_to("src/real.py")
    (tiny_repo / "gone.py").symlink_to(tiny_repo / "nowhere.py")
    _git_add_commit(tiny_repo)
    return tiny_repo


class TestOutwardTrackedLinks:
    def test_outward_link_skipped_inward_deduped_dangling_ignored(
        self, tiny_repo, tmp_path_factory, caplog
    ):
        outside = tmp_path_factory.mktemp("outside")
        repo = _link_repo(tiny_repo, outside)
        with caplog.at_level("WARNING", logger="codemem.indexer"):
            files = discover_files(repo)
        resolved = [f.resolve() for f in files]
        assert (outside / "evil.py").resolve() not in resolved
        assert not any(outside.resolve() in f.parents for f in resolved)
        assert resolved.count((repo / "src" / "real.py").resolve()) == 1
        lines = [
            r.getMessage()
            for r in caplog.records
            if "tracked symlink" in r.getMessage()
        ]
        assert lines == [_SKIP_LINE.format(n=1)]

    def test_no_line_when_nothing_is_skipped(self, tiny_repo, caplog):
        with caplog.at_level("WARNING", logger="codemem.indexer"):
            discover_files(tiny_repo)
        assert not [r for r in caplog.records if "tracked symlink" in r.getMessage()]

    def test_rglob_fallback_skips_outward_link(
        self, tmp_path, tmp_path_factory, caplog
    ):
        outside = tmp_path_factory.mktemp("outside-rglob")
        (outside / "evil.py").write_text("def stolen(): pass\n")
        (tmp_path / "a.py").write_text("def a(): pass\n")
        (tmp_path / "x.py").symlink_to(outside / "evil.py")
        with caplog.at_level("WARNING", logger="codemem.indexer"):
            files = discover_files(tmp_path)  # not a git repo
        resolved = {f.resolve() for f in files}
        assert (tmp_path / "a.py").resolve() in resolved
        assert (outside / "evil.py").resolve() not in resolved
        assert [
            r.getMessage()
            for r in caplog.records
            if "tracked symlink" in r.getMessage()
        ] == [_SKIP_LINE.format(n=1)]

    def test_repeat_calls_log_once(self, tiny_repo, tmp_path_factory, caplog):
        # discover_files runs on every MCP query's freshness check (§6.8 M4 W1): one line
        # per repo and count, not one per query.
        repo = _link_repo(tiny_repo, tmp_path_factory.mktemp("outside-repeat"))
        with caplog.at_level("WARNING", logger="codemem.indexer"):
            discover_files(repo)
            discover_files(repo)
        assert [
            r.getMessage()
            for r in caplog.records
            if "tracked symlink" in r.getMessage()
        ] == [_SKIP_LINE.format(n=1)]

    def test_rglob_fallback_filters_by_name_before_resolve(
        self, tmp_path, tmp_path_factory, caplog
    ):
        # As the ls-files branch: a non-indexable name is never resolved, so an outward
        # `blob.bin` link is neither resolved nor counted (§6.8 M4 W2).
        outside = tmp_path_factory.mktemp("outside-names")
        (outside / "evil.py").write_text("def stolen(): pass\n")
        (outside / "blob.bin").write_bytes(b"\0")
        (tmp_path / "x.py").symlink_to(outside / "evil.py")
        (tmp_path / "blob.bin").symlink_to(outside / "blob.bin")
        with caplog.at_level("WARNING", logger="codemem.indexer"):
            discover_files(tmp_path)  # not a git repo
        assert [
            r.getMessage()
            for r in caplog.records
            if "tracked symlink" in r.getMessage()
        ] == [_SKIP_LINE.format(n=1)]

    def test_build_never_opens_the_outside_target_and_exits_cleanly(
        self, tiny_repo, tmp_path_factory, tmp_path, monkeypatch
    ):
        outside = tmp_path_factory.mktemp("outside-build")
        repo = _link_repo(tiny_repo, outside)
        evil = (outside / "evil.py").resolve()
        opened: list[Path] = []
        real_open = Path.open
        real_read_bytes = Path.read_bytes
        real_read_text = Path.read_text

        def spy(fn):
            def wrapper(self, *a, **k):
                if self.resolve() == evil:
                    opened.append(self)
                return fn(self, *a, **k)

            return wrapper

        monkeypatch.setattr(Path, "open", spy(real_open))
        monkeypatch.setattr(Path, "read_bytes", spy(real_read_bytes))
        monkeypatch.setattr(Path, "read_text", spy(real_read_text))
        stats = build_index(repo, tmp_path / "db" / "index.db", package=".")
        assert stats.files_indexed >= 2
        assert opened == []
