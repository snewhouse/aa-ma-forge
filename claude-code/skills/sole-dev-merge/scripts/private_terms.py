"""Private-terms scanner: keep private names, home paths, e-mails and tokens out of a public repo.

Three layers, because the forge is a public repo:

* **Public layer** — regexes for home-directory paths and e-mail addresses, plus,
  only when ``nickname=True``, the maintainer's nickname used as an addressee. The
  nickname check is scoped to promoted skill dirs: plans and ADRs may name the
  maintainer, whose name is already public through git authorship.
* **Private layer** — a plaintext list of private terms that never enters git. It is
  read from ``$AA_MA_PRIVATE_TERMS`` (default ``~/.claude/private-terms.txt``) and
  matched case-insensitively as substrings, so multi-word and hyphenated names count.
  When the list is absent (CI), the layer is skipped: one stderr line says so and the
  CLI summary reads ``private=skipped``, so a skip is never mistaken for a clean scan.
  An unreadable list, or one with no terms, fails closed (``TermsUnreadable``; exit 2).
* **Credential layer** — the fixed-shape token rules (``_CREDENTIAL_IDS``) of the forge's one
  secret-pattern source, ``src/aa_ma/secret_patterns.tsv``, read from the checkout this script
  lives in (push-gate M3: a pushed token cannot be taken back). A hit is kind
  ``credential`` and never prints the value (file mode adds the rule id); a token in a printed path is shown as
  ``[REDACTED:<rule id>]``. A missing file or rule fails closed (``PatternsUnreadable``; exit 2):
  the scan cannot vouch without them. The rules see shapes only, so a sample key hits too:
  ``--allow-credentials`` (range modes only) lets credential hits through once the operator has
  checked them, and names each one on stderr.

Three CLI modes; stdlib only, so ``sdm.sh`` can run it with ``python3 -I`` in any repo.
``--no-private`` skips the private layer in each (the caller says so); the public layer
always runs.

* ``private_terms.py [--nickname] [--no-private] PATH...`` scans files and directories
  and prints one ``path:line: kind: term`` line per hit (private terms as ``<private>``),
  then ``hits=N private=active|skipped``. ``sdm.sh ship`` runs it on the PR body. Text
  that is not UTF-8 is read anyway (bad bytes replaced, NULs dropped): a skipped file
  would pass as clean.
* ``private_terms.py --unpushed REMOTE [--no-private] [--allow-binary]`` is what
  ``sdm.sh ship`` runs
  before ``git push``: every commit HEAD reaches minus those REMOTE itself advertises
  (``git ls-remote``; local tracking refs prove nothing, they can be stale or belong to
  the remote's previous URL). An unreachable remote is a git failure (exit 2).
* ``private_terms.py --range BASE..HEAD [--no-private] [--allow-binary]`` does the same
  for a fixed range, for tests and ad hoc use.

For each commit the range modes read every added line of its diff as text (merges against
their first parent; binary and ``-diff`` files included, NULs dropped so UTF-16 text
matches), every file name it touches, its message, and, with the private layer only, its
author and committer (every address would match the e-mail rule). Two things cannot be
read, so they are hits: a file the commit adds or changes whose content holds a NUL or is
not UTF-8 (kind ``binary``; decided here from the blob, never by git's 8000-byte heuristic
or a repo's ``diff`` attribute; compressed formats hide their text, and latin-1 text counts
too; ``--allow-binary`` lets them through once the operator has checked them), and an
added Git LFS ``oid`` line (kind ``lfs``; the content behind it is uploaded unread). Replace refs are ignored, as the push ignores them.
Lines already on the base are never read. Each hit prints as
``<commit> <path>:<line>: <kind>`` with any private term in the path masked; a file-name
hit has line ``name``, and messages and identities have paths ``(message)`` and
``(identity)``. Then ``hits=N commits=M [allowed=K] private=active|skipped``.

Exit 0 clean, 1 on any hit, 2 on a usage error, a missing path, a git failure, an
unreadable terms list or unreadable secret patterns.
"""

# ruff: noqa: T201  # why: a CLI — hits go to stdout, diagnostics to stderr
from __future__ import annotations

import functools
import os
import re
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_TERMS = Path.home() / ".claude" / "private-terms.txt"
# A home dir: /home/<u>, /Users/<u> (macOS) and /mnt/<d>/Users/<u> (WSL), with or
# without a trailing slash. The name needs a letter or digit, so the placeholders
# /home/<user>/ ('<' is not allowed) and /home/.../ (dots only) do not match.
_HOME_RE = re.compile(r"/(?:home|Users)/(?=[A-Za-z0-9._-]*[A-Za-z0-9])[A-Za-z0-9._-]+")
# VCS and tool-cache dirs hold no authored prose. Any other dir, dot-prefixed or not,
# ships with the skill through install.sh, so it is scanned.
_SKIP_DIRS = frozenset({".git", "__pycache__", ".pytest_cache", ".ruff_cache"})
# The lookbehind anchors the local part at its start, so `git@host` SSH remotes are
# skipped as a whole instead of matching from `it@host`.
_EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])(?!git@)[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)
_NICKNAME_RE = re.compile(r"\bSte(?:'s)?\b")
# A diff hunk header: the new file's first line number is group 1.
_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
_SHA_SHOWN = 12  # hex digits of a commit id in a hit line
_NEW_FILE_HDR = "+++ b/"  # a diff header naming the file after the change
# The line of an LFS pointer that names the uploaded object; added whenever its content changes.
_LFS_OID_RE = re.compile(r"\s*oid sha256:[0-9a-fA-F]{64}\s*")  # CR, spaces, any case
# A remote name, never an option or a URL: no leading '-', no ':' or '/'.
_REMOTE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
# why: git from PATH, as sdm.sh itself runs it; quotePath off keeps names readable
# --no-replace-objects: refs/replace would show the scan other content than the push sends.
_GIT = ("git", "--no-replace-objects", "-c", "core.quotePath=false")
_GIT_TIMEOUT_S = 120  # one git call; a stalled git must fail the scan, not hang ship
# The token rules only: the generic key=value rules would flag ordinary code and docs.
_CREDENTIAL_IDS = (
    "aws-access-key", "github-token", "github-pat", "gitlab-token", "pypi-token",
    "npm-token", "sk-key", "slack-token", "stripe-key", "google-api-key", "jwt",
    "private-key-block",
)  # fmt: skip
# Where an sk- key may start: not inside a word ("task-..." slugs), but straight after an escape
# whose last character looks like one: \n, %3D, \u003d, \x3d, an ANSI colour such as
# ESC[32m, or the ESC[K that grep --color writes before a match.
_SK_START = (
    r"(?:(?<![0-9A-Za-z])|(?<=\\[nrtbf])|(?<=%[0-9A-Fa-f]{2})|(?<=\\u[0-9A-Fa-f]{4})"
    r"|(?<=\\x[0-9A-Fa-f]{2})|(?<=[\[;][0-9]m)|(?<=[\[;][0-9]{2}m)|(?<=[\[;][0-9]{3}m)|(?<=\[K))"
)
_FORGE_DEPTH = (
    4  # scripts/ -> sole-dev-merge/ -> skills/ -> claude-code/ -> the forge root
)


class TermsUnreadable(Exception):
    """The private terms list exists but cannot be read; never treated as empty."""


class PatternsUnreadable(Exception):
    """The forge secret patterns are missing or malformed; the scan cannot vouch for credentials."""


class GitFailed(Exception):
    """A git call for --range or --unpushed failed; the scan cannot vouch for the commits."""


@dataclass(frozen=True)
class Hit:
    """One finding: where it is, which rule matched, and the matched text.

    ``term`` is left out of ``repr`` and of equality, so neither a printed hit nor
    pytest's dataclass diff can show a private term; output goes through ``shown``.
    """

    path: Path
    line: int
    kind: (
        str  # home-path | email | nickname | private | credential (term = the rule id)
    )
    term: str = field(repr=False, compare=False)

    @property
    def shown(self) -> str:
        """The text safe to print: a private term masked, a credential's rule id only.

        why: an e-mail or home-path match can hold a token (``https://<token>@host``).
        """
        return "<private>" if self.kind == "private" else _redact(self.term)


def _terms_path() -> Path:
    # why: `or` — an empty value means the default, as in sdm.sh's ${VAR:-default}; read as
    # Path("") it would be "." and silently skip the private layer (security review, M4).
    return Path(os.environ.get("AA_MA_PRIVATE_TERMS") or DEFAULT_TERMS).expanduser()


def _load_terms() -> list[str] | None:
    path = _terms_path()
    if not path.is_file():
        print(f"private-terms: {path} absent — private layer skipped", file=sys.stderr)
        return None
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise TermsUnreadable(
            f"private-terms: {path} unreadable ({exc.__class__.__name__})"
        ) from exc
    # why: utf-8-sig drops the standard file-start mark; U+FEFF is not whitespace to
    # str.strip(), so a stray mark elsewhere in a line (e.g. from concatenated lists)
    # would glue onto a term and silently stop it matching.
    stripped = (t.replace("\ufeff", "").strip() for t in lines)
    terms = [t.lower() for t in stripped if t and not t.startswith("#")]
    if not terms:
        # why: an empty or truncated list would report private=active with nothing to
        # match; opting out is explicit (SDM_PRIVATE_TERMS=none / --no-private).
        raise TermsUnreadable(f"private-terms: {path} has no terms")
    return terms


def _patterns_path() -> Path | None:
    # why: resolve() — sdm.sh runs the installed copy through a symlink into the forge checkout
    here = Path(__file__).resolve()
    return (
        here.parents[_FORGE_DEPTH] / "src" / "aa_ma" / "secret_patterns.tsv"
        if len(here.parents) > _FORGE_DEPTH
        else None
    )


@functools.cache
def _credential_rules() -> tuple[tuple[str, re.Pattern[str]], ...]:
    """``(rule id, regex)`` for each of ``_CREDENTIAL_IDS``, from the forge TSV.

    why: a third reader of the TSV (after aa-ma-log.sh and aa_ma.logsetup) — this script is
    stdlib-only and runs with ``python3 -I`` in any repo, so it cannot import aa_ma. Same
    format rules: ``#`` and blank lines skipped, else exactly one tab and a non-empty regex.
    """
    path = _patterns_path()
    if path is None or not path.is_file():
        raise PatternsUnreadable(
            "private-terms: forge secret_patterns.tsv not found beside this script's checkout"
        )
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise PatternsUnreadable(
            f"private-terms: secret_patterns.tsv unreadable ({exc.__class__.__name__})"
        ) from exc
    rules: dict[str, str] = {}
    for n, ln in enumerate(lines, start=1):
        if not ln.strip() or ln.startswith("#"):
            continue
        rid, sep, rx = ln.partition("\t")
        if not sep or not rx or "\t" in rx:
            raise PatternsUnreadable(
                f"private-terms: secret_patterns.tsv line {n} malformed"
            )
        if rid in _CREDENTIAL_IDS and rid in rules:
            raise PatternsUnreadable(
                f"private-terms: secret_patterns.tsv repeats {rid} (line {n})"
            )
        rules.setdefault(rid, rx)  # other ids may repeat (generic-env)
    missing = [r for r in _CREDENTIAL_IDS if r not in rules]
    if missing:
        raise PatternsUnreadable(
            f"private-terms: secret_patterns.tsv lacks {', '.join(missing)}"
        )
    # why: here, not in the TSV: bash reads that too and has no lookbehind.
    rules["sk-key"] = f"{_SK_START}(?:{rules['sk-key']})"
    try:
        return tuple((r, re.compile(rules[r])) for r in _CREDENTIAL_IDS)
    except re.error as exc:
        raise PatternsUnreadable(
            f"private-terms: secret_patterns.tsv regex error ({exc})"
        ) from exc


def _redact(text: str) -> str:
    """``text`` with every credential match replaced by ``[REDACTED:<rule id>]``."""
    for rid, rx in _credential_rules():
        text = rx.sub(f"[REDACTED:{rid}]", text)
    return text


def _line_hits(
    line: str, terms: Iterable[str], *, nickname: bool
) -> list[tuple[str, str]]:
    """Return ``(kind, matched text)`` for every rule that matches one line."""
    found = [("home-path", m.group()) for m in _HOME_RE.finditer(line)]
    found += [("email", m.group()) for m in _EMAIL_RE.finditer(line)]
    if nickname:
        found += [("nickname", m.group()) for m in _NICKNAME_RE.finditer(line)]
    low = line.lower()
    found += [("private", t) for t in terms if t in low]
    for rid, rx in _credential_rules():
        found += [("credential", rid) for _ in rx.finditer(line)]
    return found


def _files(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        if not p.is_dir():
            out.append(p)
            continue
        for f in sorted(p.rglob("*")):
            parts = f.relative_to(p).parts
            if f.is_file() and not _SKIP_DIRS.intersection(parts[:-1]):
                out.append(f)
    return out


def scan(paths: list[Path], *, nickname: bool = False) -> list[Hit]:
    """Return every G1 hit in ``paths`` (files or directories, recursively)."""
    return _scan(paths, _load_terms(), nickname=nickname)


def _scan(paths: list[Path], terms: list[str] | None, *, nickname: bool) -> list[Hit]:
    hits: list[Hit] = []
    for f in _files(paths):
        # why: replace + drop NULs — a file skipped as "not UTF-8" would pass as clean, and
        # latin-1 or UTF-16 text (a Windows editor's default) still holds ASCII terms.
        text = f.read_bytes().decode("utf-8", "replace").replace("\0", "")
        for n, line in enumerate(text.splitlines(), start=1):
            for kind, text_hit in _line_hits(line, terms or (), nickname=nickname):
                hits.append(Hit(f, n, kind, text_hit))
    return hits


# --- --range / --unpushed: what a push would publish -----------------------------


def _git(*args: str, stdin: str | None = None) -> str:
    # why: replace — a non-UTF-8 byte cannot hide an ASCII term or path around it.
    return _git_bytes(*args, stdin=stdin).decode("utf-8", "replace")


def _git_bytes(*args: str, stdin: str | None = None) -> bytes:
    try:
        res = subprocess.run(  # noqa: S603  # why: fixed argv; ranges and remotes are validated
            [*_GIT, *args],
            input=None if stdin is None else stdin.encode(),
            capture_output=True,
            check=False,
            timeout=_GIT_TIMEOUT_S,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitFailed(f"git {args[0]}: {exc.__class__.__name__}") from exc
    if res.returncode != 0:
        msg = res.stderr.decode("utf-8", "replace").strip().splitlines()
        raise GitFailed(
            f"git {args[0]} failed (rc={res.returncode}): {msg[-1] if msg else ''}"
        )
    return res.stdout


def _diff_lines(diff: str) -> Iterable[tuple[str, int, str]]:
    """Yield ``(path, new line number, text)`` for each added line of a ``git show -p``.

    File headers (``---``/``+++``) appear only between ``diff --git`` and the first
    hunk, so a body line whose text starts ``++`` is read as content, not as a header.
    """
    path, n, in_header = "", 0, False
    for raw in diff.split("\n"):
        if raw.startswith("diff --git "):
            in_header = True
            path = raw.split(" b/", 1)[-1]  # replaced by the +++ line when there is one
            continue
        if in_header:
            if raw.startswith(_NEW_FILE_HDR):
                path = raw[len(_NEW_FILE_HDR) :]
            m = _HUNK_RE.match(raw)
            if m:
                in_header, n = False, int(m.group(1))
            continue
        if raw.startswith("+"):
            yield path, n, raw[1:]
            n += 1
        elif raw.startswith(" "):
            n += 1
        elif raw.startswith("@@"):
            m = _HUNK_RE.match(raw)
            n = int(m.group(1)) if m else n


def _mask(text: str, terms: Iterable[str]) -> str:
    for t in terms:
        text = re.sub(re.escape(t), "<private>", text, flags=re.IGNORECASE)
    return text


def _unpushed(remote: str) -> list[str]:
    """rev-list arguments for every commit HEAD reaches that ``remote`` does not advertise."""
    advertised = {ln.split("\t", 1)[0] for ln in _git("ls-remote", remote).splitlines()}
    advertised.discard("")
    # why: only objects we have can be excluded; a remote sha we lack is not an ancestor.
    checked = _git(
        "cat-file", "--batch-check", stdin="\n".join(sorted(advertised)) + "\n"
    )
    present = [
        ln.split(" ", 1)[0]
        for ln in checked.splitlines()
        if not ln.endswith(" missing")
    ]
    return ["HEAD", "--not", *present]


def _commit_texts(sha: str) -> Iterable[tuple[str, str, str]]:
    """Yield ``(path, where, text)`` for each piece of text a commit publishes."""
    for n, line in enumerate(_git("log", "-1", "--format=%B", sha).splitlines(), 1):
        yield "(message)", str(n), line
    names = _git(
        "show", "-z", "--name-only", "--format=", "--diff-merges=first-parent", sha
    )
    for name in filter(None, names.split("\0")):
        yield name, "name", name
    diff = _git(
        "show", "--format=", "--patch", "--text", "--no-color", "--no-ext-diff",
        "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/",
        "--diff-merges=first-parent", sha,
    )  # fmt: skip
    for path, n, line in _diff_lines(diff):
        yield path, str(n), line


def _is_text(data: bytes) -> bool:
    """UTF-8 with no NUL anywhere. Decided here, so no attribute or git heuristic can say so."""
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return b"\0" not in data


def _binary_paths(sha: str) -> Iterable[str]:
    """Paths of the files a commit adds or changes whose new content is not text."""
    # --raw -z: ":<old mode> <new mode> <old oid> <new oid> <status>\0<path>\0" per file;
    # d = a deletion publishes nothing new
    raw = _git(
        "show", "-z", "--raw", "--no-abbrev", "--no-renames", "--diff-filter=d",
        "--format=", "--diff-merges=first-parent", sha,
    ).split("\0")  # fmt: skip
    blobs = [
        (meta.split()[3], path)
        for meta, path in zip(raw[0::2], raw[1::2], strict=False)
        if meta.startswith(":") and meta.split()[1] != "160000"  # gitlink: no blob here
    ]
    if not blobs:
        return
    out = _git_bytes("cat-file", "--batch", stdin="".join(f"{o}\n" for o, _ in blobs))
    pos = 0
    for _, path in blobs:
        nl = out.index(b"\n", pos)
        head = out[pos:nl].split()  # "<oid> blob <size>", or "<oid> missing"
        if len(head) != 3 or head[1] != b"blob":
            raise GitFailed(f"cat-file: no blob for {path} ({head[-1].decode()})")
        size = int(head[2])
        if not _is_text(out[nl + 1 : nl + 1 + size]):
            yield path
        pos = nl + 1 + size + 1  # content, then one LF


def _commit_hits(
    sha: str, terms: list[str], *, allow_binary: bool
) -> list[tuple[str, str, str]]:
    """Return ``(path, where, kind)`` for every hit in one commit."""
    hits: list[tuple[str, str, str]] = []
    ident = _git("log", "-1", "--format=%an <%ae> %cn <%ce>", sha).lower()
    if any(t in ident for t in terms):  # private layer only: see module doc
        hits.append(("(identity)", "1", "private"))
    for path, where, text in _commit_texts(sha):
        if _LFS_OID_RE.fullmatch(text):
            hits.append((path, where, "lfs"))
        # why: drop NULs — UTF-16 text matches once they are gone
        found = _line_hits(text.replace("\0", ""), terms, nickname=False)
        hits += [(path, where, kind) for kind, _ in found]
    if not allow_binary:
        hits += [(path, "name", "binary") for path in _binary_paths(sha)]
    return hits


def scan_range(
    revs: list[str], terms: list[str] | None, *, allow_binary: bool = False
) -> tuple[list[str], int]:
    """Return ``(hit lines, commit count)`` for every commit ``git rev-list revs`` names."""
    # why: --stdin — a remote can advertise more refs than an argv holds
    commits = _git(
        "rev-list", "--reverse", "--stdin", stdin="\n".join(revs) + "\n"
    ).split()
    tl = terms or []
    out = [
        f"{sha[:_SHA_SHOWN]} {_mask(_redact(path), tl)}:{where}: {kind}"
        for sha in commits
        for path, where, kind in _commit_hits(sha, tl, allow_binary=allow_binary)
    ]
    return out, len(commits)


def _valid_range(rng: str) -> bool:
    base, sep, head = rng.partition("..")
    # why: '...' is a symmetric difference (would read base's side); '-x' would be an option
    return bool(sep and base and head) and not any(
        s.startswith(("-", ".")) for s in (base, head)
    )


def _summary(
    hits: int, terms: list[str] | None, commits: int | None = None, allowed: int = 0
) -> str:
    """The last stdout line; ``sdm.sh`` parses every ``key=`` in it."""
    counted = "" if commits is None else f" commits={commits}"
    counted += f" allowed={allowed}" if allowed else ""
    return f"hits={hits}{counted} private={'skipped' if terms is None else 'active'}"


# mode -> (argument check, rev-list arguments for it)
_RANGE_MODES = {
    "--range": (_valid_range, lambda arg: [arg]),
    "--unpushed": (lambda arg: bool(_REMOTE_RE.fullmatch(arg)), _unpushed),
}


def _main_range(argv: list[str]) -> int:
    flags = {"--no-private", "--allow-binary", "--allow-credentials"}
    rest = [a for a in argv if a not in flags]
    if len(rest) != 2 or not _RANGE_MODES[rest[0]][0](rest[1]):
        print(
            "private-terms: usage: private_terms.py (--range BASE..HEAD | --unpushed REMOTE)"
            " [--no-private] [--allow-binary] [--allow-credentials]",
            file=sys.stderr,
        )
        return 2
    mode, arg = rest
    try:
        _credential_rules()  # fail closed before any git call
        terms = None if "--no-private" in argv else _load_terms()
        revs = _RANGE_MODES[mode][1](arg)
        hits, commits = scan_range(revs, terms, allow_binary="--allow-binary" in argv)
    except (TermsUnreadable, PatternsUnreadable, GitFailed) as exc:
        msg = str(exc)
        print(
            msg if msg.startswith("private-terms:") else f"private-terms: {msg}",
            file=sys.stderr,
        )
        return 2
    allowed: list[str] = []
    if "--allow-credentials" in argv:
        # every range hit line ends with its kind
        allowed = [h for h in hits if h.endswith(": credential")]
        hits = [h for h in hits if not h.endswith(": credential")]
        for h in allowed:
            print(f"private-terms: allowed: {h}", file=sys.stderr)
    for h in hits:
        print(h)
    print(_summary(len(hits), terms, commits, len(allowed)))
    return 1 if hits else 0


def main(argv: list[str]) -> int:
    """CLI: print hits and a ``hits=N`` summary; exit 1 when anything matched."""
    if argv[:1] in (["--range"], ["--unpushed"]):
        return _main_range(argv)
    nick = "--nickname" in argv
    no_private = "--no-private" in argv
    paths = [Path(a) for a in argv if a not in ("--nickname", "--no-private")]
    if not paths:
        print(
            "usage: private_terms.py [--nickname] [--no-private] PATH... | --range BASE..HEAD | --unpushed REMOTE",
            file=sys.stderr,
        )
        return 2
    missing = [p for p in paths if not p.exists()]
    if missing:
        print(
            f"private-terms: no such path: {', '.join(map(str, missing))}",
            file=sys.stderr,
        )
        return 2
    try:
        _credential_rules()
        terms = None if no_private else _load_terms()
    except (TermsUnreadable, PatternsUnreadable) as exc:
        print(exc, file=sys.stderr)
        return 2
    hits = _scan(paths, terms, nickname=nick)
    for h in hits:
        # why: Hit.shown masks a private term or credential, so CI logs cannot leak it.
        print(f"{_redact(str(h.path))}:{h.line}: {h.kind}: {h.shown}")
    print(_summary(len(hits), terms))
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
