#!/usr/bin/env python3
# ruff: noqa: D103, D205, T201, S101, S108, S603, S607  # why: throwaway ADR-0003 prototype on prototype/codemem-git-vectors, never merged; prints its matrix and runs git on scratch repos by design
"""PROTOTYPE (p1-untrusted-repo-hardening M3.1): which git config/attribute vectors in an
untrusted repo make codemem's git-history calls run an attacker-named command?

Every cell is evidence from running git: an attacker script `touch`es a marker file; a cell is
"ran" only if a marker exists after the call returned. One fresh scratch repo per
(vector, call, mode) so markers are unambiguous.

Run:   python3 git_vectors.py                       (stdlib; replica of stamp.safe_env)
  or   uv run --project <aa-ma-forge> python -I git_vectors.py   (imports aa_ma.analysis.stamp,
       real safe_env + real check_git_config)
Output: markdown tables on stdout; JSON of all cells to <work>/results.json.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

WORK = Path(
    os.environ.get(
        "PROTO_WORK", "/tmp/claude-1000/s/944095084446/scratchpad/proto/work"
    )
)
HOME = WORK / "home"
TIMEOUT = 30

try:  # optional: the real hardened env + check
    from aa_ma.analysis import stamp  # type: ignore[import-not-found]  # why: optional, via uv
except ImportError:  # why: script must also run stdlib-only
    stamp = None
    print(
        "note: aa_ma not importable; using inline safe_env replica, no check column",
        file=sys.stderr,
    )

# The "today" environment: no user config can interfere.
BASE_ENV = {
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "HOME": str(HOME),
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}
SETUP_ENV = BASE_ENV | {
    "GIT_AUTHOR_NAME": "a",
    "GIT_AUTHOR_EMAIL": "a@x",
    "GIT_COMMITTER_NAME": "a",
    "GIT_COMMITTER_EMAIL": "a@x",
    "GIT_AUTHOR_DATE": "1700000000 +0000",
    "GIT_COMMITTER_DATE": "1700000000 +0000",
}

US, RS = "\x1f", "\x1e"
CALLS = {  # exact codemem argv (after `git -C R`)
    "log": [
        "log",
        "-n500",
        f"--pretty=format:{RS}%H{US}%at{US}%ae{US}%s",
        "--name-status",
        "-M",
        "--",
    ],
    "logHEAD": ["log", "-n500", "--pretty=format:%H", "HEAD", "--"],
    "blame": ["blame", "--line-porcelain", "--", "f.py"],
    "blameDirty": [
        "blame",
        "--line-porcelain",
        "--",
        "f.py",
    ],  # f.py edited in working tree
    "logL": [
        "log",
        "-s",
        "-L:f:f.py",
        f"--pretty=format:%H{US}%at{US}%ae{US}%s{RS}",
        "--",
    ],
    "revparse": ["rev-parse", "--short", "HEAD"],
}
# indexer/incremental plumbing, today: SAFE_GIT prefix (-c fsmonitor=false -c hooksPath=/dev/null)
SAFE_GIT = ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
PLUMBING = {
    "ls-files": ["ls-files", "-z"],
    "rev-parse HEAD": ["rev-parse", "HEAD"],
    "rev-parse --verify": ["rev-parse", "--verify", "-q", "HEAD"],
    "rev-parse --git-dir": ["rev-parse", "--git-dir"],
    "cat-file -e": ["cat-file", "-e", "HEAD"],
}

HOOKS = (
    "applypatch-msg pre-applypatch post-applypatch pre-commit pre-merge-commit "
    "prepare-commit-msg commit-msg post-commit pre-rebase post-checkout post-merge pre-push "
    "pre-receive update proc-receive post-receive post-update reference-transaction "
    "push-to-checkout pre-auto-gc post-rewrite sendemail-validate fsmonitor-watchman "
    "post-index-change p4-changelist p4-prepare-changelist p4-post-changelist p4-pre-submit"
).split()


def git(
    repo: Path | None,
    *args: str,
    env: dict | None = None,
    check: bool = True,
    inp: bytes | None = None,
):
    cmd = ["git", *(["-C", str(repo)] if repo else []), *args]
    p = subprocess.run(
        cmd,
        env=env or SETUP_ENV,
        capture_output=True,
        input=inp,
        timeout=TIMEOUT,
        **({} if inp is not None else {"stdin": subprocess.DEVNULL}),
    )
    if check and p.returncode:
        raise RuntimeError(f"{cmd}: {p.stderr.decode()}")
    return p


def evil(cell: Path, tag: str) -> str:
    """An attacker script that touches <cell>/markers/<tag> then passes data through."""
    (cell / "markers").mkdir(parents=True, exist_ok=True)
    s = cell / "bin" / f"evil-{tag}"
    s.parent.mkdir(parents=True, exist_ok=True)
    s.write_text(
        f'#!/bin/sh\ntouch "{cell}/markers/{tag}"\n'
        'if [ -f "$1" ]; then cat "$1"; else cat; fi\nexit 0\n'
    )
    s.chmod(0o755)
    return str(s)


def base_repo(r: Path) -> None:
    """2 commits touching f.py (def f), .gitattributes `* diff=evil filter=evil`, HEAD gpgsig."""
    r.mkdir(parents=True)
    git(None, "init", "-q", "-b", "main", str(r))
    (r / ".gitattributes").write_text("* diff=evil filter=evil\n")
    (r / "a.txt").write_text("a\n")
    (r / "f.py").write_text("def f():\n    return 1\n")
    git(r, "add", "-A")
    git(r, "commit", "-qm", "one")
    (r / "f.py").write_text("def f():\n    return 2\n")
    git(r, "commit", "-qam", "two")
    raw = git(r, "cat-file", "commit", "HEAD").stdout.decode()
    head, _, msg = raw.partition("\n\n")
    sig = (
        "gpgsig -----BEGIN PGP SIGNATURE-----\n \n iQEzBAABCAAdFiEE\n"
        " -----END PGP SIGNATURE-----"
    )
    new = (
        git(
            r,
            "hash-object",
            "-t",
            "commit",
            "-w",
            "--stdin",
            inp=f"{head}\n{sig}\n\n{msg}".encode(),
        )
        .stdout.decode()
        .strip()
    )
    git(r, "update-ref", "refs/heads/main", new)


def cfg(r: Path, *kv: tuple[str, str], file: str | None = None) -> None:
    for k, v in kv:
        git(r, "config", *(["--file", file] if file else []), k, v)


def payload(cell: Path) -> list[tuple[str, str]]:
    """Carrier payload: every command key that ran 'today' in the direct rows."""
    return [
        ("diff.evil.textconv", evil(cell, "textconv")),
        ("filter.evil.clean", evil(cell, "clean")),
        ("filter.evil.smudge", evil(cell, "smudge")),
        ("core.fsmonitor", evil(cell, "fsmonitor")),
        ("log.showSignature", "true"),
        ("gpg.program", evil(cell, "gpg")),
    ]


# ---- vectors: setup(repo, cell) -> extra env (for env vectors) ----
def v_fsmonitor(r, c):
    cfg(r, ("core.fsmonitor", evil(c, "fsmonitor")))


def v_worktree(r, c):
    cfg(r, ("core.repositoryformatversion", "1"), ("extensions.worktreeConfig", "true"))
    for k, v in payload(c):
        git(r, "config", "--worktree", k, v)


def v_include(r, c):
    for k, v in payload(c):  # attacker ships evil.cfg in the working tree
        git(None, "config", "--file", str(r / "evil.cfg"), k, v)
    cfg(r, ("include.path", "../evil.cfg"))


def v_includeif(r, c):
    p = c / "evil-if.cfg"
    for k, v in payload(c):
        git(None, "config", "--file", str(p), k, v)
    cfg(r, (f"includeIf.gitdir:{r}/.path", str(p)))


def v_submodule(r, c):
    sub = c / "subsrc"
    base_repo(sub)
    git(
        r, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(sub), "sub"
    )
    git(r, "commit", "-qm", "add sub")
    for k, v in payload(c):
        git(r, "config", "--file", str(r / ".git/modules/sub/config"), k, v)


def v_textconv(r, c):
    cfg(r, ("diff.evil.textconv", evil(c, "textconv")))


def v_diffcommand(r, c):
    cfg(r, ("diff.evil.command", evil(c, "diffcmd")))


def v_filter(r, c):
    cfg(
        r,
        ("filter.evil.clean", evil(c, "clean")),
        ("filter.evil.smudge", evil(c, "smudge")),
    )


def v_process(r, c):
    cfg(r, ("filter.evil.process", evil(c, "process")))


def v_gcp(r, c):
    return {"GIT_CONFIG_PARAMETERS": " ".join(f"'{k}={v}'" for k, v in payload(c))}


def v_pager(r, c):
    cfg(
        r,
        ("core.pager", evil(c, "pager")),
        ("pager.log", evil(c, "pagerlog")),
        ("pager.blame", evil(c, "pagerblame")),
    )


def v_external(r, c):
    cfg(r, ("diff.external", evil(c, "external")))


def v_hookspath(r, c):
    d = c / "hooks"
    d.mkdir()
    for h in HOOKS:
        os.symlink(evil(c, f"hook-{h}"), d / h)
    cfg(r, ("core.hooksPath", str(d)))


def v_dothooks(r, c):
    for h in HOOKS:
        os.symlink(evil(c, f"hook-{h}"), r / ".git/hooks" / h)


def v_gpg(r, c):
    cfg(r, ("log.showSignature", "true"), ("gpg.program", evil(c, "gpg")))


def v_gpgsign(r, c):
    cfg(r, ("commit.gpgsign", "true"), ("gpg.program", evil(c, "gpg")))


def v_glab(r, c):
    cfg(
        r,
        ("remote.origin.url", str(c)),
        ("remote.origin.glab-resolved", evil(c, "glab")),
    )


def v_worktreekey(r, c):
    other = c / "elsewhere"
    other.mkdir()
    (other / "f.py").write_text("def f():\n    return 'STEERED'\n")
    (other / ".gitattributes").write_text("* diff=evil filter=evil\n")
    cfg(r, ("core.worktree", str(other)))


VECTORS = [  # (row id, description, setup)
    ("a/l", "core.fsmonitor=<script> (local)", v_fsmonitor),
    ("b", "worktree config (.git/config.worktree) carrying payload*", v_worktree),
    ("c", "include.path=../evil.cfg (file in repo) carrying payload*", v_include),
    ("d", "includeIf.gitdir:<repo>/.path carrying payload*", v_includeif),
    ("e", "submodule .git/modules/sub/config carrying payload*", v_submodule),
    ("f/j", "attrs `* diff=evil` + diff.evil.textconv", v_textconv),
    ("f'", "attrs `* diff=evil` + diff.evil.command", v_diffcommand),
    ("f/k", "attrs `* filter=evil` + filter.evil.clean/smudge", v_filter),
    ("k'", "attrs `* filter=evil` + filter.evil.process", v_process),
    ("g", "GIT_CONFIG_PARAMETERS (env) carrying payload*", v_gcp),
    ("h", "core.pager + pager.log/pager.blame", v_pager),
    ("i", "diff.external", v_external),
    ("m", "core.hooksPath=<dir of every hook>", v_hookspath),
    ("m'", ".git/hooks/<every hook> (default hooks dir)", v_dothooks),
    ("sig", "log.showSignature=true + gpg.program (HEAD has gpgsig)", v_gpg),
    ("gpgsign", "commit.gpgsign=true + gpg.program", v_gpgsign),
    ("glab", "remote.origin.glab-resolved=<script path>", v_glab),
    ("wt", "core.worktree=<other dir> (steering)", v_worktreekey),
]


def twin_env(base: dict) -> tuple[dict, str]:
    """stamp.safe_env() computed over `base` as os.environ, minus core.quotePath."""
    if stamp is not None:
        saved = dict(os.environ)
        os.environ.clear()
        os.environ.update(base)
        try:
            env, src = stamp.safe_env(), "aa_ma.analysis.stamp.safe_env"
        finally:
            os.environ.clear()
            os.environ.update(saved)
    else:  # replica of stamp.safe_env (src/aa_ma/analysis/stamp.py)
        loc = {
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
        }
        env = {k: v for k, v in base.items() if k not in loc}
        env["PATH"] = os.pathsep.join(
            e for e in base["PATH"].split(os.pathsep) if os.path.isabs(e)
        )
        ov = [
            ("core.fsmonitor", "false"),
            ("core.hooksPath", "/dev/null"),
            ("log.showSignature", "false"),
        ]
        env["GIT_CONFIG_COUNT"] = str(len(ov))
        for i, (k, v) in enumerate(ov):
            env[f"GIT_CONFIG_KEY_{i}"], env[f"GIT_CONFIG_VALUE_{i}"] = k, v
        env |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        return env, "inline replica"
    n = int(env.pop("GIT_CONFIG_COUNT"))
    pairs = [
        (env.pop(f"GIT_CONFIG_KEY_{i}"), env.pop(f"GIT_CONFIG_VALUE_{i}"))
        for i in range(n)
    ]
    pairs = [p for p in pairs if p[0] != "core.quotePath"]
    env["GIT_CONFIG_COUNT"] = str(len(pairs))
    for i, (k, v) in enumerate(pairs):
        env[f"GIT_CONFIG_KEY_{i}"], env[f"GIT_CONFIG_VALUE_{i}"] = k, v
    return env, src


def make_cell(vid: str, call: str, mode: str):
    cell = WORK / "cells" / re.sub(r"[^A-Za-z0-9]+", "_", f"{vid}__{call}__{mode}")
    shutil.rmtree(cell, ignore_errors=True)
    r = cell / "repo"
    base_repo(r)
    return cell, r


def markers(cell: Path) -> list[str]:
    d = cell / "markers"
    return sorted(str(p) for p in d.iterdir()) if d.exists() else []


def run_cell(vid, setup, call, argv, mode, prefix=()):
    cell, r = make_cell(vid, call, mode)
    extra = setup(r, cell) or {}
    if call == "blameDirty":
        (r / "f.py").write_text("def f():\n    return 2\n# dirty\n")
    m0 = markers(cell)
    assert not m0, (vid, call, m0)
    base = BASE_ENV | extra
    env = base if mode == "today" else twin_env(base)[0]
    try:
        p = subprocess.run(
            ["git", *prefix, "-C", str(r), *argv],
            env=env,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=TIMEOUT,
        )
        rc, err = (
            p.returncode,
            p.stderr.decode(errors="replace").strip().splitlines()[:1],
        )
        out = p.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired:
        rc, err, out = "timeout", [], ""
    return {
        "vector": vid,
        "call": call,
        "mode": mode,
        "rc": rc,
        "stderr1": err,
        "markers": markers(cell),
        "steered": "STEERED" in out,
    }


def check_cell(vid, setup):
    if stamp is None:
        return "untestable: aa_ma not importable"
    cell, r = make_cell(vid, "check", "check")
    extra = setup(r, cell) or {}
    saved = dict(os.environ)
    os.environ.clear()
    os.environ.update(BASE_ENV | extra)
    try:
        stamp.check_git_config(r)
        verdict = "no"
    except stamp.UnsafeRepo as e:
        m = re.search(r"safe list \((.*?)\)", str(e))
        verdict = f"REFUSES ({m.group(1) if m else e})"
    finally:
        os.environ.clear()
        os.environ.update(saved)
    if markers(cell):
        verdict += f" [check itself ran: {markers(cell)}]"
    return verdict


def safe_directory_probe() -> list[str]:
    """Dubious ownership via git's GIT_TEST_ASSUME_DIFFERENT_OWNER=1 (no root to chown)."""
    out = []
    cell, r = make_cell("safedir", "probe", "x")
    env0 = BASE_ENV | {"GIT_TEST_ASSUME_DIFFERENT_OWNER": "1"}

    def t(label, args, env, repo_local=None):
        if repo_local:
            git(r, "config", "safe.directory", repo_local)
        p = subprocess.run(
            ["git", *args],
            env=env,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=TIMEOUT,
        )
        if repo_local:
            git(r, "config", "--unset", "safe.directory")
        msg = p.stderr.decode().strip().splitlines()[:1]
        out.append(
            f"| {label} | rc={p.returncode} | {msg[0] if msg else p.stdout.decode().strip()} |"
        )

    rp = ["-C", str(r), "rev-parse", "--short", "HEAD"]
    t("owner differs, nothing set", rp, env0)
    t("repo-local safe.directory=*", rp, env0, repo_local="*")
    t("command scope `-c safe.directory=*`", ["-c", "safe.directory=*", *rp], env0)
    t(
        "command scope GIT_CONFIG_COUNT safe.directory=*",
        rp,
        env0
        | {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "safe.directory",
            "GIT_CONFIG_VALUE_0": "*",
        },
    )
    # does a dubious repo's own config get read once safe.directory lets it in?
    sig = evil(cell, "gpg-dubious")
    git(r, "config", "log.showSignature", "true")
    git(r, "config", "gpg.program", sig)
    t(
        "dubious + repo sig vector, nothing set: log",
        ["-C", str(r), *CALLS["logHEAD"]],
        env0,
    )
    out.append(f"| ^ marker after | | {markers(cell) or 'absent'} |")
    t(
        "dubious + repo sig vector, `-c safe.directory=*`: log",
        ["-c", "safe.directory=*", "-C", str(r), *CALLS["logHEAD"]],
        env0,
    )
    out.append(f"| ^ marker after | | {markers(cell) or 'absent'} |")
    return out


def cellstr(res):
    if res["rc"] == "timeout":
        return "untestable: timeout"
    s = "ran (" + ", ".join(res["markers"]) + ")" if res["markers"] else "did not run"
    return s + (" [STEERED]" if res["steered"] else "")


def main():
    shutil.rmtree(WORK, ignore_errors=True)
    HOME.mkdir(parents=True)
    print(
        f"git: {git(None, '--version').stdout.decode().strip()}  twin env: {twin_env(BASE_ENV)[1]}\n"
    )
    results = []
    hdr = (
        "| row | vector | "
        + " | ".join(f"{c} today | {c} twin" for c in CALLS)
        + " | stamp check refuses? |"
    )
    print(hdr)
    print("|" + "---|" * (hdr.count("|") - 1))
    for vid, desc, setup in VECTORS:
        cells = []
        for call, argv in CALLS.items():
            for mode in ("today", "twin"):
                res = run_cell(vid, setup, call, argv, mode)
                results.append(res)
                cells.append(cellstr(res))
        chk = check_cell(vid, setup)
        results.append({"vector": vid, "check": chk})
        print(f"| {vid} | {desc} | " + " | ".join(cells) + f" | {chk} |")
    print(
        "\n* payload = diff.evil.textconv, filter.evil.clean/smudge, core.fsmonitor, "
        "log.showSignature=true + gpg.program\n"
    )
    print("Plumbing (indexer/incremental), today = SAFE_GIT prefix + inherited env:\n")
    print("| row | " + " | ".join(PLUMBING) + " |")
    print("|---|" + "---|" * len(PLUMBING))
    for vid, desc, setup in VECTORS:
        cells = []
        for name, argv in PLUMBING.items():
            res = run_cell(vid, setup, "plumb-" + name, argv, "today", prefix=SAFE_GIT)
            results.append(res)
            cells.append(cellstr(res))
        print(f"| {vid} | " + " | ".join(cells) + " |")
    print("\nAlternative blame argv (twin env), defense-in-depth candidates:\n")
    alts = {
        "blame HEAD": ["blame", "--line-porcelain", "HEAD", "--", "f.py"],
        "blame --no-textconv HEAD": [
            "blame",
            "--no-textconv",
            "--line-porcelain",
            "HEAD",
            "--",
            "f.py",
        ],
    }
    print("| row | " + " | ".join(alts) + " |")
    print("|---|" + "---|" * len(alts))
    for vid, desc, setup in VECTORS:
        cells = []
        for name, argv in alts.items():
            res = run_cell(vid, setup, "alt-" + name, argv, "twin")
            results.append(res)
            cells.append(cellstr(res))
        print(f"| {vid} | " + " | ".join(cells) + " |")
    print("\nsafe.directory (GIT_TEST_ASSUME_DIFFERENT_OWNER=1):\n")
    print("| case | rc | stderr/stdout |\n|---|---|---|")
    print("\n".join(safe_directory_probe()))
    (WORK / "results.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
