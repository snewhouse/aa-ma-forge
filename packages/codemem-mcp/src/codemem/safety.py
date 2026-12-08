"""codemem's rules for repo-controlled inputs (M15 §6.8).

The index dir is repo-controlled when ``CODEMEM_DB`` points into a repo (the
default is outside it, M16). A clone can then commit it, or any entry in it,
as a link to a user file: one refresh would overwrite the target with SQLite,
and even a read-only open of a WAL-mode target creates ``-wal``/``-shm`` beside
it. :func:`check_db_path` refuses such a dir. A clone (or a zip) can also ship a
whole index whose rows do not match the code. Detecting that through git was
bypassed four ways, so codemem trusts only an index it built itself: a DB file
codemem creates is stamped with this user's nonce for its directory, kept
outside the repo (:func:`trust_record`), and :func:`is_trusted` compares the
two. ``storage.db.connect`` applies both rules for every reader and writer;
``aa_ma.render.graph`` carries a twin (aa_ma never imports codemem), pinned by
``tests/codemem/test_safety_parity.py``.
"""

from __future__ import annotations

import errno
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import stat
import subprocess
from pathlib import Path

__all__ = [
    "GIT_LOCATION",
    "GIT_OVERRIDES",
    "SAFE_GIT_CONFIG",
    "UnsafeRepo",
    "check_git_config",
    "safe_git_env",
    "GIT_TIMEOUT_S",
    "SAFE_GIT",
    "NONCE_BYTES",
    "TRUST_KEY",
    "TrustStoreError",
    "UnsafeDbPath",
    "UntrustedIndex",
    "check_db_path",
    "is_trusted",
    "stamp",
    "trust_record",
]

# Every git call on the index path. Command-scope config outranks the repo's
# own .git/config, which can name commands git runs: `git ls-files` and
# `git status` both run core.fsmonitor (measured 2026-10-14).
SAFE_GIT = ("git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null")

# Per git call on the query path. A healthy local rev-parse / ls-files takes
# ms; past 1 s git is wedged (a stuck index.lock, a hung mount) and the answer
# is "unknown". Same budget as the session-start Code-intel line.
GIT_TIMEOUT_S = 1.0


# The ``meta`` row holding a DB's stamp.
TRUST_KEY = "trust_nonce"

# 128-bit nonce: unguessable by a repo that cannot read the user's state dir.
NONCE_BYTES = 16
# A record is one hex nonce line; reading more than this means it is not one.
_RECORD_MAX_BYTES = 256
# os.link errnos meaning "this filesystem has no hard links" (FUSE, SMB, exFAT).
_NO_HARD_LINKS = {errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EXDEV}


class UnsafeDbPath(OSError):
    """The DB dir is a symlink, holds one, cannot be listed, or its index is untrusted."""


class UntrustedIndex(UnsafeDbPath):
    """The index carries no stamp for this user and directory: codemem did not build it here."""


class TrustStoreError(OSError):
    """This user's trust store cannot be read or written: a local fault, not a repo's."""


def check_db_path(db_path: Path) -> None:
    """Raise :class:`UnsafeDbPath` if ``db_path``'s dir is, holds or hides a symlink.

    Refused when the dir, or ANY entry in it, is a symlink (a list of names
    goes stale: SQLite alone adds ``-journal``), or when it cannot be listed
    (e.g. a regular file where the dir should be). A missing dir is fine (the
    caller creates it). The message names only the dir, never a repo-chosen
    entry. Point ``CODEMEM_DB`` at a dedicated dir.
    """
    db_dir = Path(db_path).parent
    if db_dir.is_symlink():
        raise UnsafeDbPath(f"{db_dir} is a symlink; codemem refuses it")
    try:
        linked = any(p.is_symlink() for p in db_dir.iterdir())
    except FileNotFoundError:
        return
    except OSError as exc:
        raise UnsafeDbPath(
            f"{db_dir} cannot be listed ({type(exc).__name__}); codemem refuses it"
        ) from exc
    if linked:
        raise UnsafeDbPath(f"{db_dir} holds a symlink; codemem refuses it")


def trust_record(db_dir: Path) -> Path:
    """This user's nonce file for ``db_dir``: outside every repo, keyed by its real path."""
    state = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    key = hashlib.sha256(os.fsencode(os.path.realpath(db_dir))).hexdigest()
    return Path(state) / "codemem" / "trust" / key


_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


def _open_store(store: Path, *, create: bool) -> int | None:
    """A descriptor on the trust dir, checked private to this user; None if absent.

    Every later check, read and write goes through this one descriptor, so the
    directory cannot be swapped between the check and the use (TOCTOU). A
    shared ``XDG_STATE_HOME`` (another user's or group-writable trust dir)
    would let someone plant a nonce they know, so it is refused.
    """
    try:
        if create:
            # why: only the leaf dir gets 0700 from mkdir; the fstat check below rejects a shared one
            store.mkdir(parents=True, exist_ok=True, mode=0o700)
        dfd = os.open(store, os.O_RDONLY | os.O_DIRECTORY | _NOFOLLOW)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise TrustStoreError(
            f"trust store {store} unusable ({type(exc).__name__})"
        ) from exc
    st = os.fstat(dfd)
    if st.st_uid != os.getuid() or st.st_mode & 0o022:
        os.close(dfd)
        raise TrustStoreError(
            f"trust store {store} is not a private directory of this user"
        )
    return dfd


def _read_at(dfd: int, name: str, store: Path) -> str | None:
    """The nonce in record ``name``; None if it is absent or empty."""
    try:
        fd = os.open(name, os.O_RDONLY | _NOFOLLOW, dir_fd=dfd)
        with os.fdopen(fd, "rb") as fh:
            data = fh.read(_RECORD_MAX_BYTES)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise TrustStoreError(
            f"trust store {store} unreadable ({type(exc).__name__})"
        ) from exc
    try:
        return data.decode("ascii").strip() or None
    except UnicodeDecodeError as exc:
        raise TrustStoreError(
            f"trust record {store / name} does not hold a nonce"
        ) from exc


def _write_at(dfd: int, name: str, *, replace: bool) -> None:
    """Write a fresh nonce as record ``name``: whole or not at all, never over another's.

    ``replace`` is set only for an empty record (a crash before its data
    reached disk), which stamped nothing.
    """
    nonce = secrets.token_hex(NONCE_BYTES) + "\n"
    tmp = f".{name}.{secrets.token_hex(8)}.tmp"
    fd = os.open(
        tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW, 0o600, dir_fd=dfd
    )
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(nonce)
            fh.flush()
            os.fsync(fh.fileno())  # the record must never appear empty after a crash
        if replace:
            os.replace(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
            return
        try:
            os.link(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
        except FileExistsError:
            return  # a concurrent build created it first; use theirs
        except OSError as exc:
            if exc.errno not in _NO_HARD_LINKS:
                raise
            # No hard links on this filesystem: create it directly (a reader may briefly see it empty).
            try:
                wfd = os.open(
                    name,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW,
                    0o600,
                    dir_fd=dfd,
                )
            except FileExistsError:
                return
            with os.fdopen(wfd, "w") as fh:
                fh.write(nonce)
                fh.flush()
                os.fsync(fh.fileno())
    finally:
        try:
            os.unlink(tmp, dir_fd=dfd)
        except FileNotFoundError:
            pass  # renamed into place, or never created


def _nonce(db_dir: Path, *, create: bool) -> str | None:
    """This user's nonce for ``db_dir``; None if there is none and ``create`` is off.

    Raises :class:`TrustStoreError` when the store itself cannot be used, so a
    broken state dir is never mistaken for a hostile index. An empty record
    stamps nothing, so creating replaces it.
    """
    rec = trust_record(db_dir)
    dfd = _open_store(rec.parent, create=create)
    if dfd is None:
        return None
    try:
        nonce = _read_at(dfd, rec.name, rec.parent)
        if nonce is not None or not create:
            return nonce
        try:
            os.stat(rec.name, dir_fd=dfd, follow_symlinks=False)
            empty_record = True
        except FileNotFoundError:
            empty_record = False
        try:
            _write_at(dfd, rec.name, replace=empty_record)
        except OSError as exc:
            raise TrustStoreError(
                f"trust store {rec.parent} unwritable ({type(exc).__name__})"
            ) from exc
        nonce = _read_at(dfd, rec.name, rec.parent)
        if nonce is None:
            raise TrustStoreError(f"trust record {rec} is empty after writing it")
        return nonce
    finally:
        os.close(dfd)


def stamp(conn: sqlite3.Connection, db_dir: Path) -> None:
    """Mark a DB codemem has just created in ``db_dir`` as built here.

    Raises :class:`TrustStoreError` when the trust store cannot be used.
    """
    nonce = _nonce(db_dir, create=True)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (TRUST_KEY, nonce)
    )
    conn.commit()


def is_trusted(conn: sqlite3.Connection, db_dir: Path) -> bool:
    """Whether the open DB carries this user's nonce for ``db_dir``."""
    nonce = _nonce(db_dir, create=False)
    if nonce is None:
        return False
    try:
        row = conn.execute(
            "SELECT value FROM meta WHERE key = ?", (TRUST_KEY,)
        ).fetchone()
    except sqlite3.Error:
        return False
    if row is None:
        return False
    # bytes: compare_digest raises TypeError on a non-ASCII str
    stored = str(row[0]).encode("utf-8", "surrogatepass")
    return hmac.compare_digest(stored, nonce.encode())


# ---------------------------------------------------------------------------------------------
# Git-history calls on an untrusted repo (p1 M3). A repo's own git config can name commands git
# runs: `blame` runs attribute-selected textconv / filter drivers and core.fsmonitor, `log` runs
# gpg.program under log.showSignature (M3.1 matrix,
# docs/research/p1-untrusted-repo-hardening-git-vectors.md). The env alone does not stop the
# attribute drivers, so check_git_config refuses any repo whose own config holds a key outside the
# allowlist. Twin of aa_ma.analysis.stamp (codemem cannot import aa_ma; .importlinter contract 4),
# pinned by tests/codemem/test_safety_parity.py: refuses iff stamp refuses, same key classes.
# ---------------------------------------------------------------------------------------------


class UnsafeRepo(Exception):
    """The repo's own git config (or git dir) could make codemem's git calls run commands.

    ``key_classes`` names refused keys by section and variable, never a value.
    """

    def __init__(self, message: str, key_classes: list[str] | None = None) -> None:
        super().__init__(message)
        self.key_classes: list[str] = list(key_classes or [])


# Command-scope config outranks the repo's own .git/config. stamp also sets core.quotePath, which
# only changes path quoting in output; codemem's parsers expect git's default.
GIT_OVERRIDES = (
    ("core.fsmonitor", "false"),
    ("core.hooksPath", "/dev/null"),
    ("log.showSignature", "false"),
)
# Same allowlist as stamp (keys from `git config --list` are lowercase).
SAFE_GIT_CONFIG = re.compile(
    r"core\.(repositoryformatversion|filemode|bare|logallrefupdates|ignorecase"
    r"|precomposeunicode|symlinks|autocrlf|eol|safecrlf|quotepath)"
    r"|extensions\.(objectformat|refstorage|worktreeconfig|relativeworktrees)"
    r"|remote\..+\.(url|pushurl|fetch|tagopt|prune|mirror|glab-resolved)"
    r"|branch\..+\.(remote|merge|rebase|pushremote|description|vscode-merge-base)"
    r"|submodule\..+\.(url|active)"
    r"|lfs\.repositoryformatversion"
    r"|user\.(name|email)|init\.defaultbranch|pull\.rebase|push\.default|fetch\.prune"
    r"|commit\.gpgsign"  # inert: only `git commit` signs (probe, 2026-12-08)
)
# A key the overrides set at command scope cannot take effect from the repo's own config.
OVERRIDDEN_KEYS = frozenset(k.lower() for k, _ in GIT_OVERRIDES)
_TARGET_SCOPES = {"local", "worktree"}
# git writes core.worktree into every submodule's own config.
_SUBMODULE_KEYS = {"core.worktree"}
# Variables naming another repo, index or object store, or adding config (stamp.GIT_LOCATION).
GIT_LOCATION = frozenset(
    {
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_COMMON_DIR",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_NAMESPACE",
        "GIT_CEILING_DIRECTORIES",
        "GIT_DISCOVERY_ACROSS_FILESYSTEM",
        "GIT_LITERAL_PATHSPECS",
        "GIT_GLOB_PATHSPECS",
        "GIT_NOGLOB_PATHSPECS",
        "GIT_ICASE_PATHSPECS",
        "GIT_CONFIG_PARAMETERS",
        "GIT_CONFIG",  # redirects `git config --list` to another file (§6.8 M3 security INFO)
    }
)
# The user's global/system config may define drivers the repo's .gitattributes could select.
_ISOLATED_CONFIG = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
# The check's own git calls (rev-parse, config --list): a FIFO in a hostile config would block.
# Deliberately a tenth of stamp's GIT_TIMEOUT_S (300): codemem runs it inside interactive MCP
# tool calls, not a batch assessment.
CHECK_TIMEOUT_S = 30.0
# A worktree's `gitdir` back-reference is one short path.
_BACKREF_MAX_BYTES = 4096


def safe_git_env() -> dict[str, str]:
    """This process's env for git on an untrusted repo.

    No inherited repo location, absolute-only PATH, overrides at command scope, the user's
    global/system config isolated.
    """
    inherited = {k: v for k, v in os.environ.items() if k not in GIT_LOCATION}
    path = os.pathsep.join(
        e for e in os.environ.get("PATH", "").split(os.pathsep) if os.path.isabs(e)
    )
    overrides = {"GIT_CONFIG_COUNT": str(len(GIT_OVERRIDES))}
    for i, (key, value) in enumerate(GIT_OVERRIDES):
        overrides |= {f"GIT_CONFIG_KEY_{i}": key, f"GIT_CONFIG_VALUE_{i}": value}
    return inherited | {"PATH": path} | overrides | _ISOLATED_CONFIG


def _run(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(  # noqa: S603  # why: fixed `git` argv; --end-of-options before user values
            ["git", "-C", str(repo), *args],  # noqa: S607  # why: `git` from PATH by design; safe_git_env keeps PATH absolute-only
            capture_output=True,
            text=True,
            check=False,
            env=safe_git_env(),
            stdin=subprocess.DEVNULL,  # never our stdin: the MCP server talks JSON-RPC on it (§6.8 M3)
            timeout=CHECK_TIMEOUT_S,
        )
    except subprocess.TimeoutExpired:
        raise UnsafeRepo(
            f"{repo}: git did not finish within {CHECK_TIMEOUT_S}s"
        ) from None


def _inside(root: str, path: str) -> bool:
    return path == root or path.startswith(root + os.sep)


def _read_backref(path: Path) -> str:
    """A small regular file's text, never through a symlink, never blocking on a FIFO."""
    fd = os.open(path, os.O_RDONLY | _NOFOLLOW | getattr(os, "O_NONBLOCK", 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(f"{path}: not a regular file")
        data = os.read(fd, _BACKREF_MAX_BYTES + 1)
    finally:
        os.close(fd)
    if len(data) > _BACKREF_MAX_BYTES:
        raise OSError(f"{path}: larger than {_BACKREF_MAX_BYTES} bytes")
    return data.decode("utf-8")


def _is_worktree_of(root: str, git_dir: str, common: str) -> bool:
    """git_dir is `<common>/worktrees/<name>` and its `gitdir` names `<root>/.git` back."""
    if _inside(root, git_dir) or os.path.dirname(git_dir) != os.path.join(
        common, "worktrees"
    ):
        return False
    try:
        back = _read_backref(Path(git_dir) / "gitdir").strip()
    except (OSError, UnicodeDecodeError):
        return False
    return bool(back) and os.path.realpath(os.path.join(git_dir, back)) == os.path.join(
        root, ".git"
    )


def _containment_root(repo: Path) -> str:
    """The directory the repo's git dir must sit in.

    The toplevel when it contains ``repo`` (a subdirectory was given), else ``repo`` itself.
    Only containment uses it. Every check reads the repo as given (``git -C repo``), the view
    GitMiner mines: reading the toplevel's config instead let a ``core.worktree`` steered at a
    clean ancestor launder a hostile repo (§6.8 M3 security W1). Steering needs a
    ``core.worktree`` key in the config that is read, and that key is refused.
    """
    out = _run(repo, "rev-parse", "--show-toplevel")
    top = out.stdout.strip()
    real = os.path.realpath(repo)
    if out.returncode == 0 and top and _inside(os.path.realpath(top), real):
        return os.path.realpath(top)
    return real


def _check_git_dir(repo: Path) -> Path:
    """The repo's common git dir; refuses one outside its containment root (stamp._check_git_dir)."""
    out = _run(
        repo,
        "rev-parse",
        "--path-format=absolute",
        "--git-dir",
        "--git-common-dir",
        "--end-of-options",
    )
    lines = out.stdout.splitlines()  # rev-parse echoes --end-of-options as a last line
    if out.returncode != 0 or len(lines) < 2:
        raise UnsafeRepo(f"{repo}: cannot resolve its git dir")
    root = _containment_root(repo)
    git_dir, common = (os.path.realpath(p) for p in lines[:2])
    if (_inside(root, git_dir) and _inside(root, common)) or _is_worktree_of(
        root, git_dir, common
    ):
        return Path(common)
    raise UnsafeRepo(f"{repo}: its git dir is outside the repo")


def _config_keys(repo: Path, *args: str) -> list[str]:
    listed = _run(repo, "config", *args, "--list", "-z", "--end-of-options")
    if listed.returncode != 0:
        raise UnsafeRepo(f"{repo}: cannot read its git config")
    return [e.split("\n", 1)[0] for e in listed.stdout.split("\0") if e]


def _key_class(key: str) -> str:
    section, _, rest = key.partition(".")
    return f"{section}.*.{rest.rsplit('.', 1)[1]}" if "." in rest else key


def _module_configs(common_dir: Path) -> list[Path]:
    """Every submodule config under ``<common>/modules``, never through a link.

    Refuses a symlinked directory or a config that is not a regular file (a link to /dev/stdin,
    a FIFO): git would read whatever it names. Walks without following links, since glob skips
    linked directories silently (§6.8 M3 r2). Twinned in codemem.safety / aa_ma stamp.
    """
    modules = common_dir / "modules"
    # os.walk follows a link given as its root, and by default skips a directory it cannot read
    # without a word: both would let a config go unchecked (§6.8 M3 r3).
    if modules.is_symlink():
        raise UnsafeRepo(f"{common_dir}: modules/ is a symlink")

    def unreadable(err: OSError) -> None:
        raise UnsafeRepo(f"{common_dir}: a submodule dir cannot be read") from err

    found: list[Path] = []
    if not modules.exists():
        return found
    for dirpath, dirnames, filenames in os.walk(
        modules, onerror=unreadable, followlinks=False
    ):
        for name in dirnames + filenames:
            path = Path(dirpath, name)
            if path.is_symlink() and (name in dirnames or name == "config"):
                raise UnsafeRepo(f"{common_dir}: a submodule config path is a symlink")
        if "config" in filenames:
            config = Path(dirpath, "config")
            if not config.is_file():
                raise UnsafeRepo(
                    f"{common_dir}: a submodule config is not a regular file"
                )
            found.append(config)
    return sorted(found)


def check_git_config(repo: Path) -> None:
    """Refuse a repo whose git config could make codemem's git calls run commands.

    Refused: a key outside SAFE_GIT_CONFIG and OVERRIDDEN_KEYS in the local, worktree or any
    submodule's config; a submodule config that is not a regular file; a git dir outside the
    repo. ``repo`` may be a subdirectory. A directory git cannot open as a repo passes: git then
    reads no repo config (codemem indexes non-git projects; §6.8 M3 code W2). Raises
    :class:`UnsafeRepo`; the message names key classes, never values.
    """
    repo = Path(repo)
    # Safe only because GitMiner runs every later call with the same `-C repo` and env: a value
    # that breaks this rev-parse breaks those too (§6.8 M3 r2: 48 bad values probed).
    if _run(repo, "rev-parse", "--git-dir").returncode != 0:
        return
    common_dir = _check_git_dir(repo)
    entries = _config_keys(repo, "--show-scope")
    found = {
        k for scope, k in zip(entries[::2], entries[1::2]) if scope in _TARGET_SCOPES
    }
    for module in _module_configs(common_dir):
        found |= set(_config_keys(repo, "--file", str(module))) - _SUBMODULE_KEYS
    unsafe = sorted(
        {
            _key_class(k)
            for k in found
            if k not in OVERRIDDEN_KEYS and not SAFE_GIT_CONFIG.fullmatch(k)
        }
    )
    if unsafe:
        raise UnsafeRepo(
            f"{repo}: its git config sets keys outside the safe list ({', '.join(unsafe)})",
            unsafe,
        )
