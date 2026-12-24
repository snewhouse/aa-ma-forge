# Impl Review Report: push-gate / Milestone 1
Generated: 2026-12-22T14:37:16Z | Audit-Profile: docs-only | Budget: normal

## Summary
- CRITICAL: 0 findings (0 accepted, 0 disputed, 0 deferred)
- WARNING: 0 findings
- INFO: 5 findings
- Overall: PASS

Window: 3ff9c0d9 (merge-base with origin/main) .. ef7aab13. Changed non-AA-MA files: CONTEXT.md,
docs/superpowers/specs/2026-12-21-push-gate-design.md, docs/research/push-gate-*.md (3).
Agents run (docs-only matrix): future-proofing-auditor, check #1 only. code-reviewer,
security-auditor, tdd-sequence-auditor and context7-evidence-auditor are not in the docs-only slate.

---

## Code Review (code-reviewer agent)

Not run: Audit-Profile docs-only. §6.3 predicted-vs-actual listed 4 UNPREDICTED paths
(3 docs/research/push-gate-*.md, reports/audit-2026-12-21.md); each has an `Impact-Explained:`
line in the Milestone 1 block, and fence 4 recorded unexplained=0.

---

## Security (security-auditor agent)

Not run: Audit-Profile docs-only. Mechanical pre-check (security-static-check.sh): PASS on every commit.

---

## TDD Sequence (tdd-sequence-auditor agent)

### Verdict: WAIVED (TDD-Waiver: prototype; no src/ or tests/ change in the window)

---

## External Library Evidence (context7-evidence-auditor agent)

Not run: Audit-Profile docs-only; no dependency change on this branch (uv.lock change came from main, #142).

---

## Future-Proofing (future-proofing-auditor agent, check #1)

Source of truth: 10 top-level `claude-code/hooks/*.sh` at ef7aab13 (counted as `tests/test_doc_counts.py:50-52`
does). Every hook-count claim (CLAUDE.md:58, README.md:383, SECURITY.md:14, docs/spec/claude-code-foundations.md:172)
says 10. No added line carries a count that is already wrong.

- [INFO] hardcoded count: docs/superpowers/specs/2026-12-21-push-gate-design.md:59 — "Hook count 10 → 11 in the five count docs"; correct today, superseded in-line by A5; a dated planned change, not a live claim.
- [INFO] line pins: spec:86-89 (A5) — pins the four count sites by line number (all correct at head) and lists `tests/test_doc_counts.py` among "four docs". M2 should find the sites by the test's patterns (`\b(\d+) hooks\b`, `Hooks \((\d+)\)`), not the line numbers.
- [INFO] dangling line pin: spec:89 — "`CLAUDE.md:172` carries no count"; CLAUDE.md has 166 lines (verified). Meaning holds (only :58 carries the count); leftover of the R2 mis-cite.
- [INFO] line pins: spec:51 — `tests/skills/test_model_invocation_list.py:37` and `TODOS.md:34`, both correct at head; will drift on edit.
- [INFO] ordinal collision: spec:113 "(rule 7, as `sdm.sh` checks)" is the plan's push URL = fetch URL rule, not research item 7 (bare forms); reference.md:70 separates them, the spec does not.

Not flagged: version pins and counts in the three research docs (dated snapshots with Reviewed-Through-Date / Valid-Through); CONTEXT.md has no counts.

---

## User Override Decisions

None (no CRITICAL findings).

## Follow-up

The INFO line pins in the spec matter to Milestone 2 (doc-count edits): M2 locates count sites by the
`tests/test_doc_counts.py` patterns and re-reads each cited line before editing. No change to the spec now:
it is the approved design record.

---

# Impl Review Report: push-gate / Milestone 2
Generated: 2026-12-22 | Audit-Profile: full | Window: 3ff9c0d9..562ca5bf | Budget: normal

## Summary

| Agent                     | CRITICAL | HIGH | WARNING | INFO | Verdict |
|---------------------------|:--------:|:----:|:-------:|:----:|---------|
| code-reviewer             | 0 | 0 | 5 | 6 | PASS_WITH_WARNINGS |
| security-auditor          | 0 | 1 | 3 | 2 | HIGH fixed (fafc8b85) |
| tdd-sequence-auditor      | 0 | 0 | 2 | 2 | PASS |
| context7-evidence-auditor | 0 | 0 | 0 | 0 | PASS |
| future-proofing-auditor   | 0 | 0 | 1 | 10 | PASS_WITH_WARNINGS |
| TOTAL                     | 0 | 1 | 11 | 20 | PASS_WITH_WARNINGS (HIGH fixed) |

Triage under plan decision 1 (accident-only) and the L-060 stop rule: reproduce, fix plausible forms or anything that allows, list the rest.

## Code Review (code-reviewer agent)
- WARNING aa-ma-session-start.sh:45 — an unreadable settings file prints "CLAUDE_AUTOPILOT is set in <file>" (status mode reports `ignored <file>` for both causes); the gate still asks.
- WARNING push-gate.sh:901 — `settings_env_set` docstring says rc 2 on a failed read; the body returns only 0/1, so callers' `*) return 2` arms are unreachable.
- WARNING push-gate.sh:137, :388, :657 — bare limits 300 (heredoc look-ahead), 3 (alias hops), 64 (expansion rounds) without names or reasons; all fail safe.
- WARNING tests/skills/test_model_invocation_list.py:37-40, :46-57 — the sole-dev-merge rule is stated in two tests.
- WARNING docs/spec/aa-ma-specification.md:625 — "disables all AA-MA hooks except push-gate (…) and gate enforcement" reads as the opposite; README.md:383/:385 repeat the parenthetical.
- INFO push-gate.sh:795 — the comment "as aa-ma-commit-signature.sh does" adds a false `@hook` edge to the plugin surface.
- INFO context-log.md:140 — the spec E1 line needed no edit (it names no glab verbs); not recorded.
- INFO unpredicted: CONTEXT.md and 3 research docs (planning commits, before M2); docs/lessons.md (stop rule, L-083 repeat); reports/audit-2026-12-21.md (untracked by Ste's instruction).
- Mandatory patterns: scope clean, no new duplication, no output regression, no dead code.

## Security (security-auditor agent)
- HIGH push-gate.sh:296 — `split_segments … strict` splits at every `{`/`}`, so `gh api repos/{owner}/{repo}/pulls/12/merge -X PUT` (and `-f`, `--method`, `-X DELETE` after a placeholder path) gets no decision. Reproduced by the lead at 562ca5bf. gh's documented placeholder syntax, used in this repo (TODOS.md:1139); no soft_deny backstop.
- WARNING push-gate.sh:851 / src/aa_ma/secret_patterns.tsv — `twine upload -p pypi-…` logs the token unmasked (no `pypi-` or short `-p` rule); hooks.log is 0600.
- WARNING push-gate.sh:497 — `gh run rerun` gets no decision; research classifies it "YES (indirect)" like `gh workflow run`.
- WARNING push-gate.sh:384-418 — `git subtree push` gets no decision.
- INFO no decision and not in the not-caught list: `podman push`, `git lfs push`.
- INFO Autopilot default branch from local `refs/remotes/origin/HEAD` (stale after a server rename); server protection backstops it.
- Clean: allow path held (forms, `-C` other clone, settings-file cases); ~110 plausible forms ask; output always one object via `jq --arg`; 16 KiB inputs 0.04-0.59 s.

## TDD Sequence (tdd-sequence-auditor agent)
### Verdict: PASS
- First tests/ commit b88ec72b precedes first hook commit 719d1e2f by 12 m 37 s; 9 RED commits, each tests-only and before its fix.
- WARNING 38c37760 broke an existing guard (tests/hooks/ruff-format.bats ENXIO) until 38fb6d5d; recorded as an L-083 repeat (9a392ec8).
- WARNING b2862d10 rewrote the expectation of "AP: -C d;x" (ask → no decision, never allow) inside the fix commit.
- INFO the continuation RED (e8682248) went green inside b2862d10; INFO 719d1e2f also adjusted test guards (awk regex, nojq PATH tools, model-invocation test).

## External Library Evidence (context7-evidence-auditor agent)
- PASS: no PyPI change, no major bump, no new runtime tool (bash, jq, git, coreutils already used by hooks).

## Future-Proofing (future-proofing-auditor agent)
- WARNING push-gate.sh:36-37 — the cap rationale cites the 0.28 s bare-loop probe; the hook's measured worst case at the cap is ~1 s and quadratic, so raising the cap on that figure could pass the 5 s timeout.
- INFO "11 hooks" counts current and guarded by tests/test_doc_counts.py (7 passed); name lists in SECURITY.md:14, CLAUDE.md:58-61, foundations table unguarded; the publisher list repeated in 4 places; header "5 s" duplicates install-lib row; limits 300, 3, 64, PG_MIB unnamed; test rows hardcode the cap; `median_ms` ties index 10 to 20 runs.

## User Override Decisions
- No CRITICAL, so no per-finding panel. Ste's triage panel (2026-12-22): "Fix HIGH + small set (Recommended)"; `gh run rerun`: "Gate it: ask (Recommended)".
- Fixed: the HIGH (brace split), gh run rerun, pypi/npm masks (+ report gate, contract), session-start wording, cap/docstring/helper comments, spec and README wording, not-caught additions. RED commit (tests only), then fafc8b85.
- Recorded without change: TDD WARNING 1 (L-083 repeat), TDD WARNING 2 (context-log:147), code-reviewer E1 note, unpredicted files (all explained in tasks.md).

## Follow-up
- TODOS "push-gate: §6.8 review INFO deferred": named limits, hook-list name test, derived cap values in tests, publisher list in 4 places, header timeout duplicate, local origin/HEAD.

---

# Impl Review Report: push-gate / Milestone 3
Generated: 2026-12-24T09:21:06+00:00 | Audit-Profile: full | Budget: normal

## Summary
- CRITICAL: 0 findings (0 accepted, 0 disputed, 0 deferred)
- WARNING: 3 findings (2 distinct; both fixed at ef9d1368)
- INFO: 9 findings
- Overall: PASS_WITH_WARNINGS

Window: 09279054 (merge-base with origin/main) .. 10cdef2d. The milestone's earlier code was reviewed
before it merged: Step 3.8 (code-reviewer 0/0/2/4, security-auditor 0/0/2/5) and PR #145 round 1 (0/0/2/5).

## Code Review (code-reviewer agent)
- [WARNING] an sk- key highlighted by `grep --color=always` (`ESC[01;31m ESC[K` before it) is not a hit — private_terms.py `_SK_START`. Fixed RED-first at ef9d1368.
- [WARNING] the module docstring lacked the new `allowed=K` key. Fixed at ef9d1368.
- [INFO] ×4: the four UNPREDICTED files are missed impact of the PR #145 follow-up, not scope creep; each has an Impact-Explained line.
- `sdm.sh` is the only parser of the summary line; a run with allowed credential hits cannot be reported as clean.

## Security (security-auditor agent)
- [WARNING] the same `grep --color` gap. Fixed at ef9d1368.
- [INFO] rarer escapes before a key are missed. Filed in TODOS (PR #145 notes).
- [INFO] `%desk-…` and `\xdesk-…` slugs of 32+ characters are false hits (a block, never a leak). Filed with it.
- No unredacted token in the new output; the override cannot let a hit through unseen; the PR body never gets the override.

## TDD Sequence (tdd-sequence-auditor agent)
### Verdict: PASS
- 69a5ddd0 (tests) before 81218a29; ccc9a4b8 (tests) before 2b46db2e. The §6.8 fix ef9d1368 also has its RED commit as direct parent.

## External Library Evidence (context7-evidence-auditor agent)
- No new dependency and no major version bump: nothing required.

## Future-Proofing (future-proofing-auditor agent)
- [INFO] "12 token rules" in TODOS.md would go stale. Fixed.
- [INFO] the fake-token builder appears three times in ship.bats. Acknowledged.
- [INFO] the `_summary` docstring's "sdm.sh parses every key" is true today and not pinned by a test. Acknowledged.

## User Override Decisions
None: no CRITICAL finding.
