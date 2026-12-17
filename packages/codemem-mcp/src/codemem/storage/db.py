"""SQLite connection + schema management for codemem.

Single entry point: `connect(path, read_only=False)` returns a configured
connection with per-connection PRAGMAs applied (WAL + busy_timeout +
cache + mmap + foreign_keys). Schema creation and migrations are handled
by `apply_schema()` / `migrate()`.

Design notes (per Task 1.0 + Task 1.2):
- Read-only MCP connections use `mode=ro` URI and get the same per-conn
  PRAGMAs (foreign_keys is a no-op on read paths but harmless).
- Migration is forward-only via `PRAGMA user_version`.
- `application_id=0x434D454D` ('CMEM' ASCII) marks codemem DBs (detectable
  via `sqlite3 file cmd` or `PRAGMA application_id`). The plan-draft value
  `0xC0DE3E33` was corrected during Task 1.2 implementation — that form
  overflows SQLite's signed-int32 application_id column and silently
  stored 0.
- `dst_symbol_id OR dst_unresolved` CHECK lets unresolved imports be
  persisted; M1 Step 1.6 (cross-file edge resolution) can retry them.
"""

from __future__ import annotations

import logging
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from importlib.resources import files as _pkg_files
from pathlib import Path

from ..safety import UnsafeDbPath, UntrustedIndex, check_db_path, is_trusted, stamp

# The main file and every sidecar SQLite may create or replay beside it. One
# list for every cleanup: a copy that missed `-journal` let a planted rollback
# journal survive a rebuild (M15 pre-merge HIGH).
SQLITE_SUFFIXES = ("", "-wal", "-shm", "-journal")


def db_files(path: Path) -> list[Path]:
    """The SQLite file and every sidecar beside it, main file first."""
    return [path.with_name(path.name + s) for s in SQLITE_SUFFIXES]


def remove_db_files(path: Path) -> None:
    """Unlink the SQLite file and every sidecar; absent ones are fine."""
    for f in db_files(path):
        f.unlink(missing_ok=True)


logger = logging.getLogger(__name__)

__all__ = [
    "APPLICATION_ID",
    "CURRENT_SCHEMA_VERSION",
    "MIGRATIONS",
    "UnsafeDbPath",
    "UntrustedIndex",
    "apply_schema",
    "connect",
    "ensure_schema",
    "index_trusted",
    "migrate",
]

APPLICATION_ID = 0x434D454D  # 'CMEM' ASCII = 1129209165 (within signed int32, per SQLite application_id spec)
# v2: git-mining tables; v3: file_edges (diagram-generation M1);
# v4: plugin_edges (code-conventions-impact M10.3)
CURRENT_SCHEMA_VERSION = 4

# Forward-only migrations. Each entry: (target_version, SQL_script_string).
# The initial schema (v1) is provided by schema.sql; migrations here start at v2.
# Migration scripts MUST be idempotent-safe via `IF NOT EXISTS` so a crash
# between `executescript` and `PRAGMA user_version` does not wedge the DB.
_MIGRATION_V2_GIT_MINING = """
-- M3 Task 3.8: git intelligence tables.
-- Adds commits, commit_files (junction), ownership, co_change_pairs.
-- M2 introduced no schema changes — this is the first migration past v1.

-- Commits cache (last 500 by Task 3.1 policy; table has no size limit,
-- writer is responsible for eviction).
CREATE TABLE IF NOT EXISTS commits (
    sha           TEXT    PRIMARY KEY,
    author_email  TEXT    NOT NULL,
    author_time   INTEGER NOT NULL,   -- unix epoch, from `git log --pretty=%at`
    message       TEXT    NOT NULL    -- subject line only, from `%s`
);

CREATE INDEX IF NOT EXISTS idx_commits_author_time ON commits(author_time);

-- Junction: which files each cached commit touched.
-- Not listed in the plan's 3-table summary but required by hot_spots,
-- co_changes, symbol_history to avoid per-query git subprocess calls.
-- ON DELETE CASCADE so evicting a commit purges its file attribution.
CREATE TABLE IF NOT EXISTS commit_files (
    commit_sha  TEXT NOT NULL REFERENCES commits(sha) ON DELETE CASCADE,
    file_path   TEXT NOT NULL,              -- repo-relative; file may have been deleted since
    PRIMARY KEY (commit_sha, file_path)
);

CREATE INDEX IF NOT EXISTS idx_commit_files_path ON commit_files(file_path);

-- Per-file author percentages from `git blame --line-porcelain`.
-- Cache; Task 3.4 recomputes on demand or via `codemem refresh --owners`.
CREATE TABLE IF NOT EXISTS ownership (
    file_path    TEXT    NOT NULL,
    author_email TEXT    NOT NULL,
    line_count   INTEGER NOT NULL,
    percentage   REAL    NOT NULL,          -- 0.0 .. 100.0
    computed_at  INTEGER NOT NULL,          -- unix epoch — cache freshness key
    PRIMARY KEY (file_path, author_email)
);

CREATE INDEX IF NOT EXISTS idx_ownership_file ON ownership(file_path);

-- Pre-materialised co-change counts. Populated as a side-effect of commits
-- cache refresh; query-time co_changes() reads this directly. The CHECK
-- canonicalises ordering so (a,b) and (b,a) cannot both be stored.
CREATE TABLE IF NOT EXISTS co_change_pairs (
    file_a       TEXT    NOT NULL,
    file_b       TEXT    NOT NULL,
    count        INTEGER NOT NULL,
    last_commit  TEXT    REFERENCES commits(sha) ON DELETE SET NULL,
    PRIMARY KEY (file_a, file_b),
    CHECK (file_a < file_b)
);

CREATE INDEX IF NOT EXISTS idx_co_change_pairs_a ON co_change_pairs(file_a);
CREATE INDEX IF NOT EXISTS idx_co_change_pairs_b ON co_change_pairs(file_b);
"""

_MIGRATION_V3_FILE_EDGES = """
-- diagram-generation M1: file-level edges (Python imports today).
-- No CHECK on kind: SQLite cannot ALTER a CHECK, and later kinds are expected.
CREATE TABLE IF NOT EXISTS file_edges (
    src_file_id    INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE,
    dst_file_id    INTEGER          REFERENCES files(id) ON DELETE CASCADE,
    dst_unresolved TEXT,
    kind           TEXT    NOT NULL,
    line           INTEGER,
    CHECK (dst_file_id IS NOT NULL OR dst_unresolved IS NOT NULL)
);

-- Partial unique indexes, NOT a composite PK: SQLite treats NULLs as
-- distinct in a unique key, so a PK over the two mutually-exclusive dst
-- columns never matches and INSERT OR IGNORE de-duplicates nothing.
CREATE UNIQUE INDEX IF NOT EXISTS file_edges_resolved
    ON file_edges(src_file_id, kind, dst_file_id) WHERE dst_file_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS file_edges_unresolved
    ON file_edges(src_file_id, kind, dst_unresolved) WHERE dst_unresolved IS NOT NULL;
CREATE INDEX IF NOT EXISTS file_edges_dst ON file_edges(dst_file_id, kind, src_file_id);
CREATE INDEX IF NOT EXISTS file_edges_src ON file_edges(src_file_id, kind, dst_file_id);
"""

_MIGRATION_V4_PLUGIN_EDGES = """
-- code-conventions-impact M10.3: the plugin surface (Skill(x), /x, subagent_type,
-- hook names) from codemem.draw.plugin_surface.extract(). Node ids, not file ids:
-- .md files are not in `files`. Rebuilt whole at every build and refresh.
CREATE TABLE IF NOT EXISTS plugin_edges (
    src       TEXT NOT NULL,   -- "<kind>:<stem>" of the referring node
    dst       TEXT NOT NULL,   -- "<kind>:<stem>" referenced
    kind      TEXT NOT NULL,   -- the DESTINATION's kind
    ref_class TEXT NOT NULL    -- ON_DISK | DECLARED_EXTERNAL | DANGLING
);
CREATE INDEX IF NOT EXISTS plugin_edges_dst ON plugin_edges(dst);
"""

MIGRATIONS: list[tuple[int, str]] = [
    (2, _MIGRATION_V2_GIT_MINING),
    (3, _MIGRATION_V3_FILE_EDGES),
    (4, _MIGRATION_V4_PLUGIN_EDGES),
]


def _apply_per_connection_pragmas(conn: sqlite3.Connection, *, read_only: bool) -> None:
    """Apply PRAGMAs that are per-connection (not persisted).

    busy_timeout, cache_size, mmap_size, foreign_keys, temp_store must be
    re-issued on every new connection. journal_mode, user_version,
    application_id are persisted at DB level and do NOT need re-issue.
    """
    # The file may be repo-controlled: never run SQL functions from its schema
    # (views, triggers, defaults) with this connection's privileges.
    conn.execute("PRAGMA trusted_schema = OFF")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA cache_size = -65536")  # 64 MB per conn
    conn.execute("PRAGMA mmap_size = 268435456")  # 256 MB; up to DB size
    conn.execute("PRAGMA temp_store = MEMORY")
    if not read_only:
        # FK constraints only enforced on write paths; mode=ro ignores them.
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA synchronous = NORMAL")


def connect(path: str | Path, *, read_only: bool = False) -> sqlite3.Connection:
    """Open a codemem SQLite connection with PRAGMAs applied.

    Parameters
    ----------
    path : str | Path
        Path to the DB file (created if absent and not read_only).
    read_only : bool
        If True, open via `file:...?mode=ro` URI.

    Raises :class:`UnsafeDbPath` per :func:`codemem.safety.check_db_path`, and
    :class:`UntrustedIndex` for a read-only open of an index codemem did not
    build here. A DB file this call creates is stamped as built here.
    """
    path = Path(path)
    # Every reader and writer passes here: readers refuse exactly what writers
    # refuse (codemem.safety, M15 §6.8).
    check_db_path(path)
    created = False
    if read_only:
        uri = f"file:{path}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        # "Created by this call" is decided atomically: an exists() check could
        # be beaten by another writer, and the cleanup below would delete theirs.
        try:
            os.close(
                os.open(
                    path,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                    0o644,
                )
            )
            created = True
        except FileExistsError:
            pass
        conn = sqlite3.connect(path, timeout=5.0)
    _apply_per_connection_pragmas(conn, read_only=read_only)
    if created:
        try:
            stamp(conn, path.parent)
        except Exception:
            # Leave no unstamped file behind: it would read as "not built here".
            conn.close()
            remove_db_files(path)
            raise
    elif read_only and not is_trusted(conn, path.parent):
        conn.close()
        raise UntrustedIndex(
            f"{path} was not built by codemem here; run `codemem build`"
        )
    return conn


def index_trusted(path: str | Path) -> bool:
    """Whether ``path`` is an index codemem built here.

    False for an unstamped, foreign, absent or unreadable index (logged when
    SQLite fails). A refused dir (:class:`UnsafeDbPath`) and a broken trust
    store (``TrustStoreError``) propagate: their remedy is not a rebuild.
    """
    try:
        connect(path, read_only=True).close()
    except UntrustedIndex:
        return False
    except sqlite3.Error as exc:
        if Path(path).exists():
            logger.info(
                "index %s unreadable (%s): treated as untrusted",
                path,
                type(exc).__name__,
            )
        return False
    return True


def _load_initial_schema_sql() -> str:
    """Return the contents of storage/schema.sql as a string.

    Uses importlib.resources so this works both in-source and from an
    installed wheel.
    """
    return (_pkg_files("codemem.storage") / "schema.sql").read_text(encoding="utf-8")


def apply_schema(conn: sqlite3.Connection) -> None:
    """Apply the initial schema (v1) to a fresh DB.

    Idempotent thanks to `CREATE TABLE IF NOT EXISTS` in schema.sql.
    Does NOT overwrite a DB with a higher user_version — callers should
    branch between apply_schema (fresh) and migrate (existing).
    """
    # schema.sql ends by setting user_version = 1; restore a newer version
    # so a DB written by newer code is not walked back by older code.
    prior = _current_user_version(conn)
    conn.executescript(_load_initial_schema_sql())
    if prior > _current_user_version(conn):
        conn.execute(f"PRAGMA user_version = {prior}")


def _current_user_version(conn: sqlite3.Connection) -> int:
    cur = conn.execute("PRAGMA user_version")
    row = cur.fetchone()
    return int(row[0]) if row else 0


def migrate(conn: sqlite3.Connection) -> int:
    """Apply any pending MIGRATIONS. Returns the new user_version.

    Called after `connect()`. If DB is fresh (user_version = 0) the
    caller is expected to run `apply_schema()` first to reach v1; this
    function takes over from v1 upward.

    Each migration runs in its own `with conn:` block. `executescript`
    commits before running, so DDL is NOT rolled back on failure — the
    user_version stays unchanged, but tables created before the error
    remain. Migration scripts are therefore `IF NOT EXISTS`-safe so the
    retry tolerates them.
    """
    current = _current_user_version(conn)
    for target, sql in MIGRATIONS:
        if target > current:
            with conn:  # auto-commit/rollback
                conn.executescript(sql)
                conn.execute(f"PRAGMA user_version = {target}")
            current = target
    return current


def ensure_schema(conn: sqlite3.Connection) -> int:
    """Apply initial schema and run all pending migrations.

    Single entry point for production writers that create or open a
    codemem DB — `indexer.build_index`, `incremental.refresh_incrementally`,
    `journal.wal.replay`. Guarantees a fresh DB lands at
    `CURRENT_SCHEMA_VERSION`, not at v1.

    Idempotent: safe to call on every connect. `apply_schema` only
    creates v1 tables `IF NOT EXISTS`; `migrate` only runs migrations
    whose target > current `PRAGMA user_version`.

    Returns the resulting user_version.

    Regression guard — see L-253: separate `apply_schema` + `migrate`
    calls at each writer site created an integration gap where M3 tools
    (hot_spots, owners, aa_ma_context) silently queried missing tables
    on DBs created in production. This helper is the single place to
    change if the schema pipeline ever grows further stages.
    """
    apply_schema(conn)
    return migrate(conn)


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Context manager that wraps writes in a transaction.

    `with transaction(conn): ... executemany(...) ...` — on exception,
    rolls back. On normal exit, commits. Slightly clearer than the
    auto-commit `with conn:` form when mixing executemany + DDL.
    """
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def is_codemem_db(conn: sqlite3.Connection) -> bool:
    """True if the connected DB was initialized by codemem (application_id matches)."""
    cur = conn.execute("PRAGMA application_id")
    row = cur.fetchone()
    return int(row[0]) == APPLICATION_ID if row else False
