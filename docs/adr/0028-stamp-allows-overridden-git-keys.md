# 0028. The Git Stamp Allows the Keys It Overrides

**Status:** Implemented (amended 2026-12-08)
**Date:** 2026-12-07
**Deciders:** Ste
**Tags:** `security`, `git`, `codemem`, `analysis`
**Plan:** p1-untrusted-repo-hardening Milestone 3 (M3.1 prototype `prototype/codemem-git-vectors`, M3.2, M3.4).

## Context and Problem Statement

`aa_ma.analysis.stamp` refuses a target repo whose own git config (local, worktree or a
submodule's) sets any key outside `SAFE_GIT_CONFIG`, because four review rounds each found a
key that makes git run a command (filters, diff drivers, `gpg.program`, `core.fsmonitor`, …).
M3 copied the model into codemem (`codemem.safety`). The allowlist also refused repos that set
`core.fsmonitor` or `core.hooksPath` — common in real checkouts — even though every stamp and
codemem git call already overrides those keys at command scope (`GIT_OVERRIDES`). Should a key
we override be a reason to refuse?

## Decision Drivers

- No config-named command may run under an analysis or codemem git call.
- Real repos (hooks managers, fsmonitor daemons, glab clones) should keep full results.
- The allowlist must stay closed: a new key is refused until someone shows it is inert.

## Considered Options

1. **Allow keys in `GIT_OVERRIDES` (`OVERRIDDEN_KEYS`), plus inert `remote.<name>.glab-resolved`** (chosen).
2. Keep refusing them: safe, but refuses common repos for keys that cannot take effect.
3. Switch to a deny-list of command-running keys: rejected, it is what the four review rounds kept breaking.

## Decision Outcome

Option 1. `OVERRIDDEN_KEYS = {k.lower() for k, _ in GIT_OVERRIDES}` is exempt from the
allowlist check in both twins; `glab-resolved` joins `SAFE_GIT_CONFIG`. The M3.1 matrix
measured that `core.fsmonitor` and `log.showSignature` never ran under the override, and
`glab-resolved` names no command. `tests/codemem/test_safety_parity.py` pins the twins together.

## Consequences

- Good: repos with a hooks manager or fsmonitor are analysed instead of refused.
- Bad: the exemption is only as good as the override; dropping a key from `GIT_OVERRIDES` silently
  removes its exemption too (intended: it is derived, not listed twice).
- Neutral: other keys still refuse; `commit.gpgsign` and `core.worktree` keep their M3.1 verdicts.

## Amendment 2026-12-08 — `commit.gpgsign` joins `SAFE_GIT_CONFIG`

`commit.gpgsign` is now accepted by both twins. Only `git commit` signs; neither codemem nor the
stamp ever commits. A fake `gpg` first on PATH never ran under codemem's commits refresh and blame,
and the same fake did run for a real `git commit` (positive control); both are pinned by
`tests/codemem/test_owners.py::test_a_gpgsign_repo_is_served_and_its_git_calls_run_no_gpg`. A
manual run of `aa-ma-analysis stamp` (which runs only `rev-parse`, `config`, `status` and
`symbolic-ref`) on such a repo also left the fake unrun.
`gpg.program` stays refused, so a repo cannot point the signer at its own script. `core.worktree`
keeps its M3.1 verdict.
