# Verification Report: p1-untrusted-repo-hardening
Generated: 2026-12-07 | Mode: automated | Revision: 4 (2 loops + 1 extra re-check approved by Ste; the revision-4 fix was verified by scratch-repo probe)

## Summary
- CRITICAL: 23 found across 4 rounds. 21 confirmed resolved by a fresh agent (round-1 9/9, round-2 12/13, round-4 N2 and N3). K was fixed in revision 4 and verified by a scratch-repo probe. N1 (downgraded to WARNING in round 4) was fixed in revision 4 and is covered by planned bats.
- WARNING: about 35 (most folded into ACs; residuals listed in plan §8)
- INFO: 6
- Overall: **PASS WITH WARNINGS**. No known open CRITICAL. The last CRITICAL (K, nested-repo steering) is fixed in revision 4 and proven by a scratch-repo probe: nested repo refused, normal repo and linked worktree accepted.

## Round 1 (revision 0): Wave 1, angles 1–4
- Angle 1 Ground truth: CRITICAL 3 (M3 targeted `git_tracked_files`, but indexing uses `discover_files`; `test_append_sites` would fail on day one; chart-guard `readlink -f` at :214 runs before any check), WARNING 10, OK 23.
- Angle 2 Assumptions: CRITICAL 3. Repo-local-first `_cand` lib loading. One ROOT cannot serve user-global tasks. Helper stdout breaks hook JSON. Also WARNING 9, VERIFIED 8. Probes: `GIT_CONFIG_COUNT` outranks included config; `--show-scope` lists included keys as `local`; `git config` lowercases keys.
- Angle 3 Impact: CRITICAL 3 (wrong indexer function, with a probe showing the outward file is read and then the build crashes; 13 more raw appends; `aa-ma-log.sh` contract), WARNING 13 (the `owners` thread pool swallows `UnsafeRepo`; `test_measure.py:826` flips; `quotePath`; `safe.directory`; missing docs and tests), OK 3.
- Angle 4 Falsifiability: 10/18 clean, 18/18 can be made falsifiable. WARNING 8 (undefined "key class", "empty-table behaviour", N=0 case, unreconciled site count).
- Ste decision: lib-resolution hole brought in as new M1.

## Round 2 (revision 1): angles 5, 6 + re-check
- Re-check: 9/9 round-1 CRITICALs RESOLVED. New: CRITICAL 1 (`execute-aa-ma-milestone/SKILL.md:361,377` run gate scripts from the repo tree), MAJOR 4 (sdm loads `aa-ma-footer.sh`; chart loops load `aa-ma-chart-guard.sh`; nonexistent sdm test path; `log.showSignature` stamp case), WARNING 3.
- Angle 5 Fresh agent: CRITICAL 3 (sdm premise, sdm/footer tests, test path), WARNING 5, INFO 2.
- Angle 6 Security specialist: CRITICAL 2 (repo-first script runs; `aa_ma_deps` `python -m` with repo cwd), WARNING 8 (inherited `AA_MA_LIB`, workspace-trust boundary, sdm branch rule, ROOT/FILE anchoring, `core.worktree` steering ROOT, twin lacks `_check_git_dir` and env scrub, subdir false refusal), INFO 3.
- Engineering-standards structural check (always runs): PASS. Element #12 present; `hook-modification`, `full`/`code-only`, `Diagram-Waiver: none` canonical (parser run, bogus value rejected); 4 Contract blocks; `aa-ma-lint-views`: edges=64 checked=64 phantom=0, render PASS, coverage clean. Gate field parse (check #2): SKIP until Phase 5 writes tasks.md.

## Round 3 (revision 2): final re-check
- 12/13 round-2 items RESOLVED. K NOT RESOLVED (probe: `core.worktree=../../` returns an ancestor).
- New CRITICAL 3:
  - N1: absolute FILE not re-anchored, so a symlinked `~/.claude` would be refused.
  - N2: 15 snippet blocks load no lib (confirmed by read at 3 sites).
  - N3: the `python -m` count includes 2 comment lines.
- WARNING 4 (kill-switch path, sdm `CLAUDE_HOME` candidate, the site regex misses 3 sites, a line ref).
- All fixed in revision 3: prefix-strip re-anchoring; per-block lib load; comment lines excluded (2 code lines confirmed by grep); `-e "$top/.git"` condition; kill-switch notice; sdm doc and test; widened regex; line refs.

## Round 4 (revision 3): extra re-check (Ste chose it)
- N2, N3 RESOLVED. N1 WARNING: prefix match lacked a component boundary (probe: `/x/repo-evil` passed under `/x/repo`; alias stripping order). K CRITICAL: a nested repo (`outer/vendor/evil`, `core.worktree=../../..`) or a home dir that is a git repo passes ancestor + `-e $top/.git`. `root_of` in pre-compact had the same pre-existing gap. Optional: refuse an empty ROOT.
- Revision 4: boundary-aware `"$F" == "$R"/*` matching, alias re-anchoring order, empty-ROOT refusal. `aa_ma_trusted_toplevel` requires git dir == `$top/.git` or a linked-worktree back-reference, shared by chart-guard and pre-compact `root_of`. Probe (git 2.53.0, scratchpad `kprobe/`): nested refused, normal repo accepted, linked worktree accepted.

## Also run
- plan-eng-review (Phase 4.2): 7 issues, all folded in (see the plan's Eng review section). Outside voice unavailable (codex not installed).

## Revision History
- v0: 2026-12-07: 9 CRITICAL → FAIL
- v1: 2026-12-07: 9/9 resolved; 6 new CRITICAL (deduplicated) → FAIL
- v2: 2026-12-07: 12/13 resolved; 3 new CRITICAL + K → FAIL
- v3: 2026-12-07: extra re-check found 1 CRITICAL (K) + 1 WARNING (N1) → FAIL
- v4: 2026-12-07: K and N1 fixed; K fix probe-verified → PASS WITH WARNINGS

## Angle 3 re-check — M3.1 PROTOTYPE decision delta (2026-12-07, interactive, report-only)

Trigger: `PROTOTYPE — Milestone 3: codemem git isolation — … — verdict-changes-plan: YES` (engineering-standards §1). Scope: the two decisions Ste took on the verdict.

- [OK] `src/aa_ma/analysis/stamp.py` — accept `remote.<name>.glab-resolved` in `SAFE_GIT_CONFIG`. Upstream: 1 consumer (`check_git_config`, `stamp.py:270`), hence stamp's callers (`aa-ma-analysis` stamp/measure for assess-/understand-codebase) and the codemem twin (parity). Contract: no signature change; widens acceptance by one key proven inert (M3.1 matrix: no marker under 6 history + 5 plumbing calls + fetch/remote/ls-remote/status/push). Tests: `tests/analysis/test_stamp.py` (Contract row) + a glab parity case in `tests/codemem/test_safety_parity.py` (added to AC 3.2/3.3 scope). Risk LOW.
- [OK] `packages/codemem-mcp/src/codemem/analysis/git_mining.py` — `get_blame` argv → `blame --no-textconv --line-porcelain HEAD -- <rel>`. Upstream: 1 production caller (`owners` refresh, `mcp_tools/__init__.py:1132`); tests `test_git_mining.py::TestGetBlame` use committed files, `test_owners.py:293` fakes it. Contract: return shape unchanged; non-zero → `{}` unchanged. Behaviour change (accepted by Ste): uncommitted lines no longer counted; a file absent from HEAD returns `{}` (blame already refused untracked files). Docstrings (`:1012`, `:1098`) make no working-tree claim — no doc edit needed. Risk LOW.
- Plan updated: M3 scope note; Contract comments for both rows; AC 3.2 / 3.4 in tasks.md. No new files, no §13 change (same nodes). No milestone, Contract row or AC left un-updated.

Result: PASS (0 CRITICAL, 0 WARNING).
