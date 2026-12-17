"""codemem.safety and its aa_ma twin (render.graph) must refuse exactly the same dirs.

aa_ma never imports codemem (ADR-0014), so the §13 diagram fence carries its own
copy of the rule. A test may import both: this one pins them together, so a rule
added to one and not the other fails here (M15 §6.8 re-run 2).
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from codemem import safety as cm_safety
from codemem.safety import UnsafeDbPath, check_db_path
from codemem.storage import db

from aa_ma.analysis import stamp as aa_stamp
from aa_ma.render.graph import _unsafe_reason


def _built(d: Path) -> Path:
    d.mkdir(parents=True)
    db.connect(d / "index.db").close()  # created by codemem → stamped
    return d


def _graph_at(d: Path):
    """open_graph on the index in ``d``: since M16 that dir is chosen by CODEMEM_DB."""
    from aa_ma.render.graph import open_graph

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("CODEMEM_DB", str(d / "index.db"))
        return open_graph(d.parent)


def _case(name: str, tmp: Path) -> Path:
    d = tmp / "r" / ".codemem"
    victim = tmp / "victim"
    victim.write_text("x\n")
    if name == "absent":
        return d
    if name == "built here":
        return _built(d)
    if name == "dir is a link":
        (tmp / "elsewhere").mkdir()
        d.parent.mkdir(parents=True)
        d.symlink_to(tmp / "elsewhere")
        return d
    if name == "holds a link":
        _built(d)
        (d / "anything").symlink_to(victim)
        return d
    if name == "regular file":
        d.parent.mkdir(parents=True)
        d.write_text("not a dir\n")
        return d
    raise AssertionError(name)


@pytest.mark.parametrize(
    "name", ["absent", "built here", "dir is a link", "holds a link", "regular file"]
)
def test_twin_refuses_iff_codemem_refuses(tmp_path, name):
    d = _case(name, tmp_path)
    try:
        check_db_path(d / "index.db")
        codemem_refuses = False
    except UnsafeDbPath:
        codemem_refuses = True
    assert (_unsafe_reason(d) is not None) == codemem_refuses, name


def test_twin_trust_matches_codemem_trust(tmp_path):
    """Built here → both read it; plain sqlite → both refuse."""

    here = _built(tmp_path / "a" / ".codemem")
    db.connect(here / "index.db", read_only=True).close()
    assert "not built" not in (_graph_at(here).reason or "")

    foreign = tmp_path / "c" / ".codemem"
    foreign.mkdir(parents=True)
    (foreign / "index.db").write_bytes(
        (here / "index.db").read_bytes()
    )  # another dir's stamp
    with pytest.raises(db.UntrustedIndex):
        db.connect(foreign / "index.db", read_only=True)
    assert "not built" in _graph_at(foreign).reason

    plain = tmp_path / "b" / ".codemem"
    plain.mkdir(parents=True)
    sqlite3.connect(plain / "index.db").close()
    with pytest.raises(db.UntrustedIndex):
        db.connect(plain / "index.db", read_only=True)
    assert "codemem build" in _graph_at(plain).reason


def test_twins_agree_a_non_ascii_stamp_is_untrusted(tmp_path):

    d = _built(tmp_path / "n" / ".codemem")
    conn = sqlite3.connect(d / "index.db")
    conn.execute("UPDATE meta SET value = 'é' WHERE key = 'trust_nonce'")
    conn.commit()
    conn.close()
    assert db.index_trusted(d / "index.db") is False
    assert "not built" in _graph_at(d).reason


def test_twins_name_a_broken_trust_store_not_a_hostile_index(tmp_path, monkeypatch):
    """SECURITY.md: a trust-store fault is reported as such, never as 'not built here'.

    The store is broken by pointing XDG_STATE_HOME at a file (chmod 0 does not stop root).
    """
    from codemem.safety import TrustStoreError

    d = _built(tmp_path / "s" / ".codemem")
    blocker = tmp_path / "state-is-a-file"
    blocker.write_text("x\n")
    monkeypatch.setenv("XDG_STATE_HOME", str(blocker))
    with pytest.raises(TrustStoreError):
        db.connect(d / "index.db", read_only=True)
    reason = _graph_at(d).reason
    assert "trust store" in reason and "not built" not in reason


@pytest.mark.parametrize("fault", ["non-utf8 record", "shared trust dir"])
def test_twins_agree_on_store_faults(tmp_path, fault):
    import os

    from codemem.safety import TrustStoreError, trust_record

    d = _built(tmp_path / "f" / ".codemem")
    rec = trust_record(d)
    if fault == "non-utf8 record":
        rec.write_bytes(b"\xff\xfe")
    else:
        os.chmod(rec.parent, 0o777)  # noqa: S103  # why: plants the unsafe mode the code must refuse
    try:
        with pytest.raises(TrustStoreError):
            db.connect(d / "index.db", read_only=True)
        reason = _graph_at(d).reason
    finally:
        os.chmod(rec.parent, 0o700)
    assert "trust store" in reason and "not built" not in reason


# --- the index location (M16): codemem, aa_ma.render.graph and the shell agree ---

_FORGE = Path(__file__).resolve().parents[2]


def _shell_dir(root: Path, env: dict[str, str]) -> str:
    import subprocess

    r = subprocess.run(
        [
            "bash",
            "-c",
            '. "$1/claude-code/hooks/lib/aa-ma-parse.sh"; aa_ma_codemem_dir "$2"',
            "_",
            str(_FORGE),
            str(root),
        ],
        capture_output=True,
        text=True,
        env=env,
        cwd=root,
        check=False,
    )
    assert r.returncode == 0, r.stderr
    return r.stdout


@pytest.mark.parametrize(
    "case",
    [
        "plain",
        "with spaces",
        "symlinked root",
        "CODEMEM_DB",
        "CODEMEM_DB at /",
        "CODEMEM_DB trailing slash",
        "relative XDG",
        "XDG trailing slash",
    ],
)
def test_every_twin_resolves_the_same_index_dir(tmp_path, monkeypatch, case):
    import os

    from codemem.paths import resolve_db_path

    from aa_ma.render.graph import _resolve_db_path

    real = tmp_path / ("my repo" if case == "with spaces" else "repo")
    real.mkdir()
    root = real
    if case == "symlinked root":
        root = tmp_path / "link"
        root.symlink_to(real)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    xdg = {"relative XDG": "rel", "XDG trailing slash": f"{tmp_path / 'cache'}/"}
    monkeypatch.setenv("XDG_CACHE_HOME", xdg.get(case, str(tmp_path / "cache")))
    monkeypatch.delenv("CODEMEM_DB", raising=False)
    if case == "CODEMEM_DB":
        monkeypatch.setenv("CODEMEM_DB", str(tmp_path / "explicit" / "index.db"))
    if case == "CODEMEM_DB trailing slash":
        monkeypatch.setenv("CODEMEM_DB", f"{tmp_path / 'explicit'}/")
    if case == "CODEMEM_DB at /":
        monkeypatch.setenv("CODEMEM_DB", "/index.db")  # never opened: names only
    monkeypatch.chdir(root)

    py = resolve_db_path(root).parent
    assert _resolve_db_path(root).parent == py
    assert _shell_dir(root, dict(os.environ)) == str(py)
    if not case.startswith("CODEMEM_DB"):
        assert py.parent.name == "codemem" and real not in py.parents


# --- git-config twin (p1 M3.3): codemem.safety.check_git_config vs aa_ma stamp --------------
# codemem cannot import aa_ma, so it carries stamp's rule. Both must refuse exactly the same
# repos and name the same key classes (never a value).


_ISOLATED = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}


def _g(repo: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | _ISOLATED
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def _repo(path: Path) -> Path:
    path.mkdir(parents=True)
    _g(path, "init", "-q", "-b", "main")
    (path / "a.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    _g(path, "add", "a.py")
    _g(path, "commit", "-q", "-m", "init")
    return path


def _outcome(check, repo: Path) -> tuple[bool, frozenset[str]]:
    try:
        check(repo)
    except (aa_stamp.UnsafeRepo, cm_safety.UnsafeRepo) as e:
        return True, frozenset(e.key_classes)
    return False, frozenset()


CFG_VALUE = "cfg-value-never-shown"
CONFIG_CASES = [
    # refused by both
    ("filter.lfs.clean", CFG_VALUE),
    ("filter.x.process", CFG_VALUE),
    ("diff.x.textconv", CFG_VALUE),
    ("diff.x.command", CFG_VALUE),
    ("diff.external", CFG_VALUE),
    ("include.path", CFG_VALUE),
    ("includeIf.gitdir:/x.path", CFG_VALUE),
    ("core.sshCommand", CFG_VALUE),
    ("core.pager", CFG_VALUE),
    ("gpg.program", CFG_VALUE),
    ("core.worktree", "/elsewhere"),
    ("remote.a.url.b.uploadpack", CFG_VALUE),
    ("url.https://x/.insteadOf", CFG_VALUE),
    ("some.unknownkey", CFG_VALUE),
    # accepted by both (overridden at command scope, or inert)
    ("core.fsmonitor", CFG_VALUE),
    ("core.hooksPath", "/elsewhere"),
    ("log.showSignature", "true"),
    ("commit.gpgsign", "true"),
    ("remote.origin.glab-resolved", "base"),
    ("remote.origin.url", "https://example.invalid/r.git"),
    ("user.email", "s@example.invalid"),
]


@pytest.mark.parametrize("key,value", CONFIG_CASES)
def test_git_config_twin_matches_stamp(tmp_path: Path, key: str, value: str) -> None:
    repo = _repo(tmp_path / "r")
    _g(repo, "config", key, value)
    assert _outcome(cm_safety.check_git_config, repo) == _outcome(
        aa_stamp.check_git_config, repo
    )


# Inert keys (no git call codemem or stamp makes runs anything for them): each was probed with a
# fake binary on PATH that never ran (commit.gpgsign: tests/codemem/test_owners.py).
INERT_KEYS = [("commit.gpgsign", "true")]


@pytest.mark.parametrize("key,value", INERT_KEYS)
def test_inert_keys_are_accepted_by_both_twins(
    tmp_path: Path, key: str, value: str
) -> None:
    repo = _repo(tmp_path / "r")
    _g(repo, "config", key, value)
    assert _outcome(cm_safety.check_git_config, repo) == (False, frozenset())
    assert _outcome(aa_stamp.check_git_config, repo) == (False, frozenset())


def test_git_config_twin_matches_stamp_for_worktree_and_submodule_config(
    tmp_path: Path,
) -> None:
    repo = _repo(tmp_path / "r")
    _g(repo, "config", "extensions.worktreeConfig", "true")
    _g(repo, "config", "--worktree", "diff.x.textconv", CFG_VALUE)
    mods = repo / ".git" / "modules" / "sub"
    mods.mkdir(parents=True)
    (mods / "config").write_text(
        f'[core]\n\tworktree = ../../../sub\n[filter "x"]\n\tclean = {CFG_VALUE}\n',
        encoding="utf-8",
    )
    cm, st = (
        _outcome(cm_safety.check_git_config, repo),
        _outcome(aa_stamp.check_git_config, repo),
    )
    assert cm == st
    assert cm[0] and {"diff.*.textconv", "filter.*.clean"} <= cm[1]


def test_refusal_never_contains_a_config_value(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "r")
    _g(repo, "config", "filter.x.clean", CFG_VALUE)
    with pytest.raises(cm_safety.UnsafeRepo) as e:
        cm_safety.check_git_config(repo)
    assert CFG_VALUE not in str(e.value)
    assert e.value.key_classes == ["filter.*.clean"]


def test_attacker_git_file_naming_another_repo_is_refused_by_both(
    tmp_path: Path,
) -> None:
    victim = _repo(tmp_path / "victim")
    evil = tmp_path / "evil"
    evil.mkdir()
    (evil / ".git").write_text(f"gitdir: {victim / '.git'}\n", encoding="utf-8")
    assert _outcome(cm_safety.check_git_config, evil)[0]
    assert _outcome(aa_stamp.check_git_config, evil)[0]


def test_attacker_commondir_is_refused_by_both(tmp_path: Path) -> None:
    victim = _repo(tmp_path / "victim")
    repo = _repo(tmp_path / "r")
    (repo / ".git" / "commondir").write_text(
        str(victim / ".git") + "\n", encoding="utf-8"
    )
    assert _outcome(cm_safety.check_git_config, repo)[0]
    assert _outcome(aa_stamp.check_git_config, repo)[0]


def test_a_real_linked_worktree_is_accepted_by_both(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "r")
    _g(repo, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", "wt")
    assert _outcome(cm_safety.check_git_config, tmp_path / "wt") == (False, frozenset())
    assert _outcome(aa_stamp.check_git_config, tmp_path / "wt") == (False, frozenset())


def test_a_subdirectory_is_checked_as_its_toplevel(tmp_path: Path) -> None:
    """Codemem may be handed a subdirectory; it normalises to the toplevel first (stamp is
    always handed the toplevel).
    """
    repo = _repo(tmp_path / "r")
    (repo / "pkg").mkdir()
    assert _outcome(cm_safety.check_git_config, repo / "pkg") == (False, frozenset())
    _g(repo, "config", "gpg.program", CFG_VALUE)
    assert _outcome(cm_safety.check_git_config, repo / "pkg") == _outcome(
        aa_stamp.check_git_config, repo
    )


def test_inherited_git_dir_is_scrubbed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _repo(tmp_path / "r")
    evil = _repo(tmp_path / "evil")
    _g(evil, "config", "gpg.program", CFG_VALUE)
    monkeypatch.setenv("GIT_DIR", str(evil / ".git"))
    monkeypatch.setenv("GIT_CONFIG_PARAMETERS", "'core.fsmonitor=x'")
    assert _outcome(cm_safety.check_git_config, repo) == (False, frozenset())


def test_safe_git_env_matches_stamp_less_quotepath(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PATH", f"relative/bin{os.pathsep}/usr/bin{os.pathsep}.")
    monkeypatch.setenv("GIT_DIR", "/elsewhere/.git")
    env = cm_safety.safe_git_env()
    assert env["PATH"] == "/usr/bin"
    assert "GIT_DIR" not in env
    assert env["GIT_CONFIG_GLOBAL"] == os.devnull and env["GIT_CONFIG_NOSYSTEM"] == "1"
    pairs = {
        (env[f"GIT_CONFIG_KEY_{i}"], env[f"GIT_CONFIG_VALUE_{i}"])
        for i in range(int(env["GIT_CONFIG_COUNT"]))
    }
    assert pairs == set(cm_safety.GIT_OVERRIDES)
    assert set(cm_safety.GIT_OVERRIDES) == {
        kv for kv in aa_stamp.GIT_OVERRIDES if kv[0] != "core.quotePath"
    }
    assert cm_safety.GIT_LOCATION == aa_stamp.GIT_LOCATION


# --- §6.8 M3 round 1 RED -----------------------------------------------------------------------


def test_a_core_worktree_steered_at_a_clean_ancestor_is_still_refused(
    tmp_path: Path,
) -> None:
    """§6.8 M3 security W1: the toplevel is only for containment; the config read is the given
    repo's own (what GitMiner runs `git -C` on), so a clean ancestor cannot launder it.
    """
    parent = _repo(tmp_path / "P")
    hostile = parent / "h"
    hostile.mkdir()
    _g(hostile, "init", "-q", "-b", "main")
    _g(hostile, "config", "core.worktree", "../..")
    _g(hostile, "config", "diff.evil.textconv", CFG_VALUE)
    refused, classes = _outcome(cm_safety.check_git_config, hostile)
    assert refused
    assert {"core.worktree", "diff.*.textconv"} <= classes


def test_a_non_regular_submodule_config_is_refused_and_stdin_is_never_read(
    tmp_path: Path,
) -> None:
    """§6.8 M3 security W2: a module config linked to /dev/stdin must not consume the caller's
    stdin (the MCP stdio stream); the check refuses it and never hands git our stdin.
    """
    repo = _repo(tmp_path / "r")
    mods = repo / ".git" / "modules" / "x"
    mods.mkdir(parents=True)
    (mods / "config").symlink_to("/dev/stdin")
    script = (
        "import sys; from pathlib import Path; from codemem import safety as s\n"
        "try:\n    s.check_git_config(Path(sys.argv[1])); print('ACCEPTED')\n"
        "except s.UnsafeRepo as e:\n    print('REFUSED', e.key_classes)\n"
        "print('LEFT:' + sys.stdin.read())\n"
    )
    r = subprocess.run(
        [sys.executable, "-I", "-c", script, str(repo)],
        input="PAYLOAD-LINE\n",
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    assert "REFUSED" in r.stdout
    assert "LEFT:PAYLOAD-LINE" in r.stdout


def test_a_plain_directory_is_not_an_unsafe_repo(tmp_path: Path) -> None:
    """§6.8 M3 code W2: codemem indexes non-git projects; no repo means no repo config to run."""
    plain = tmp_path / "plain"
    plain.mkdir()
    cm_safety.check_git_config(plain)


def test_an_inherited_git_config_does_not_blind_the_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """§6.8 M3 security INFO: GIT_CONFIG redirects `git config --list`; it is scrubbed."""
    repo = _repo(tmp_path / "r")
    _g(repo, "config", "diff.evil.textconv", CFG_VALUE)
    empty = tmp_path / "empty.cfg"
    empty.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG", str(empty))
    assert _outcome(cm_safety.check_git_config, repo)[0]
    assert _outcome(aa_stamp.check_git_config, repo)[0]


def test_every_twinned_fact_equals_stamps() -> None:
    """§6.8 M3 code W1 / future-proofing W: pin the duplicated facts structurally, not by sample."""
    assert cm_safety.SAFE_GIT_CONFIG.pattern == aa_stamp.SAFE_GIT_CONFIG.pattern
    assert cm_safety._TARGET_SCOPES == aa_stamp.TARGET_SCOPES
    assert cm_safety._SUBMODULE_KEYS == aa_stamp.SUBMODULE_KEYS
    assert cm_safety._ISOLATED_CONFIG == aa_stamp.ISOLATED_CONFIG
    assert cm_safety._BACKREF_MAX_BYTES == aa_stamp.BACKREF_MAX_BYTES
    assert cm_safety.GIT_LOCATION == aa_stamp.GIT_LOCATION
    assert "GIT_CONFIG" in cm_safety.GIT_LOCATION
    # codemem omits core.quotePath from its overrides; it must still be allowlisted, so both
    # twins accept and refuse the same repos.
    for key in aa_stamp.OVERRIDDEN_KEYS - cm_safety.OVERRIDDEN_KEYS:
        assert cm_safety.SAFE_GIT_CONFIG.fullmatch(key), key


# --- §6.8 M3 round 2 RED -----------------------------------------------------------------------

_STDIN_PROBE = """
import sys
from pathlib import Path
repo = Path(sys.argv[1])
from codemem import safety, incremental, indexer, gitutil
from codemem.analysis.git_mining import GitMiner
from codemem.draw import views
from aa_ma import gitutil as aa_gitutil
from aa_ma.analysis import stamp
sidecars = Path(sys.argv[2])
for name, call in [
    ("codemem.indexer.sidecars", lambda: indexer._write_build_sidecars(repo, sidecars, "sig")),
    ("codemem.views", lambda: views._head_sha(repo)),
    ("codemem.GitMiner._git", lambda: GitMiner(repo_root=repo)._git(["rev-parse", "HEAD"], check=False)),
    ("aa_ma.gitutil", lambda: aa_gitutil.git(["rev-parse", "HEAD"], repo)),
    ("codemem.check", lambda: safety.check_git_config(repo)),
    ("codemem.incremental", lambda: incremental._git(repo, "rev-parse", "HEAD")),
    ("codemem.indexer", lambda: indexer._ls_files(repo)),
    ("codemem.gitutil", lambda: gitutil.git(["rev-parse", "HEAD"], repo)),
    ("stamp.run_git", lambda: stamp.run_git(repo, "rev-parse", "HEAD")),
]:
    try:
        call()
    except Exception as exc:
        print(name, "raised", type(exc).__name__)
print("LEFT:" + sys.stdin.read())
"""


def test_no_codemem_or_stamp_git_call_reads_our_stdin(tmp_path: Path) -> None:
    """§6.8 M3 r2: `.git/config -> /dev/stdin` makes git read its config from our stdin; every
    git call (check, freshness, indexer, gitutil, stamp) must hand git /dev/null instead.
    """
    repo = _repo(tmp_path / "r")
    cfg = repo / ".git" / "config"
    cfg.unlink()
    cfg.symlink_to("/dev/stdin")
    r = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            _STDIN_PROBE,
            str(repo),
            str(tmp_path / "sidecars"),
        ],
        input="PAYLOAD-LINE\n",
        capture_output=True,
        text=True,
        check=True,
        timeout=120,
    )
    assert "LEFT:PAYLOAD-LINE" in r.stdout, r.stdout + r.stderr


@pytest.mark.parametrize(
    "shape",
    ["link-to-stdin", "fifo", "symlinked-dir", "modules-is-symlink", "unreadable-dir"],
)
def test_both_twins_refuse_a_non_regular_submodule_config(
    tmp_path: Path, shape: str
) -> None:
    """§6.8 M3 r2: stamp carries codemem's module-config refusal (twin parity)."""
    repo = _repo(tmp_path / "r")
    mods = repo / ".git" / "modules"
    if shape == "unreadable-dir":
        if os.geteuid() == 0:
            pytest.skip("root reads any dir")
        (mods / "x").mkdir(parents=True)
        (mods / "x").chmod(0)
    elif shape == "modules-is-symlink":
        outside = tmp_path / "outside-mods" / "x"
        outside.mkdir(parents=True)
        (outside / "config").write_text("[core]\n\tbare = false\n", encoding="utf-8")
        mods.symlink_to(outside.parent)
    elif shape == "symlinked-dir":
        outside = tmp_path / "outside" / "x"
        outside.mkdir(parents=True)
        (outside / "config").write_text(
            f'[diff "x"]\n\ttextconv = {CFG_VALUE}\n', encoding="utf-8"
        )
        mods.mkdir(parents=True)
        (mods / "a").symlink_to(outside.parent)
    else:
        (mods / "x").mkdir(parents=True)
        if shape == "fifo":
            os.mkfifo(mods / "x" / "config")
        else:
            (mods / "x" / "config").symlink_to("/dev/stdin")
    try:
        cm, st = (
            _outcome(cm_safety.check_git_config, repo),
            _outcome(aa_stamp.check_git_config, repo),
        )
    finally:
        if shape == "unreadable-dir":
            (mods / "x").chmod(0o755)  # so tmp_path cleanup can remove it
    assert cm[0] and st[0]
    assert cm == st


def test_twinned_allowlist_flags_match() -> None:
    assert cm_safety.SAFE_GIT_CONFIG.flags == aa_stamp.SAFE_GIT_CONFIG.flags


def test_twinned_module_walk_is_the_same_code() -> None:
    """§6.8 M3 r3: the helper is twinned verbatim; pin it structurally, not by sample."""
    import ast
    import inspect
    import textwrap

    def tree(fn) -> str:
        return ast.dump(ast.parse(textwrap.dedent(inspect.getsource(fn))))

    assert tree(cm_safety._module_configs) == tree(aa_stamp._module_configs)
