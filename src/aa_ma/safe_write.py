"""Write AA-MA files only inside the repo, never through a symlink.

Python twin of ``aa_ma_append_target_ok`` / ``aa_ma_safe_append`` in
``claude-code/hooks/lib/aa-ma-log.sh``. Bash serves the hooks; this module serves
``aa-ma-sync``, which also rewrites ``tasks.md`` whole. The checks run in the same
order and return the same reason text; tests/test_safe_write_parity.py runs every
bats append-target case (mapped by title) through both, so edit both.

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
from pathlib import Path
from typing import IO, Any

__all__ = ["UnsafeTarget", "safe_append", "safe_replace", "target_ok"]

# Mode asked of the kernel for a new file; it applies the umask, as `open(..., "w")` does.
_NEW_FILE_MODE = 0o666
# rwx for user, group and other: a replaced file keeps these, never setuid/setgid/sticky.
_PERMISSION_BITS = 0o777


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
    """``cd ROOT && pwd -P``: lexical ``..`` first (cd -L), else bash's physical retry."""
    joined = root if root.startswith("/") else f"{_logical_cwd()}/{root}"
    for path in (os.path.normpath(joined), joined):
        if os.path.isdir(path) and os.access(path, os.X_OK):
            return os.path.realpath(path)
    return None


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

    The open refuses a final-component symlink (``O_NOFOLLOW``), so one swapped in
    after the check raises ``OSError`` instead of being followed. Any ``OSError``
    from the open or the write propagates to the caller.
    """
    reason = target_ok(root, file)
    if reason is not None:
        raise UnsafeTarget(reason)
    fd = os.open(
        file, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, _NEW_FILE_MODE
    )
    with _wrap(fd, "a") as fh:
        fh.write(f"{line}\n")


def safe_replace(
    root: str | os.PathLike[str], file: str | os.PathLike[str], data: bytes
) -> None:
    """Replace FILE's bytes atomically; raise :class:`UnsafeTarget` if it fails the check.

    Writes a temp file in FILE's directory and ``os.replace``s it over FILE. An existing
    FILE's permission bits are kept (setuid, setgid and sticky are dropped; the owner
    becomes the caller). An absent FILE gets ``0o666`` less the umask, applied by the
    kernel: the umask is never read, because reading it means setting it process-wide.
    On any failure the temp file is removed and the error propagates; FILE is untouched.
    """
    reason = target_ok(root, file)
    if reason is not None:
        raise UnsafeTarget(reason)
    path = Path(file)
    try:
        keep: int | None = os.stat(path).st_mode & _PERMISSION_BITS
    except FileNotFoundError:
        keep = None
    tmp = path.parent / f".{path.name}.{os.urandom(8).hex()}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(tmp, flags, _NEW_FILE_MODE)
    try:
        with _wrap(fd, "wb") as fh:
            if keep is not None:
                os.fchmod(fh.fileno(), keep)
            fh.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.lexists(tmp):
            os.unlink(tmp)


def _wrap(fd: int, mode: str) -> IO[Any]:
    """``os.fdopen`` that closes FD itself if wrapping fails, so it never leaks."""
    try:
        if "b" in mode:
            return os.fdopen(fd, mode)
        return os.fdopen(fd, mode, encoding="utf-8", newline="")
    except BaseException:
        os.close(fd)
        raise
