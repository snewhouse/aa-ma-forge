"""Write AA-MA files only inside the repo, never through a symlink.

Python twin of ``aa_ma_append_target_ok`` / ``aa_ma_safe_append`` in
``claude-code/hooks/lib/aa-ma-log.sh``. Bash serves the hooks; this module serves
``aa-ma-sync``, which also rewrites ``tasks.md`` whole. The checks run in the same
order and return the same reason text; tests/test_safe_write_parity.py runs every
case through both, so edit both.

A target is safe when ROOT is a non-empty directory, the path has no ``..``
component, it lies under ROOT (the given, possibly logical, ROOT or its physical
path), no component from the physical ROOT down is a symlink, and the target is
absent or a regular file.

ponytail: check-then-write, and hardlinks (link count > 1) pass; an attacker racing
the gap or pre-linking needs write access below ROOT at run time, not just a
committed tree. Same ceiling as the bash helper.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

__all__ = ["UnsafeTarget", "safe_append", "safe_replace", "target_ok"]


class UnsafeTarget(Exception):
    """The target failed :func:`target_ok`; the message is the refusal reason."""


def _logical_cwd() -> str:
    """The shell's view of the cwd: ``$PWD`` when it names the same directory, else physical."""
    pwd = os.environ.get("PWD", "")
    # A stale $PWD (not a directory, or another one) falls back to the physical cwd, as bash does.
    if pwd.startswith("/") and os.path.isdir(pwd) and os.path.samefile(pwd, "."):
        return pwd
    return os.getcwd()


def _physical_dir(root: str) -> str | None:
    """``cd ROOT && pwd -P``: lexical ``..`` first (cd -L), then the physical path."""
    path = root if root.startswith("/") else f"{_logical_cwd()}/{root}"
    path = os.path.normpath(path)
    if not os.path.isdir(path) or not os.access(path, os.X_OK):
        return None
    return os.path.realpath(path)


def _below(path: str, root: str) -> str | None:
    """PATH relative to ROOT when PATH lies strictly below it, else ``None`` (boundary-aware)."""
    prefix = f"{root}/"
    return path[len(prefix) :] if path.startswith(prefix) else None


def target_ok(root: str | os.PathLike[str], file: str | os.PathLike[str]) -> str | None:
    """Return ``None`` when FILE is a safe write target under ROOT, else the reason.

    Raw strings, not resolved paths, so the empty-ROOT and trailing-slash cases
    behave as in bash. Reasons: ``empty ROOT``, ``'..' in path``,
    ``ROOT not a directory``, ``outside <physical root>``, ``symlink at <path>``,
    ``not a regular file``.
    """
    root_s = os.fspath(root)
    file_s = os.fspath(file)
    if not root_s:
        return "empty ROOT"
    if "/../" in f"/{file_s}/":
        return "'..' in path"
    root_p = _physical_dir(root_s)
    if root_p is None:
        return "ROOT not a directory"
    while root_s.endswith("/") and root_s != "/":
        root_s = root_s[:-1]
    f = file_s if file_s.startswith("/") else f"{os.getcwd()}/{file_s}"
    anchor = root_p.removesuffix("/")
    rel = _below(f, root_s)
    if rel is None:
        rel = _below(f, anchor)
    if rel is None:
        return f"outside {root_p}"
    return _walk(anchor, rel)


def _walk(anchor: str, rel: str) -> str | None:
    """Refuse a symlink at any component of REL below ANCHOR, or a non-regular target."""
    cur = anchor
    for part in rel.split("/"):
        if not part:
            continue
        cur = f"{cur}/{part}"
        if os.path.islink(cur):
            return f"symlink at {cur}"
    if os.path.exists(cur) and not os.path.isfile(cur):
        return "not a regular file"
    return None


def safe_append(
    root: str | os.PathLike[str], file: str | os.PathLike[str], line: str
) -> None:
    """Append ``line`` and a newline to FILE; raise :class:`UnsafeTarget` if it fails the check.

    An ``OSError`` from the write itself propagates to the caller.
    """
    reason = target_ok(root, file)
    if reason is not None:
        raise UnsafeTarget(reason)
    with open(file, "a", encoding="utf-8", newline="") as fh:
        fh.write(f"{line}\n")


def _default_mode() -> int:
    """``0o666`` less the umask: the mode a plain ``open(..., "w")`` would give."""
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


def safe_replace(
    root: str | os.PathLike[str], file: str | os.PathLike[str], data: bytes
) -> None:
    """Replace FILE's bytes atomically; raise :class:`UnsafeTarget` if it fails the check.

    Writes a temp file in FILE's directory, gives it FILE's mode (or the umask
    default when FILE is absent) and ``os.replace``s it over FILE. On any failure
    the temp file is removed and the error propagates; FILE is untouched.
    """
    reason = target_ok(root, file)
    if reason is not None:
        raise UnsafeTarget(reason)
    path = Path(file)
    try:
        mode = os.stat(path).st_mode & 0o7777
    except FileNotFoundError:
        mode = _default_mode()
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            os.fchmod(fh.fileno(), mode)
        os.replace(tmp, path)
    finally:
        if os.path.lexists(tmp):
            os.unlink(tmp)
