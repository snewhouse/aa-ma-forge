# p1-untrusted-repo-hardening M3.1: git command-execution vectors against codemem's git-history calls

Date: 2026-12-07
git: `git version 2.53.0` (WSL2 Ubuntu)
Task: AA-MA `p1-untrusted-repo-hardening`, Milestone 3, Sub-step 3.1 (Prototype-Required: YES)

## Method

- **Prototype:** `git_vectors.py` (stdlib only; it imports `aa_ma.analysis.stamp` when that is importable). It was written and run in a scratch directory and belongs on the throwaway branch `prototype/codemem-git-vectors`. Re-run it with
  `uv run --project <aa-ma-forge> python -I git_vectors.py` (real `stamp.safe_env` and `stamp.check_git_config`), or `python3 -I git_vectors.py` (inline `safe_env` replica, no check column). Both runs gave identical call cells. It runs in about 9 s and prints every table below. `PROTO_WORK` sets the scratch root.
- **One fresh repo per cell.** Each (vector, call, mode) cell gets its own scratch repo. The base repo has two commits that edit `f.py` (`def f():`), a committed `.gitattributes` `* diff=evil filter=evil` (so a driver chosen by an attribute is reachable, but it exists only where the vector defines it), and a HEAD commit with a `gpgsig` header made with `git hash-object -t commit -w`. Hostile config was never applied inside the aa-ma-forge repo.
- **Markers.** Every attacker command is a separate absolute-path script, `touch <cell>/markers/<tag>; cat`, one per config key. A cell reads **ran (marker)** only if that marker file exists after the git call returned. It reads **did not run** if the `markers/` dir was still empty. Paths are abbreviated: `C/` = `<scratch>/proto/work/cells/`.
- **Calls** (exact codemem argv, `git -C <repo>`, `shell=False`, stdout/stderr are pipes, not a tty):
  - `log` = `log -n500 --pretty=format:%x1e%H%x1f%at%x1f%ae%x1f%s --name-status -M --` (git_mining.py:223-235)
  - `logHEAD` = `log -n500 --pretty=format:%H HEAD --` (git_mining.py:205)
  - `blame` = `blame --line-porcelain -- f.py` on a clean tree; `blameDirty` = the same after an uncommitted edit to `f.py` (git_mining.py:255)
  - `logL` = `log -s -L:f:f.py --pretty=format:%H%x1f%at%x1f%ae%x1f%s%x1e --` (mcp_tools/__init__.py:1274)
  - `revparse` = `rev-parse --short HEAD` (draw/views.py:279)
- **"today" env** = only `PATH=/usr/local/bin:/usr/bin:/bin`, `HOME=<scratch home>`, `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`. codemem inherits its env; this keeps Ste's own config out of the result. Vector g adds `GIT_CONFIG_PARAMETERS` to this env.
- **"twin" env** = `stamp.safe_env()` computed over the today env, without `core.quotePath`. It scrubs the `GIT_LOCATION` vars, including `GIT_CONFIG_PARAMETERS`, keeps only absolute `PATH` entries, applies `ISOLATED_CONFIG`, and sets `core.fsmonitor=false`, `core.hooksPath=/dev/null` and `log.showSignature=false` at command scope through `GIT_CONFIG_COUNT`. Twin cells run **without** `check_git_config`, which shows what the env stops on its own.
- **Check column** = `stamp.check_git_config(repo)` run in-process on a separate copy of the vector repo. It shows `REFUSES (<key classes from UnsafeRepo>)` or `no`. No check run created a marker.
- **payload\*** (carrier rows b, c, d, e, g) = `diff.evil.textconv`, `filter.evil.clean`/`smudge`, `core.fsmonitor`, `log.showSignature=true` + `gpg.program`. That is every key that ran today in the direct rows, each with its own marker tag, so a carrier row shows which key fired.
- **Dubious ownership:** chown needs root, which was not available. Instead git's built-in `GIT_TEST_ASSUME_DIFFERENT_OWNER=1` (present in the 2.53.0 binary) makes git treat the repo as owned by someone else, and the effect of `safe.directory` was measured on that.

## The matrix

| row | vector | log today | log twin | logHEAD today | logHEAD twin | blame today | blame twin | blameDirty today | blameDirty twin | logL today | logL twin | revparse today | revparse twin | stamp check refuses? (key classes) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a/l | core.fsmonitor=<script> (local) | did not run | did not run | did not run | did not run | ran (`C/a_l_blame_today/markers/fsmonitor`) | did not run | ran (`C/a_l_blameDirty_today/markers/fsmonitor`) | did not run | did not run | did not run | did not run | did not run | REFUSES (core.fsmonitor) |
| b | worktree config (.git/config.worktree) carrying payload* | ran (`C/b_log_today/markers/gpg`) | did not run | ran (`C/b_logHEAD_today/markers/gpg`) | did not run | ran (`C/b_blame_today/markers/{clean,fsmonitor,smudge,textconv}`) | ran (`C/b_blame_twin/markers/{clean,smudge,textconv}`) | ran (`C/b_blameDirty_today/markers/{clean,fsmonitor,smudge,textconv}`) | ran (`C/b_blameDirty_twin/markers/{clean,smudge,textconv}`) | ran (`C/b_logL_today/markers/gpg`) | did not run | did not run | did not run | REFUSES (core.fsmonitor, diff.*.textconv, filter.*.clean, filter.*.smudge, gpg.program, log.showsignature) |
| c | include.path=../evil.cfg (file in repo) carrying payload* | ran (`C/c_log_today/markers/gpg`) | did not run | ran (`C/c_logHEAD_today/markers/gpg`) | did not run | ran (`C/c_blame_today/markers/{clean,fsmonitor,smudge,textconv}`) | ran (`C/c_blame_twin/markers/{clean,smudge,textconv}`) | ran (`C/c_blameDirty_today/markers/{clean,fsmonitor,smudge,textconv}`) | ran (`C/c_blameDirty_twin/markers/{clean,smudge,textconv}`) | ran (`C/c_logL_today/markers/gpg`) | did not run | did not run | did not run | REFUSES (core.fsmonitor, diff.*.textconv, filter.*.clean, filter.*.smudge, gpg.program, include.path, log.showsignature) |
| d | includeIf.gitdir:<repo>/.path carrying payload* | ran (`C/d_log_today/markers/gpg`) | did not run | ran (`C/d_logHEAD_today/markers/gpg`) | did not run | ran (`C/d_blame_today/markers/{clean,fsmonitor,smudge,textconv}`) | ran (`C/d_blame_twin/markers/{clean,smudge,textconv}`) | ran (`C/d_blameDirty_today/markers/{clean,fsmonitor,smudge,textconv}`) | ran (`C/d_blameDirty_twin/markers/{clean,smudge,textconv}`) | ran (`C/d_logL_today/markers/gpg`) | did not run | did not run | did not run | REFUSES (core.fsmonitor, diff.*.textconv, filter.*.clean, filter.*.smudge, gpg.program, includeif.*.path, log.showsignature) |
| e | submodule .git/modules/sub/config carrying payload* | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | REFUSES (core.fsmonitor, diff.*.textconv, filter.*.clean, filter.*.smudge, gpg.program, log.showsignature) |
| f/j | attrs `* diff=evil` + diff.evil.textconv | did not run | did not run | did not run | did not run | ran (`C/f_j_blame_today/markers/textconv`) | ran (`C/f_j_blame_twin/markers/textconv`) | ran (`C/f_j_blameDirty_today/markers/textconv`) | ran (`C/f_j_blameDirty_twin/markers/textconv`) | did not run | did not run | did not run | did not run | REFUSES (diff.*.textconv) |
| f' | attrs `* diff=evil` + diff.evil.command | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | REFUSES (diff.*.command) |
| f/k | attrs `* filter=evil` + filter.evil.clean/smudge | did not run | did not run | did not run | did not run | ran (`C/f_k_blame_today/markers/clean`) | ran (`C/f_k_blame_twin/markers/clean`) | ran (`C/f_k_blameDirty_today/markers/clean`) | ran (`C/f_k_blameDirty_twin/markers/clean`) | did not run | did not run | did not run | did not run | REFUSES (filter.*.clean, filter.*.smudge) |
| k' | attrs `* filter=evil` + filter.evil.process | did not run | did not run | did not run | did not run | ran (`C/k_blame_today/markers/process`) | ran (`C/k_blame_twin/markers/process`) | ran (`C/k_blameDirty_today/markers/process`) | ran (`C/k_blameDirty_twin/markers/process`) | did not run | did not run | did not run | did not run | REFUSES (filter.*.process) |
| g | GIT_CONFIG_PARAMETERS (env) carrying payload* | ran (`C/g_log_today/markers/gpg`) | did not run | ran (`C/g_logHEAD_today/markers/gpg`) | did not run | ran (`C/g_blame_today/markers/{clean,fsmonitor,smudge,textconv}`) | did not run | ran (`C/g_blameDirty_today/markers/{clean,fsmonitor,smudge,textconv}`) | did not run | ran (`C/g_logL_today/markers/gpg`) | did not run | did not run | did not run | no |
| h | core.pager + pager.log/pager.blame | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | REFUSES (core.pager, pager.blame, pager.log) |
| i | diff.external | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | REFUSES (diff.external) |
| m | core.hooksPath=<dir of every hook> | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | REFUSES (core.hookspath) |
| m' | .git/hooks/<every hook> (default hooks dir) | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | no |
| sig | log.showSignature=true + gpg.program (HEAD has gpgsig) | ran (`C/sig_log_today/markers/gpg`) | did not run | ran (`C/sig_logHEAD_today/markers/gpg`) | did not run | did not run | did not run | did not run | did not run | ran (`C/sig_logL_today/markers/gpg`) | did not run | did not run | did not run | REFUSES (gpg.program, log.showsignature) |
| gpgsign | commit.gpgsign=true + gpg.program | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | REFUSES (commit.gpgsign, gpg.program) |
| glab | remote.origin.glab-resolved=<script path> | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | did not run | REFUSES (remote.*.glab-resolved) |
| wt | core.worktree=<other dir> (steering) | did not run | did not run | did not run | did not run | did not run STEERED | did not run STEERED | did not run STEERED | did not run STEERED | did not run | did not run | did not run | did not run | REFUSES (core.worktree) |

\* payload = `diff.evil.textconv`, `filter.evil.clean`, `filter.evil.smudge`, `core.fsmonitor`, `log.showSignature=true` + `gpg.program`.
`STEERED` = blame output carried content (`return 'STEERED'`) from the directory that `core.worktree` names, not from the repo.

How to read the matrix:
- **Without a revision, `blame` reads the working tree even when the tree is clean.** That is why `blame` and `blameDirty` give the same result in every row: fsmonitor, the clean filter and `filter.*.process` all run on a clean checkout. `smudge` ran only when `textconv` was also configured (carrier rows). In row f/k (filter only), only `clean` ran.
- `log`, `logHEAD` and `logL` run only `gpg.program`, through `log.showSignature`. `revparse` ran nothing in any row.
- **No call ran these:** `core.pager`/`pager.*` (stdout is not a tty), `diff.external` and `diff.*.command` (no patch output), and the hooks in `core.hooksPath` or `.git/hooks` (read-only calls fire no hook).

### Plumbing: indexer/incremental (today = `SAFE_GIT` prefix `-c core.fsmonitor=false -c core.hooksPath=/dev/null`, inherited env)

All 18 vectors × `ls-files -z`, `rev-parse HEAD`, `rev-parse --verify -q HEAD`, `rev-parse --git-dir`, `cat-file -e HEAD` = 90 cells, **all `did not run`**. That includes the env vector g, which these calls do not scrub.

### Alternative blame argv, twin env (defense-in-depth candidate, not in the plan)

| argv | ran under twin |
|---|---|
| `blame --line-porcelain HEAD -- f.py` | b, c, d (`smudge`, `textconv`) and f/j (`textconv`); for example `C/f_j_alt_blame_HEAD_twin/markers/textconv` |
| `blame --no-textconv --line-porcelain HEAD -- f.py` | **none of the 18 rows** |

### safe.directory (dubious ownership simulated with `GIT_TEST_ASSUME_DIFFERENT_OWNER=1`)

| case | result |
|---|---|
| owner differs, nothing set | rc=128 `fatal: detected dubious ownership in repository at '…/repo'` |
| repo-local `safe.directory=*` | rc=128, same fatal: ignored |
| command scope `-c safe.directory=*` | rc=0: honoured |
| command scope `GIT_CONFIG_COUNT` `safe.directory=*` | rc=0: honoured |
| dubious repo with local `log.showSignature`+`gpg.program`, nothing set, `logHEAD` | rc=128, marker absent |
| same, with `-c safe.directory=*` | rc=0, **ran (`C/safedir_probe_x/markers/gpg-dubious`)** |

## Verdicts

**`remote.*.glab-resolved` is inert data. Stamp should accept it.** With `remote.origin.glab-resolved=<absolute path of an attacker script>`, every probe left the marker absent: all 6 calls and all 5 plumbing calls (today and twin), plus a direct check (`git fetch`, `git remote -v`, `git remote show`, `git ls-remote`, `git status` and `git push` against a local bare remote). `strings $(command -v git) | grep -ci glab` prints `0`, so git has no code that reads the key. The glab CLI writes it, and git treats it as an unknown `remote.<name>.*` variable. Today `check_git_config` refuses such a repo with `REFUSES (remote.*.glab-resolved)`, which is a false positive. Adding `glab-resolved` to the `remote\..+\.(…)` alternation of `SAFE_GIT_CONFIG` is safe on this evidence.

**`core.worktree` is a steering vector, not an execution vector. Keep refusing it.** With `core.worktree=<other dir>`, no marker was created in any call, but both blame calls (today and twin) returned the other directory's `f.py` content (`STEERED`). `log`, `logL` and `revparse` were unaffected. A hostile repo can therefore make blame read same-named files from any path it chooses, and attribute lookup for the working tree follows that path too. Codemem passes a relative path, which ends up resolved under the attacker's directory. Today `check_git_config` refuses it (`REFUSES (core.worktree)`), and the plan keeps that refusal.

**`commit.gpgsign` is inert for these read-only calls.** With `commit.gpgsign=true` + `gpg.program=<script>`, the marker was absent in every call and every plumbing call (today and twin). It is used only when git creates a commit. The check refuses it as `commit.gpgsign, gpg.program`. Accepting `commit.gpgsign` alone would be harmless, but `gpg.program` must stay refused, and no change is needed unless real repos carry it.

**Command-scope `safe.directory` is honoured, and adding it to `GIT_OVERRIDES` would hurt.** git-config(1) says: "This config setting is only respected in protected configuration (see the section called “SCOPES”). This prevents untrusted repositories from tampering with this value." In the test, repo-local `safe.directory=*` was ignored (rc=128), and both `-c` and `GIT_CONFIG_COUNT` were honoured (rc=0). The man page says "By default, Git will refuse to even parse a Git config of a repository owned by someone else". The probe confirms this: an unset override leaves a foreign-owned repo's `gpg.program` unrun (rc=128), while `-c safe.directory=*` lets git read that repo's config and **run its command** (marker created). Git's ownership refusal is a free extra layer of defense, so the twin must not override `safe.directory`.

## Implications for M3

- **The twin's env alone stops:** `core.fsmonitor` (rows a/l and the fsmonitor tag in b, c, d), `log.showSignature`+`gpg.program` (row sig and the gpg tag in b, c, d), and the whole `GIT_CONFIG_PARAMETERS` vector (row g, scrubbed). Its `core.hooksPath=/dev/null` stopped nothing measurable, because no hook fires on these calls even today.
- **Only `check_git_config` stops:** attribute-selected drivers, meaning `diff.*.textconv` (f/j), `filter.*.clean/smudge` (f/k) and `filter.*.process` (k'). Through blame (both variants) they **ran under the twin env**, directly and through the worktree (b), `include.path` (c) and `includeIf` (d) carriers. The check refuses all of them. It follows includes and reports `include.path` / `includeif.*.path`, and it reads `.git/config.worktree`.
- **Did any vector still run under the planned twin (`safe_env` + `check_git_config`)? No.** Every cell that ran under the twin env alone comes from a repo the check refuses. Vectors the check does not refuse (g, m', and the inert glab, gpgsign and wt rows) ran nothing under the twin. Row e (submodule config) does not affect calls on the superproject at all, and the check refuses it anyway. M3.2 (accepting lowercased `core.fsmonitor`/`core.hookspath`/`log.showsignature`) is safe on this evidence: the twin's command-scope overrides neutralised fsmonitor and showSignature in every row, and hooks never fire on these calls. `gpg.program`, `diff.*`, `filter.*` and `core.pager` stay refused.
- **The check is required, not optional, for blame.** Without it, the twin env still runs textconv and filter drivers. Optional defense-in-depth (not in the plan): `blame --no-textconv … HEAD -- <rel>` ran nothing in any row under the twin, but it changes blame semantics (no uncommitted lines).
- **Indexer/incremental plumbing (`ls-files`, `rev-parse`, `cat-file`) needs no change.** No plumbing vector ran in 90 cells, even with today's `SAFE_GIT` prefix and an inherited `GIT_CONFIG_PARAMETERS`.
- **Not tested:** inherited `GIT_EXTERNAL_DIFF`/`GIT_PAGER`/`GIT_EXEC_PATH`. They are user-env, not repo-controlled; `GIT_EXTERNAL_DIFF` and the pager are not exercised by these non-patch, non-tty calls, and stamp does not scrub them. Real chown-based ownership was also not tested (no root); the git test hook stood in for it.

VERDICT: the planned twin (`safe_env` + `check_git_config`) stops every vector. Under the env alone, attribute drivers still run through `blame`, so the check is load-bearing; plumbing needs no change; never add `safe.directory` to the overrides.
verdict-changes-plan: YES. The verdict on `remote.*.glab-resolved` (inert to git; today it is refused as a false positive in 4 of Ste's repos) means `SAFE_GIT_CONFIG` should also accept it, which goes beyond M3.2's acceptance of the three overridden keys. No vector survived the twin.
