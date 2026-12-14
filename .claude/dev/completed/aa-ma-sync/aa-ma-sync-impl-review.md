# Impl Review Report: aa-ma-sync / Milestone 1
Generated: 2026-12-14 | Audit-Profile: full | Budget: normal
Window: 3763a02..d70a1907 (review); fixes in a27fdab (RED) and d1d4b42 (GREEN)

## Summary
- CRITICAL: 1 finding (1 accepted, 0 disputed, 0 deferred) — fixed
- WARNING: 4 findings — all fixed
- INFO: 14 findings — 4 acted on, rest noted
- Overall: PASS WITH WARNINGS after fixes (every finding was checked against the code by the lead before acting)

---

## Code Review (code-reviewer agent) — 0 CRITICAL, 2 WARNING, 6 INFO

- [WARNING] [parity divergence]: src/aa_ma/safe_write.py `_physical_dir` — bash `cd` retries physically when the lexical `..` path is absent; Python refused (`lk/../repo`). FIXED: physical retry added; parity case `cd-physical-fallback`.
- [WARNING] [magic number]: tests/test_safe_write_parity.py `timeout=30`. FIXED: `BASH_TIMEOUT_S` with rationale.
- [INFO] pre-existing bash defect: `aa-ma-log.sh` `cd "${root}"` is affected by CDPATH and treats ROOT `-`/`-P` as options; both sides still refuse. NOT FIXED (out of scope; backlog).
- [INFO] safe_append/safe_replace have no callers yet: by design, Milestone 2 calls them.
- [INFO] `_default_mode` umask note: superseded, function removed (see Security W1).
- [INFO] io.md stamp names the RED commit: accepted; `codemem draw --check` OK.
- [INFO] unpredicted tests/render/test_leaf_contract.py and tests/analysis/test_stamp.py: explained in tasks.md.

## Security (security-auditor agent) — 0 CRITICAL, 1 WARNING, 5 INFO

### Mechanical pre-check (security-static-check.sh): not reported to the agent; `ruff --select S` clean

- [WARNING] [A01]: `_default_mode` set the process umask to 0 to read it. FIXED: temp file created with `O_CREAT|O_EXCL|O_NOFOLLOW` mode 0o666, kernel applies the umask; test fails if `os.umask` is called.
- [INFO] final-component race on append. FIXED: `O_NOFOLLOW`; test simulates the swap.
- [INFO] special bits copied on replace. FIXED: `0o777` mask; test with 0o4755.
- [INFO] fd leak if `fdopen` fails. FIXED: `_wrap` closes the fd; `fchmod` moved inside the wrapped block (lead's own find).
- [INFO] `$PWD` trusted: accepted under the local-tooling threat model.
- [INFO] test gaps (hardlink ceiling, intermediate dangling symlink, relative ROOT + relative FILE): noted, not added.

## TDD Sequence (tdd-sequence-auditor agent) — PASS

- First tests/ commit 1d06ccd (09:52:23Z) before first src/ commit 8fd7cf6 (10:01:33Z). TDD-Waiver: none. Fix round: RED a27fdab before GREEN d1d4b42.

## External Library Evidence (context7-evidence-auditor agent) — 0 / 0 / 0

- No dependency file changed; stdlib and existing pytest only.

## Future-proofing (future-proofing-auditor agent) — 1 CRITICAL, 1 WARNING, 3 INFO

- [CRITICAL] [hardcoded count, "every"]: tests claimed every bats append-target case; the glob/newline case (bats:428) was missing (lead also found `alias//` and ROOT `/` missing from bats:459). FIXED: cases `glob-dir`, `glob-sibling-ok`, `newline-dir`, `alias-trailing-slashes`, `filesystem-root`.
- [WARNING] `assert len(CASES) >= 14` could not see a new bats case. FIXED: titles parsed from the bats file and mapped one by one; mutation (dropping one mapping) fails the test.
- [INFO] .importlinter hand lists: pinned by test_leaf_contract; no action.
- [INFO] test_stamp exact git message: fails safe; no action.
- [INFO] `0o600` twice in tests: below threshold; no action.

## User Override Decisions

- 2026-12-14, Stephen: "accept, fix the critical and the warnings now". CRITICAL accepted; fixed with all four warnings.

## Lead notes

- codemem resolved stdlib `import secrets` to src/aa_ma/analysis/secrets.py and drew a false component edge; worked around with `os.urandom`. Backlog: codemem stdlib-name resolution.

---

# Milestone 2: `aa-ma-sync` command — post-impl review (§6.8)

- Window: 7412f56a..9ca4776a · Audit-Profile: full · 5 agents, parallel · 2026-12-14
- Verdict: PASS WITH WARNINGS (0 CRITICAL, 13 WARNING, 18 INFO). Every claim below was re-checked by the lead against the code before recording.

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 7 | 6 | WARN |
| security-auditor | 0 | 0 | 5 | PASS |
| tdd-sequence-auditor | 0 | 0 | 0 | PASS (RED 4b13176f before src d5ad2c35; sync.py absent at RED, verified) |
| context7-evidence-auditor | 0 | 0 | 0 | PASS (no dependency change; pyproject +2 lines, uv.lock untouched, verified) |
| future-proofing-auditor | 0 | 6 | 7 | WARN |

## Warnings (lead-verified)

Code review:
1. `sync.py:465` catches Exception only: Ctrl-C during the commit skips rollback.
2. `sync.py:467` short-sha read outside the try: a git error after a landed commit prints `refused`, exit 1.
3. `sync.py:297,398,443` OSError (mkstemp, missing bash, reading saved bytes) escapes `main` as a traceback (verified: `main` catches SyncRefused, GitError only).
4. `sync.py:217` Status line replaced whole: trailing text dropped (verified: `IN_PROGRESS (waiting on X)` -> `- Status: COMPLETE`).
5. `sync.py:131-142` second HTML-comment scanner (spec-mandated); no test pins it to `plan_parsers._strip_html_comments`.
6. `sync.py:368-369` re-implements `gitutil.split_z` (verified, gitutil.py:158).
7. `sync.py:133-142` bare `4`/`3` for `len("<!--")`/`len("-->")`.

Future-proofing (overlapping 5 and 7 omitted):
8. Exit codes 1 and 3 are bare literals.
9. `EVIDENCE_TOKENS` hand-listed; no test ties it to the fence scripts (the five script-written tokens are all present today, verified).
10. Step heading regex not derived from `grammar.CANONICAL_STEP_RE` (fails safe as `unknown step`).
11. Footer format is a third copy (`aa-ma-footer.sh:58`, `aa-ma-commit-signature.sh`); sync commits are not checked by the signature hook.

## Notable INFO

- Security: hook subprocess gets the unscrubbed GIT_* env (commit drops six); Cf/bidi characters (U+200B, U+202E) pass `clean_text`; hook absent -> one notice; `[security-bypass:]` honoured from message (by design).
- Code review: unclosed fence before the heading reports `unknown step` (2.1 deviation); `locate_step`/`live_lines` run more than once; step span ends at any `###`, grammar's at the next step heading.
- Future-proofing: private import `enforce._INVISIBLE_RE`; `_PLACEHOLDER_RE` names no template; docstrings cite plan step letters (a)-(k).

## User override decisions

No CRITICAL findings, so no accept/dispute/defer panel. Stephen chose "Fix now, then approve" for the warnings.

## Resolution (sub-step 2.5)

- RED 5140f384, GREEN 7fad235e (committed by aa-ma-sync itself, through the real security hook).
- All 13 warnings fixed: 1 BaseException rollback then re-raise; 2 short-sha read guarded, exit 0; 3 OSError before write is a refusal, hook that cannot start is a notice; 4 Status value replaced in place (prefix and tail kept); 5 `test_live_lines_agrees_with_grammar_sanitize` over 26 corpus files; 6 `gitutil.split_z`; 7 `_COMMENT_OPEN`/`_COMMENT_CLOSE`; 8 `EXIT_REFUSED`/`EXIT_FAILED`/`_HOOK_BLOCKED`; 9 `test_evidence_tokens_cover_what_the_gate_writes`; 10 `grammar.CANONICAL_STEP_RE`; 11 public `footer()` with `test_footer_matches_aa_ma_footer_sh`.
- INFOs fixed: hook env scrubbed; Unicode Cf refused; unclosed fence before the step refuses with the gate's reason; `_PLACEHOLDER_RE` names its sources.
- INFOs left (context-log 2026-12-14): private `enforce._INVISIBLE_RE` (public would edit a hook-modification file); `###` span boundary; repeated `locate_step`; `_STDERR_FD`; plan step letters in docstrings.
- Re-verified: test_sync 109 passed (3.13 and 3.11); TESTS_VERIFIED passed=2562; IMPACT_VERIFIED unexplained=0.

---

# Milestone 3: Launcher, skill, rule and ADR — §6.8 (2026-12-14)

Audit-Profile `infra`: code-reviewer, security-auditor, future-proofing-auditor (checks #1, #3).
Window 9af03450..93fca69b. Every finding below was re-checked by the lead against the code.

| Agent | CRITICAL | WARNING | INFO |
|-------|:--------:|:-------:|:----:|
| code-reviewer | 0 | 3 | 3 |
| security-auditor | 0 | 0 | 3 |
| future-proofing-auditor | 1 | 2 | 3 |
| **Total** | **1** | **5** | **9** |

## CRITICAL (lead-verified)

- C1 `docs/spec/claude-code-foundations.md:167` says "Two further `hooks/lib/` helpers"; there are four
  (`aa-ma-chart-guard.sh`, `aa-ma-footer.sh`, `aa-ma-log.sh`, `aa-ma-parse.sh`) and `install.sh` links
  all four. Wrong before this window; the M3 edit repeated it. Lead view: a doc-count defect, not a
  code risk; one-word fix.

## Warnings (lead-verified)

- W1 Rollback overclaim: step skill §6.1, ADR-0029 (drivers, consequences) and CHANGELOG promise a
  full restore on any failure; `sync._rollback` restores nothing when HEAD moved or is unreadable
  (sync.py module docstring says so).
- W2 Launcher rc: when uv cannot start `aa-ma-sync`, uv's rc passes through; measured rc 2 for a
  missing entry point, the same as argparse usage. Siblings map "did not run" to 127. Fails closed.
- W3 `tests/test_sync_docs.py` checks README for `aa-ma-sync`, not `sync.py` / `safe_write.py` as plan
  3.1 says. Deliberate (README lists `src/aa_ma` by role), noted in the 3.1 Result Log, not yet in
  context-log.
- W4 Exports-line exit codes (aa-ma-parse.sh:21) unpinned to `sync.EXIT_*`.
- W5 Second step-status list (step skill :115) unpinned to `enforce.STEP_STATUSES`.

## INFO

Flags in the §6.1 comment lines and aa-ma-parse.sh are not checked by the flag test; ADR "only the
named step changed" overstates `_recheck`; test imports private `_parser`; no "never tokens in
evidence" line in §6.1; `test_lib_resolution.bats` hostile-pyproject case lacks `aa_ma_sync`;
macOS `readlink -f` fallback (shared by all launchers, out of scope); ADR ratio wording; dated retro
figures (no watch needed).

## Verdict

BLOCKED pending Stephen's accept/dispute/defer on C1.

## Resolution (sub-step 3.4)

Stephen chose "fix now". RED ac91e6ca, fix 4226781c.

- C1 fixed: foundations spec names all four `hooks/lib` helpers; `test_foundations_names_every_hooks_lib_helper`.
- W1 fixed: HEAD-moved exception in step skill, ADR-0029 and CHANGELOG; pinned per doc.
- W2 fixed: launcher probes `--help` on rc 1/2 and returns 127 when the CLI cannot run; bats case
  with a stub uv; real refusal (1) and usage (2) checked live.
- W3 recorded in context-log (2026-12-14, README check).
- W4, W5 pinned: Exports exit codes against `sync.EXIT_*`; every step-status list in the step skill.
- INFO done: no secrets in `--result`; flag test covers `aa-ma-parse.sh`; hostile-repo case in
  `test_lib_resolution.bats`; ADR re-check and ratio wording. Not done (accepted): private `_parser`
  import in the test; macOS `readlink -f` fallback (shared by all launchers, out of scope).
- Evidence: Test-Command 2579 passed; bats 722/731, the same 9 environmental failures by name.

Verdict after resolution: PASS_WITH_WARNINGS (0 open CRITICAL, 0 open WARNING).
