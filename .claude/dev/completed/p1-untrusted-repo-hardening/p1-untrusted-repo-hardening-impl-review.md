# Impl Review Report: p1-untrusted-repo-hardening / Milestone 1
Generated: 2026-12-07T11:55:00Z | Audit-Profile: full | Budget: normal
Window: d1e144e5..8b76a579 (merge-base with origin/main .. HEAD)
Dispatch: 5 general-purpose agents, each following its `claude-code/agents/<name>.md` spec (the named agent types are not registered in this session).

## Summary
- CRITICAL: 3 findings (3 accepted, 0 disputed, 0 deferred)
- WARNING: 3 findings
- INFO: 15 findings
- Overall: PASS (v4). v1-v3 were BLOCKED; remediated in Sub-steps 1.4, 1.5, 1.6

| Agent                     | CRITICAL | WARNING | INFO | Verdict |
|---------------------------|:--------:|:-------:|:----:|---------|
| code-reviewer             |    0     |    2    |  5   | WARN    |
| security-auditor          |    3     |    1    |  2   | BLOCKED |
| tdd-sequence-auditor      |    0     |    0    |  1   | PASS    |
| context7-evidence-auditor |    0     |    0    |  1   | PASS    |
| future-proofing-auditor   |    0     |    0    |  6   | PASS    |
| TOTAL                     |    3     |    3    |  15  | BLOCKED |

---

## Code Review (code-reviewer agent)

Mandatory patterns: scope clean; no mechanism duplication (snippets read CLAUDE_HOME, scripts their own forge, by design AC 1.2 vs 1.3); no schema-breaking output (fence_init's BLOCKED text now names the path; no consumer matches the old text); no dead code; no magic numbers added.

### Findings
- [WARNING] `fence-common.sh:39` — the `# why: readlink -f is absent on old macOS; the sourced path still works` is false: through the `~/.claude/skills/<skill>` directory symlink, the logical `cd …/../../../..` lands in `$HOME`, so the fence is BLOCKED. Lead verified (scratch probe: logical → `home`, `cd -P` → `forge`). Fix in 1.4: `cd -P` + accurate why.
- [WARNING] `sdm.sh:27` — same false why; without readlink -f the footer silently becomes `[ad-hoc]`. Fix in 1.4: `cd -P` + accurate why.
- [INFO] DRY — the own-forge idiom now has 5 copies (code-intel-refresh.sh, predicted-vs-actual.sh, codemem post-commit.sh pre-existing); justified (they locate the lib itself). The 3 pre-existing copies carry the same why; out of M1's Contract — follow-up recorded in 1.4's Result Log.
- [INFO] `tests/test_lib_resolution.py:21` — `REPO_TREE_RE` knows two spellings; suggest flagging `${VAR}/claude-code/(hooks|skills)/` outside an own-forge allowlist. Taken into 1.4.
- [INFO] unpredicted `references/gate-fences.md` — missed impact (doc drift), not scope creep.
- [INFO] unpredicted `tests/hooks/aa-ma-gate-python.bats` — missed impact (test forced by the change).
- [INFO] unpredicted `tests/hooks/test_diagram_verified.bats` — missed impact (comment drift).

---

## Security (security-auditor agent)

### Mechanical pre-check (security-static-check.sh): PASS (no `[security-bypass]` in window)

### Semantic findings
- [CRITICAL] `claude-code/rules/aa-ma.md:39` — the auto-loaded rule tells the agent to run `uv run aa-ma-gate <task>-tasks.md --format kv | grep ^pending_steps=` with no `--project`; in a hostile repo uv resolves that repo's pyproject, its `aa-ma-gate` console script runs and can print `pending_steps=0`. Reproduced by the agent (secaudit/hostile2, marker PWNED_UVRUN). Lead verified the line.
- [CRITICAL] `claude-code/skills/understand-codebase/SKILL.md:316` — `uv run --project <forge> python -c 'from codemem.draw.views import …'` with cwd = target repo; `-c` puts `''` first on sys.path, so a committed `codemem/draw/views.py` runs. Reproduced by the agent (marker PWNED_CODEMEM; `-I` resolves the forge copy). Lead verified `python -c` → `sys.path[0]=''`, `-I -c` → stdlib zip.
- [CRITICAL] `claude-code/skills/assess-codebase/SKILL.md:119` — `python3 - <<'PY'` (stdin, no -I) imports `json` with cwd = assessed repo; a repo-root `json.py` runs silently (stderr dropped) and can spoof the probe, before Step 4's consent question. Reproduced by the agent (marker PWNED_JSON) and by the lead (scratch: runs without -I, not with -I).
- [WARNING] `tests/test_lib_resolution.py:21,24` — scanner blind spots: `python -c`, `python -` / heredoc stdin, `uv run <console-script>` without `--project`, two-step repo-tree spellings. Taken into 1.4.
- [INFO] `tests-verified.sh:79` — fence 3's default `uv run pytest` runs repo code by design; state it in the Trust Boundary text (reference.md now; SECURITY.md in M4.2).
- [INFO] `sole-dev-merge/SKILL.md:14-17` — known residual (plan §8); no new exposure.
- Verified clean: uv 0.13.9 with `--project <forge>` ignores the cwd's `uv.toml`, `[tool.uv]` and `.python-version`.

---

## TDD Sequence (tdd-sequence-auditor agent)

### Verdict: PASS

### Evidence
- First tests/ commit 3cf4db4d (M1.1 RED, 11:22:47Z) precedes first implementation commit 9b0af6f9 (M1.2, 11:28:22Z) by 5m35s; M1.3 9f05735d follows.
- RED recorded in 1.1 Result Log (pytest 2 failed; bats 6 entry points each leaving its marker); GREEN in 1.2/1.3.

### Per-file pairing (informational only)
- aa-ma-parse.sh → test_python_m_is_isolated + hostile bats aa_ma_deps: paired, RED first.
- fence-common.sh → hostile bats fence_init: paired, RED first.
- sdm.sh → hostile bats sdm_footer (RED first); aa-ma-footer.bats / check.bats flips land with GREEN (old assertions encoded the removed behaviour; red shown by the mutation check).
- 12 snippet loops → test_no_repo_tree_candidate + hostile bats fences 3/4 and chart: paired, RED first.
- [INFO] flips and parity extractor change ride in GREEN commits; their red state is evidenced by mutation checks.

---

## External Library Evidence (context7-evidence-auditor agent)

### New PyPI dependencies in milestone diff
None (`pyproject.toml`, `packages/**/pyproject.toml`, `uv.lock` unchanged).

### Major version bumps in milestone diff
None.

- [INFO] CPython `-I` evidence was judged static only. Lead correction: `tests/hooks/test_lib_resolution.bats` case "aa_ma_deps check never imports the repo-root aa_ma package" is a behavioural proof — it plants `aa_ma/__init__.py` in cwd, was RED (marker `py`) before `-I` and is GREEN with status 0 after. uv `--project` config evidence (provenance §6.1 PROBE) judged adequate.

---

## Future-Proofing (future-proofing-auditor agent)

### Findings
- [INFO] `../../../..` forge-root depth literal now in 4 script copies; fails closed if a script moves. Leave (rule of three is a heuristic).
- [INFO] 12 snippet loops duplicate one 3-line resolver; guarded by the parity bats + scanner. (aa-ma-chart / phase-1-context GUARD variants are outside the parity set.)
- [INFO] `test_lib_resolution.bats` picks §6.7 fences by position (3, 4); self-test fails loudly on drift. Accept.
- [INFO] `aa-ma-gate-python.bats:441` comment hardcodes "3 lines". Fix in 1.4 (drop the number).
- [INFO] `REPO_TREE_RE` is a deny-list of known spellings; say so in the docstring. Fix in 1.4.
- [INFO] no count-bearing doc needs changing; CHANGELOG/SECURITY notes for the two user-visible behaviour changes belong to M4.2 (planned).

---

## User Override Decisions

| Severity | Finding | Decision | Rationale |
|---|---|---|---|
| CRITICAL | `rules/aa-ma.md:39` `uv run aa-ma-gate` without `--project` | accept | Ste, 2026-12-07: fix in M1 (Sub-step 1.4) |
| CRITICAL | `understand-codebase/SKILL.md:316` `python -c` without `-I` | accept | Ste, 2026-12-07: fix in M1 (Sub-step 1.4) |
| CRITICAL | `assess-codebase/SKILL.md:119` `python3 -` without `-I` | accept | Ste, 2026-12-07: fix in M1 (Sub-step 1.4) |

---

## Round 2 (window d1e144e5..6ff16f2e, delta 8b76a579..6ff16f2e)

| Agent                     | CRITICAL | WARNING | INFO | Verdict |
|---------------------------|:--------:|:-------:|:----:|---------|
| code-reviewer             |    0     |    1    |  10  | WARN    |
| security-auditor          |    1     |    2    |  4   | BLOCKED |
| tdd-sequence-auditor      |    0     |    0    |  0   | PASS    |
| context7-evidence-auditor |    0     |    0    |  0   | PASS    |
| future-proofing-auditor   |    0     |    1    |  4   | WARN    |
| TOTAL                     |    1     |    4    |  18  | BLOCKED |

All three r1 CRITICALs fixed. The security auditor reproduced each against the new text with an old-text control; both r1 code-review WARNINGs are fixed (`cd -P`, corrected why). TDD: 1.4 RED 17ca8d5f precedes GREEN 12a50424/beb42aae.

- [CRITICAL] (security) `agents/codebase-onboarding-health.md:47`, `understand-codebase/references/DIMENSIONS.md:257`: `git ls-files | xargs -I{} sh -c 'wc -l "{}"'` in the target repo executes a committed filename such as `a$(cmd)`. Predates M1 (29e106b7). Lead reproduced it; `git ls-files -z | xargs -0 wc -l --` does not execute.
- [WARNING] (code-reviewer + future-proofing, independently) `tests/test_lib_resolution.py` `OWN_FORGE_VARS` allow-lists `REPO_ROOT`, but shipped `codemem/hooks/post-commit.sh:181` sets `REPO_ROOT` to the working repo; the scan only reads `claude-code/`, so the test-checkout reason does not apply. Lead verified (0 shipped uses today).
- [WARNING] (security W1) `rules/aa-ma.md:39`: "from the installed `hooks/lib/aa-ma-parse.sh`" has no absolute path since the budget trim, so an agent could read it as cwd-relative.
- [WARNING] (security W2) `hooks/lib/aa-ma-parse.sh:322` (`_aa_ma_uv_kv_cli`), and by lead sweep also `:399` (`aa_ma_deps`) and `:422`: `readlink -f` without fallback, so `dirname ""` = `.` and the root becomes 3 levels above the cwd. Reproduced by the auditor with a failing readlink shim. The lib already computes a safe `_aa_ma_parse_real` at `:74`.
- [INFO] living_doc's `-I` is scanner-enforced only (no planted-codemem bats); scanner gaps with no instance (`uvx`, `uv tool run`, `uv --directory`, `--project "$(git rev-parse --show-toplevel)"`); unqualified "run scripts/install.sh" hints (follow-up: M4.2 docs); fence 3 `uv run pytest` already documented; rules budget at 20056/20072 (ratchet may be lowered to 20056); `unisolated_python_m` name lags its scope; one commit (12a50424) had the budget test red.

### User Override Decisions (round 2)

| Severity | Finding | Decision | Rationale |
|---|---|---|---|
| CRITICAL | `xargs -I{} sh -c 'wc -l "{}"'` over repo filenames | accept | Ste, 2026-12-07: fix in M1 (Sub-step 1.5) |

The 3 WARNINGs are fixed in 1.5 as well (in M1 scope, verified).

## Round 3 (window d1e144e5..a54b8a86, delta 6ff16f2e..a54b8a86)

| Agent                     | CRITICAL | WARNING | INFO | Verdict |
|---------------------------|:--------:|:-------:|:----:|---------|
| code-reviewer             |    0     |    3    |  10  | WARN    |
| security-auditor          |    1     |    1    |  3   | BLOCKED |
| tdd-sequence-auditor      |    0     |    0    |  0   | PASS    |
| context7-evidence-auditor |    0     |    0    |  0   | PASS    |
| future-proofing-auditor   |    0     |    0    |  4   | PASS    |
| TOTAL                     |    1     |    4    |  17  | BLOCKED |

- Round-2 items verified fixed. The xargs fix was reproduced with `a$(…)`, `b$(…)'x`, a newline name, `-n` and `--files0-from` names. W1 fixed; W2 fixed for all four launchers under a failing readlink, sourced via an absolute CLAUDE_HOME path. The REPO_ROOT allowlist was removed. TDD: the auditor re-ran the 89e54645 tree and confirmed RED.
- [CRITICAL] (security) `agents/codebase-onboarding-health.md:41`, `understand-codebase/references/DIMENSIONS.md:95,246`: "single-quote each repo path" passed to `codemem query` has no rule for a path containing `'`, so a committed `m'$(cmd)'.py` breaks out. Predates M1 (c652c787). Reproduced by the auditor; lead verified the text. `understand-codebase/SKILL.md:133` already has the right rule.
- [WARNING] (security) `assess-codebase/SKILL.md:152`: `--cmd "<command>"` puts a repo-sourced command in double quotes, so `$(…)` expands before `run`'s allowlist sees it.
- [WARNING] (code-reviewer) `aa-ma-parse.sh` launcher-root comment overclaims: without `readlink -f`, the root is CLAUDE_HOME's parent, not the forge. Fails closed; not cwd-steerable.
- [WARNING] (code-reviewer) the readlink-shim bats case only asserts "not under the cwd tree", so it cannot tell safe-and-working from safe-and-broken.
- [WARNING] (code-reviewer) the root expression and its 4-line comment are triplicated.
- [INFO] `XARGS_SH_RE` keys on a literal `{}` (misses `-I % … %`, `find -exec sh -c`); rule uses `~/.claude` not `${CLAUDE_HOME}` (budget); `:74` line pointer in comments; ratchet could drop to 20055; an empty-output readlink shim steers the root (PATH is operator-trusted, out of scope); `PROS-CONS-RUBRIC.md:15` `xargs wc -l` without `-0` (no execution).

### User Override Decisions (round 3)

| Severity | Finding | Decision | Rationale |
|---|---|---|---|
| CRITICAL | "single-quote each repo path" with no `'` rule | accept | Ste, 2026-12-07: fix in M1 (Sub-step 1.6) **plus** a dedicated shell-quoting audit of the codebase-analysis skills (Sub-step 4.3); round 4 scoped to M1's delta, and further pre-existing findings go to 4.3 |

## Round 4 (scope: M1's own changes; window d1e144e5..c26385ab, delta a54b8a86..c26385ab)

| Agent                     | CRITICAL | WARNING | INFO | Verdict |
|---------------------------|:--------:|:-------:|:----:|---------|
| code-reviewer             |    0     |    0    |  5   | PASS    |
| security-auditor          |    0     |    0    |  4   | PASS    |
| tdd-sequence-auditor      |    0     |    0    |  0   | PASS    |
| context7-evidence-auditor |    0     |    0    |  0   | PASS    |
| future-proofing-auditor   |    0     |    0    |  4   | PASS    |
| TOTAL                     |    0     |    0    |  13  | PASS    |

- Round-3 CRITICAL fix verified by reproduction (`m'$(touch MARK)'.py`: executes under the old rule, "not queried" under the new). The assess-codebase WARNING is fixed. All 3 round-3 code-review WARNINGs are fixed. `_aa_ma_forge_root` was checked under CDPATH, `set -e`, empty output and missing `readlink -f`; it fails closed and cannot be steered by the cwd. TDD 1.6: RED 8c7e2622 → GREEN 2c5ad693, RED reproduced on the RED tree.
- INFO routed to Sub-step 4.3:
  - `QUOTE_EACH_RE` matches one phrasing and checks per line.
  - assess-codebase `not_run` wording ("not passed; record it as not_run").
  - The relative-source fallback (theoretical; all shipped callers source by absolute path).
  - The quote-exclusion rule is repeated in 5 prose places.
  - bats BW01 warning at test_lib_resolution.bats:180.
- INFO noted, no action in M1:
  - The `_aa_ma_forge_root` comment's "fails closed (BLOCKED)" does not hold for the advisory `aa_ma_deps`, which passes rc through.
  - The ratchet could drop to 20055.
  - "macOS < 12.3" is repeated.
  - Round-marker comments.
  - Contract M1 lists 10 files; the extra files are covered by Impact-Explained rows.

---

## Revision History

- v1: 2026-12-07 — Initial impl review: 3 CRITICAL, 3 WARNING, 15 INFO → BLOCKED (3 accepted)
- v2: 2026-12-07 — Re-run after 1.4: 1 CRITICAL, 4 WARNING, 18 INFO → BLOCKED (1 accepted; remediation 1.5)
- v3: 2026-12-07 — Re-run after 1.5: 1 CRITICAL, 4 WARNING, 17 INFO → BLOCKED (1 accepted; remediation 1.6; audit 4.3)
- v4: 2026-12-07 — Re-run after 1.6 (M1 delta scope): 0 CRITICAL, 0 WARNING, 13 INFO → PASS


---

# Impl Review Report: p1-untrusted-repo-hardening / Milestone 2 (Safe appends)

## Summary (round 1 — window 2097d5e1..96517fe8, Audit-Profile: full, budget normal)

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 4 | 10 | WARN |
| security-auditor | 0 | 1 | 5 | WARN |
| tdd-sequence-auditor | 1 | 0 | 0 | FAIL → disputed |
| context7-evidence-auditor | 0 | 0 | 0 | PASS |
| future-proofing-auditor | 0 | 0 | 3 | PASS |
| **TOTAL** | **1** | **5** | **18** | PASS_WITH_WARNINGS (CRITICAL disputed by Ste) |

Mechanical pre-check (security-static-check.sh): PASS (no `[security-bypass]` in window).
Unpredicted files handed to code-reviewer: claude-code/codemem/hooks/post-commit.sh, tests/hooks/{aa-ma-parse,code-intel-refresh,test_impact_verified,test_tests_verified}.bats — all judged forced by the change, none scope creep.

## Findings and dispositions (round 1)

- [CRITICAL] tdd-sequence: each sub-step 2.1–2.5 commit carries its RED tests and its implementation together; git cannot prove tests-first (RED runs are recorded in Result Logs, 2.1 also in provenance). → **Disputed** (Ste, see below); rule adopted as L-082; the §6.8 fixes below were committed RED-first (957ba6c4 → 226c23ae).
- [WARNING] code W1: `aa_ma_append_target_ok` falsely refused a logical-alias ROOT with `//` (reproduced). → Fixed: trailing slashes collapsed; header states an absolute FILE must be spelled under ROOT or its physical path (never resolved — resolving would follow the links being checked).
- [WARNING] code W2: submodules now refused by pre-compact `root_of`, notice blamed core.worktree. → Refusal kept by design (a submodule's gitdir carries a repo-local core.worktree, the attack's shape); notice now names submodules. Recorded in context-log.
- [WARNING] code W3: plan-marker hard-required `readlink -f`. → Fixed: one-level readlink fallback, else the invoked path.
- [WARNING] code W4: the 14 non-diagram snippet blocks were never exercised. → Fixed: `tests/test_append_sites.py` runs `bash -n` on every fenced bash block calling `aa_ma_safe_append` (+ extractor self-test).
- [WARNING] security: chart-guard import never checked `<map>`; a committed symlink let `readlink -f` + `mv` + `git add` move and stage an operator file (probe-proven). → Fixed: `precheck "$top" "$1"` + regular-file check before `readlink -f`.
- [INFO] fixed: GIT_DIR-free probe in `root_of`; kill-switch line now says the append is still checked; `aa_ma_trusted_toplevel` moved above the parse.sh footer; count prose removed from two test headers (future-proofing).
- [INFO] deferred to Sub-step 4.3 / TODOS: chart-guard claim/reclaim through a symlinked charting dir (not an append; P2 residual); cwd inside a planted symlink makes ROOT its target (needs the operator in the wrong dir); snippets use plain `--show-toplevel` (no failure path, noted); 6-line lib bootstrap duplication (convention, later wrapper); CHANGELOG note that a `..` in CLAUDE_HOOK_LOG is now refused (M4.2).
- [INFO] no action: plan-marker ROOT `/tmp/.claude` with HOME unset (unchanged, needs a concurrent local attacker); relative CODEMEM_DB nesting (operator-set); LOG_NAME_RE is a deny-list (documented, bats backstop).

## User Override Decisions (round 1)

| Finding | Decision | By | Note |
|---|---|---|---|
| tdd-sequence CRITICAL (same-commit RED) | Dispute + adopt rule | Ste (AskUserQuestion, 2026-12-07) | RED runs were executed and recorded; from M3 on RED tests are committed separately before the fix (L-082) |

## Round 2 (scope: remediation diff 96517fe8..226c23ae; code-reviewer + security-auditor)

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 3 | 2 | WARN |
| security-auditor | 0 | 0 | 2 | PASS |

All six round-1 fixes confirmed correct; every RED test in 957ba6c4 confirmed non-vacuous (security probes: symlinked map, symlinked charting dir, outside map, FIFO/dir map, relative link — all refused).
- [WARNING] code: extractor negative test never called the extractor → fixed: `snippet_blocks(root)` + a tmp_path fixture with an indented broken block (found at `s.md:2`, fails `bash -n`).
- [WARNING] code: plan-marker fallback's one-level-link branch untested → fixed: bats runs it through an install-shaped RELATIVE link with `readlink -f` failing (fails against 957ba6c4, passes now; decoy lib never sourced).
- [WARNING] code: extractor opened only on bare ```bash → fixed: accepts bash|sh|shell + info string; new check that calls inside extracted blocks == calls in shipped md (15 = 15, 13 blocks).
- [INFO] deferred (Sub-step 4.3): pre-compact `git -C "$ROOT" worktree list` still inherits GIT_DIR (pre-existing line).
- [INFO] security, recorded not changed: under AA_MA_HOOKS_DISABLE=1 the `<map>` precheck is skipped (AC 2.3 by design; kill switch is operator-set; `map_effort` limits it to another project's charting map). Check-then-act race: documented ponytail ceiling.
- [INFO] limit noted: plan-marker without readlink -f resolves one link level only (install.sh's shape).

Verdict after round 2: PASS (0 CRITICAL open; WARNINGs fixed).


---

# Impl Review Report: p1-untrusted-repo-hardening / Milestone 3 (codemem git isolation)

## Summary (round 1 — window 5e913f39..e1412b7d, Audit-Profile: full, budget normal)

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 7 | 8 | WARN |
| security-auditor | 0 | 2 | 4 | WARN |
| tdd-sequence-auditor | 0 | 0 | 2 | PASS (RED-first per sub-step, L-082) |
| context7-evidence-auditor | 0 | 0 | 0 | PASS |
| future-proofing-auditor | 0 | 1 | 3 | WARN |
| **TOTAL** | **0** | **10** (9 distinct) | **17** | PASS_WITH_WARNINGS |

Mechanical layer: commit 31c91064 used `[security-bypass]` for pre-existing annotated S608 sites in touched files; both code-reviewer and security-auditor verified 0 S608 lines added in the window.

## Findings and dispositions (round 1) — all WARNINGs fixed RED-first (45d125f0 tests → ae60bc71 fixes)

- [WARNING] security W1: `check_git_config` bypass — a hostile repo with `core.worktree=../..` steered at a clean ancestor made `_toplevel` normalise to the ancestor, whose clean config was checked while GitMiner mined the hostile repo (probe: check PASSED with textconv/filter/gpg keys set; only the argv/env layer held). → Fixed: rev-parse and config are read with `-C <given repo>`; the toplevel is only the containment root (`_containment_root`). Steering needs a `core.worktree` key in the config read, which is refused. RED test reproduced the bypass.
- [WARNING] security W2: the check's git calls inherited stdin; `.git/modules/x/config -> /dev/stdin` consumed the MCP JSON-RPC stream. → Fixed: `stdin=DEVNULL` in `_run`, `GitMiner._git`, `views._head_sha`; non-regular submodule configs refused. RED test feeds stdin to a child and checks it is left unread.
- [WARNING] code W1 / future-proofing W: parity sampled 21 keys only. → Fixed: structural asserts — allowlist pattern, target scopes, submodule keys, isolated config, backref limit, GIT_LOCATION, and the quotePath override difference proven allowlisted.
- [WARNING] code W2: a plain non-git directory became `unsafe_repo` (codemem indexes non-git projects). → Fixed: a directory git cannot open passes (git reads no repo config there).
- [WARNING] code W3: `_toplevel` docstring overclaimed. → Replaced by `_containment_root` with an accurate docstring.
- [WARNING] code W4: the server merge replaced measured index shas with None. → Fixed: only `stale` / `stale_reason` are taken from a refusing tool; shas stay measured (test asserts index_sha == head_sha).
- [WARNING] code W5: moved `test_measure` marker could not fire. → `.gitattributes` `* filter=x` added.
- [WARNING] code W6: `_head_sha` test depended on global config. → expected value computed under `safe_git_env()`. Note recorded in reference.md: isolating global config also drops a global `safe.directory` for `_head_sha` (a foreign-owned repo gets NO_SHA).
- [WARNING] code W7: `CHECK_TIMEOUT_S` divergence unexplained. → comment: a tenth of stamp's 300 s because it runs in interactive MCP calls.
- [INFO] fixed: `GIT_CONFIG` added to GIT_LOCATION (codemem and stamp); `views._head_sha` gets a timeout.
- [INFO] recorded, no change: FIFO config bounded by CHECK_TIMEOUT_S; indexer/incremental plumbing keeps `SAFE_GIT` + inherited env (operator env; M3.1 measured 0/90 plumbing cells) — TODOS candidate to merge SAFE_GIT into safe_git_env; `_read_backref` duplication forced by import-linter contract 4 (now structurally pinned); the `"unsafe_repo"` text appears twice (cli, mcp_tools) — below the extraction threshold.

## User Override Decisions (round 1)

None needed: 0 CRITICAL.

## Round 2 (scope: remediation diff e1412b7d..ae60bc71; code-reviewer + security-auditor)

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 4 | 4 | WARN |
| security-auditor | 0 | 0 | 3 | PASS |

All round-1 fixes confirmed correct; security re-probed W1 in 8 variants (relative/absolute core.worktree, worktree-scope config, include.path, `.git` file to a sibling repo, subdirectory inputs — all refused naming `core.worktree`) and searched 48 bad config values for a "rev-parse fails but log/blame succeed" bypass of the new non-git pass branch: none.
- [WARNING] code: the stdin RED test did not exercise `stdin=DEVNULL` (the module-config refusal fired first). → new test links `.git/config` itself to `/dev/stdin` and calls every codemem git path plus stamp in a child with a stdin payload.
- [WARNING] code: other codemem git calls (incremental `_git` — runs on every MCP call via check_freshness —, indexer `ls-files`/`rev-parse`, gitutil) still inherited stdin. → `stdin=DEVNULL` on all of them.
- [WARNING] code (+ security INFO): stamp lacked the module-config refusal and stdin isolation; twins diverged. → shared `_module_configs` walk (no link following; refuses symlinked dirs and non-regular configs) in both twins + `stamp.run_git` `stdin=DEVNULL`; parity cases for link-to-stdin, FIFO, symlinked dir.
- [WARNING] code: views timeout untested. → test: TimeoutExpired → NO_SHA.
- [INFO] fixed: allowlist `.flags` pinned; long docstring line wrapped; comment that the non-git pass relies on GitMiner using the same `-C repo` and env (security INFO). Not changed: extra rev-parse process (KISS note), 300 s restated in a comment.
RED b621030b (3 failing) → fixes 0b64fe89 (S608 bypass: pre-existing annotated site in indexer.py). codemem + analysis 1745 passed; lint-imports 9 kept.

## Round 3 (focused; scope ae60bc71..0b64fe89; code-reviewer) + automated commit review

code-reviewer: 0 CRITICAL / 4 WARNING / 3 INFO; automated security review (security-guidance plugin) on 0b64fe89: 1 MEDIUM (same as two code WARNINGs). Full-suite fence 3 also caught `tests/test_gitutil_contract.py`: codemem.gitutil got stdin=DEVNULL but its twin aa_ma.gitutil did not.
- [WARNING] stdin test missed `indexer._write_build_sidecars`, `views._head_sha`, `GitMiner._git` → added to the probe (+ `aa_ma.gitutil`).
- [WARNING] `_module_configs` twins pinned only by samples → AST-equality test.
- [WARNING][MEDIUM] `os.walk` followed a symlinked `modules/` root and silently skipped unreadable dirs → refuse a symlinked root; `onerror` raises UnsafeRepo; parity cases `modules-is-symlink`, `unreadable-dir`.
- [INFO] views timeout test now asserts the timeout argument; `config.worktree` in submodules recorded as a known limit (reference.md).
RED f9490340 (3 + contract failing) → fixes 63660710; parity/draw/contract/stamp 226 passed; twins byte-identical.
Review closed here: four rounds, each finding narrower edge cases of the same two mechanisms (stdin, module walk), now both covered by mutation-checked tests; remaining INFOs are recorded limits.

# Impl Review Report: p1-untrusted-repo-hardening / Milestone 4 (Tracked symlinks + close-out)

## Summary (round 1 — window 1a74cc20..ad676f0f, Audit-Profile: code-only, budget normal)

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 1 | 5 | 6 | BLOCKED |
| security-auditor | 1 | 4 | 4 | BLOCKED |
| tdd-sequence-auditor | 0 | 0 | 1 | PASS |
| context7-evidence-auditor | 0 | 0 | 0 | PASS |
| future-proofing-auditor | 0 | 2 | 4 | PASS_WITH_WARNINGS |
| TOTAL | 2 | 11 | 15 | BLOCKED |

## Findings and dispositions (round 1)

- **CRITICAL (code-reviewer) — two copies of the quoting checker.** Fixed: `QUOTE_EACH_RE`, `QUOTE_WINDOW`, `near()` live in `tests/test_lib_resolution.py`; `tests/test_shell_quoting.py` imports them (ae5001d2). Also covers future-proofing W2 and code-reviewer W3 (magic window).
- **CRITICAL (security, pre-existing, inside p1 scope) — codemem `sg scan` loaded the repo's `sgconfig.yml` and dlopened its `customLanguages.*.libraryPath`.** Reproduced by the lead (ast-grep 0.42.1: default rc 79 with marker written; `-c /dev/null` rc 0, no marker). Ste: **Accept — fix in M4**. RED fe8c6343 (`test_repo_sgconfig_is_never_loaded`: missing-library config must not stop parsing) → GREEN e21337e1 (`--config os.devnull`, `stdin=DEVNULL`). Live: `codemem build` on the PoC repo — no marker, TS symbol indexed.
- code-reviewer W1 (skip warning on every freshness query) and W2 (rglob resolved every file): fixed RED 9bef4492 → GREEN ae5001d2 (once per (repo, count); filter by name before resolve, as the ls-files branch).
- code-reviewer W4 (docstring pointer) and W5 (SQ placeholder accepted any `'` nearby): fixed ae5001d2 (full EXCLUSION set required).
- future-proofing W1 (hex length hardcoded): `HEX_GUARD` built from `aa_ma.analysis.models.HEX12` (ae5001d2). INFO: SECURITY names `GIT_OVERRIDES` instead of copying its keys (ae5001d2). INFO "24 sites": dated M2 record, kept.
- security W1–W4 — Ste: **fix all 4 in M4**. W1 legacy dir name never passed to a shell (Glob/Read; `fresh` not run on one); W2 `--end-of-options` + bats tag `--output=pwn` (reproduced before the fix: `zzz..HEAD` created); W3 understand-codebase stops when `stamp` exits 2; W4 SECURITY symlink claim narrowed + TODOS P2 for `plugin_surface` dir links. RED fe8c6343 → GREEN e21337e1.
- security INFO: `sg run` in PLAYBOOK-CONTRIBUTE now `-c /dev/null`; pva fsmonitor folded into the widened SECURITY residual. The global "prefer `sg`" rule lives in Ste's `~/.claude/CLAUDE.md` (not shipped) — raised to Ste.
- tdd INFO (GREEN relaxed the RED scanner for `<hex …>`): **Disputed** — the exemption clears only text the fix itself introduced (`git show --stat <hex sha>`), none of the 6 inventoried unsafe sites; a fixture line pins it; hex-only values cannot carry shell syntax.
- code-reviewer INFOs accepted as documented gaps: XARGS_NO_NUL_RE first-stage/source limits (deny-list by design); unquoted `$(git …)` in argv has a prose pin, no scanner (not re-parsed for `$(`); changed-since stamp and sg exclusion are prose rules with static pins only; log wording pinned by AC 4.1; `env -u` copies folded into the TODOS P2 SAFE_GIT merge.

## User Override Decisions (round 1)

- sg sgconfig CRITICAL: Accept — fix in M4 (Ste, 2026-12-08).
- Security W1–W4: fix all 4 in M4 (Ste, 2026-12-08).

## Round 2 (focused; scope ad676f0f..e21337e1; code-reviewer + security-auditor)

- code-reviewer: 0 CRITICAL, 3 WARNING, 3 INFO. Fixed ba1a9683: stamp-exit-2 stop moved to the top of Step 0 for every tier (it sat in the Standard/Deep onboarding.json list, after Phase 0's git calls); option-tag bats case asserts status and no `fatal`; stale test comment removed. INFOs noted (format churn in test_ast_grep_parser.py forced by the touched-file hook — next time a separate `style:` commit; tests→tests import acceptable for one helper; `_WARNED_OUTSIDE` has no reset hook, no test needs one).
- security-auditor: 1 CRITICAL, 0 WARNING, 6 INFO. Verified the codemem fix is sufficient (no env var, alternate filename or other discovery path; `-c /dev/null` defeats `.yml`/`.yaml`, `SG_CONFIG`, `AST_GREP_CONFIG`, `.ast-grep/`). **CRITICAL: the analysis agents (and system-mapping, debugging-strategies, agent-teams) told agents to run bare `sg` in the target.** Ste: **all shipped sg lines + pin**. RED 973e2108 (`test_no_shipped_sg_without_an_empty_config`, 38 hits) → GREEN 2ce72fe8 (26 commands `-c /dev/null`, prose `sg -c /dev/null`, SECURITY line, ast-grep `--` claim corrected; touched agent-teams references gained TOCs). INFO PATH-relative `ast-grep` lookup: trusted operator config, out of threat model — noted.

## User Override Decisions (round 2)

- sg in shipped skills CRITICAL: fix all shipped sg lines + pin (Ste, 2026-12-08).

## Round 3 (focused; scope ba1a9683..3c4f25d4; security-auditor)

- 1 CRITICAL, 2 WARNING, 2 INFO. Verified with ast-grep 0.42.1: `sg run -c /dev/null -p … -l python src/` is valid (flag must follow the subcommand; `sg -c …` is rejected, exit 2). **CRITICAL: shipped text routed agents to the declared-external `code-intelligence` / `ast-grep` skills, whose bodies are bare `sg` (one runs `sg scan --config sgconfig.yml` on purpose).** Covered by Ste's round-2 decision ("all shipped sg lines + pin" — the referring text is shipped). RED 3ee37b4f → GREEN 9352acbe: every referring line on the analysis surface and in system-mapping carries the caveat (pinned: `test_external_sg_skills_carry_the_empty_config_caveat`); SECURITY says the external bodies are unchanged.
- W1 pin missed `ast-grep run|scan`, `sg -p`, `sg --pattern`: regex widened with fixtures (no live instance). W2 Step 0 probe could fail open (exit 2 also = uv/usage/not-a-repo): Step 0 now defines `AA_MA_ROOT`, stops on exit 2 with `refused:`, and runs no git command when the probe cannot run; the not-a-git-repo row agrees. INFO prose `sg -c /dev/null` → `sg run -c /dev/null`. INFO planning-flow `Skill(ast-grep)` refs (operational-constraints, ops-mode, PHASE_3_RESEARCH) run in the operator's own repos: out of threat model, not changed.
- Repo lint also caught a bare `! cmd` in the new bats case (never fails a bats test): now `run !` (3ee37b4f).

## Round 4 (final focused; scope 3c4f25d4..34777dc5; security-auditor)

- 0 CRITICAL, 2 WARNING, 2 INFO. W1 the Step 0 no-git state did not reach Explore agents / Deep workers (and the Provenance rev-parse, Quick step 3 ran git unconditionally): fixed — Step 0 puts "run no git command" in every Explore and worker prompt, the git steps are conditional on probe exit 0, and each codebase-onboarding agent honours the line. W2 system-mapping's `Skill(ast-grep)` caveat missed its `sg scan -c sgconfig.yml` / `sg test` / `sg new` forms: reworded (only `-c /dev/null`, no other `-c`/`--config`, never `sg test`/`sg new`). INFO SECURITY qualified to "on the analysis surface and in system-mapping". INFO descriptive mentions (tier table, Provenance example) send no agent anywhere: no change. RED 8b95b286 → GREEN (this commit's predecessor).
- Verdict after round 4: no open CRITICAL; all WARNINGs fixed. §6.8 PASS_WITH_WARNINGS (fixed).
