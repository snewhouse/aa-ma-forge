# Which refs does a candidate `git push` publish, and can a hook know that without touching the network?

**Created:** 2026-12-21
**Author:** aa-ma-researcher (Claude), for push-gate (`.claude/dev/completed/push-gate/`, design `docs/superpowers/specs/2026-12-21-push-gate-design.md`)
**Reviewed-Through-Date:** 2026-12-21 (local git 2.53.0 and its man pages; git-scm.com git-push page "last updated in 2.55.0"; git source tag v2.53.0)
**Valid-Through:** 2027-Q2 (invalidated by a git upgrade that changes push refspec mapping, `push.default` semantics or the default value, e.g. a Git 3.0 release; re-run the scratch scenarios after any git upgrade)
**Sources:**
- https://git-scm.com/docs/git-push (and local `git-push(1)`, git 2.53.0): DESCRIPTION precedence list, `<refspec>` expansion rules, `--follow-tags`, `--mirror`, `-n/--dry-run`, `--force` note, EXAMPLES, CONFIGURATION `push.*`
- https://git-scm.com/docs/git-config (local `git-config(1)`, git 2.53.0): entries `push.default`, `push.followTags`, `push.autoSetupRemote`, `push.recurseSubmodules`, `remote.pushDefault`, `remote.<name>.push`, `remote.<name>.mirror`, `remote.<name>.pushurl`, `branch.<name>.remote`, `branch.<name>.pushRemote`, `branch.<name>.merge`
- https://git-scm.com/docs/gitrevisions (local `gitrevisions(7)`): `@{push}`
- https://git-scm.com/docs/git-for-each-ref (local man): the `push` atom
- https://github.com/git/git/blob/v2.53.0/builtin/push.c: `set_refspecs`, `refspec_append_mapped`, `setup_default_push_refspecs`, `do_push`, `cmd_push` (mirror), `git_push_config` (followtags). Line numbers not established (fetched via a summariser that could not align the gutter).
- Empirical: throwaway bare remote plus work clone under a session scratch directory (`<scratch>/gitpush/`) (local file paths only, no network), `GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1`, git 2.53.0. All the commands and outputs below come from these runs.

## Answer

All four candidate forms can publish something other than "the current branch → the same-named branch on origin" under some config. The flags are `-q` and `-u`/`--set-upstream`. A bare `git push` or `git push origin` pushes **`main` and every other matching branch** under `push.default=matching` or a wildcard `remote.origin.push`, and pushes **feat → main** under `push.default=upstream`. `git push origin <branch>` is also remapped by `remote.origin.push` and by `push.default=upstream` (git source; not in the man page). `git push origin HEAD` was **never** remapped to another name in these tests. It is the most robust form, though `push.followTags`, `push.recurseSubmodules`/`submodule.recurse`, multiple `remote.origin.pushurl` and `remote.origin.mirror` can still add to what it publishes or where it goes.

There is no read-only, network-free oracle. `git push --dry-run` connects to the remote and runs the repo's `pre-push` hook. `@{push}` and `%(push)` report a single ref and get `matching`, wildcard and mirror cases wrong. A hook therefore has to read a fixed set of config keys and fail closed (ask). The rule set is at the end of the Evidence section.

## Evidence

Test fixture (all scenarios start from a fresh copy). The remote has `main` and `other` at `c0`. Locally, `main` and `other` are each one commit ahead, and the current branch `feat` is new (no upstream) with annotated tag `v9` and lightweight tag `light` on its tip. Remote refs before each push: `refs/heads/main e68cc4a`, `refs/heads/other e68cc4a`. All pushes used `--porcelain` so the exact `src:dst` pairs are visible.

### Q1. Which refs does each form push?

**Doc rules.**
- Refs to push are chosen "in order of precedence: 1. the `<refspec>` argument(s) … or `--all`, `--mirror`, `--tags`; 2. the `remote.<name>.push` configuration …; 3. the `push.default` configuration" (git-push DESCRIPTION, https://git-scm.com/docs/git-push).
- "`<src>` without a `:<dst>` means to update the same ref as the `<src>`, unless the `remote.<repository>.push` configuration specifies a different `<dst>`" (git-push `<refspec>`).
- `push.default` values (git-config `push.default`):
  - `nothing`: error out.
  - `current`: same name.
  - `upstream`: "push the current branch back to the branch whose changes are usually integrated into the current branch (`@{upstream}`)".
  - `simple`: same name, and in a central workflow the upstream must have the same name. This is the default since Git 2.0.
  - `matching`: "push all branches having the same name on both ends".
- Remote selection for a bare `git push`: `branch.<name>.pushRemote` > `remote.pushDefault` > `branch.<name>.remote` > `origin` (git-config `branch.<name>.remote`, `branch.<name>.pushRemote`, `remote.pushDefault`; git-push "defaults to the upstream for the current branch, or `origin`").
- `git push origin HEAD`: "A handy way to push the current branch to the same name on the remote" (git-push EXAMPLES).
- Source: `set_refspecs` sends each bare (no `:`) refspec that matches exactly one local ref through `refspec_append_mapped`. That function first looks the ref up in `remote->push` (`refspec_find_match(&remote->push, …)`), then `if (push_default == PUSH_DEFAULT_UPSTREAM && …)` maps it to the branch's merge ref (https://github.com/git/git/blob/v2.53.0/builtin/push.c). `HEAD` is not a local branch ref, so it falls through to the literal `refspec_append` (consistent with the U3, R4 and R8 results below; the inference from source is not separately established). `setup_default_push_refspecs` appends `":"` for matching mode.

**Empirical results** (on `feat`; "pushed" is copied from the `--porcelain` output):

| ID | Config | Command | Pushed |
|---|---|---|---|
| A1 | none (simple) | `git push` | `fatal: The current branch feat has no upstream branch.` (nothing) |
| A2 | none | `git push origin` | same fatal (nothing) |
| A3 | none | `git push origin HEAD` | `HEAD:refs/heads/feat [new branch]` |
| A4 | none | `git push origin feat` | `refs/heads/feat:refs/heads/feat [new branch]` |
| **B1** | `push.default=matching` | `git push` | **`refs/heads/main:refs/heads/main e68cc4a..338e8f3`, `refs/heads/other:refs/heads/other e68cc4a..daa2fef`** |
| **B2** | `push.default=matching` | `git push origin` | **same as B1 (main + other)** |
| B3 | `push.default=matching` | `git push origin HEAD` | `HEAD:refs/heads/feat` only |
| C1 | `push.default=current` | `git push` | `refs/heads/feat:refs/heads/feat` |
| N1 | `push.default=nothing` | `git push origin` | `fatal: You didn't specify any refspecs to push, and push.default is "nothing".` |
| **U1** | `push.default=upstream`, feat tracks `origin/main` | `git push` | **`refs/heads/feat:refs/heads/main e68cc4a..ce2957f`** |
| **U2** | same | `git push origin` | **`refs/heads/feat:refs/heads/main`** |
| U3 | same | `git push origin HEAD` | `HEAD:refs/heads/feat` (not remapped) |
| **U4** | same | `git push origin feat` | **`refs/heads/feat:refs/heads/main e68cc4a..ce2957f`** |
| S1 | simple, feat tracks `origin/main` | `git push` | `fatal: The upstream branch of your current branch does not match the name of your current branch.` |
| S2 | simple, tracks `origin/main`, `branch.feat.pushRemote=origin` | `git push` | same fatal |
| U5 | simple, tracks `origin/main` | `git push origin feat` | `refs/heads/feat:refs/heads/feat` |
| **R1** | `remote.origin.push=refs/heads/*:refs/heads/*` | `git push origin` | **main, other, feat** |
| **R2** | same | `git push` | **main, other, feat** |
| **R3** | `remote.origin.push=refs/heads/feat:refs/heads/main` | `git push origin feat` | **`refs/heads/feat:refs/heads/main`** |
| R4 | same | `git push origin HEAD` | `HEAD:refs/heads/feat` (not remapped) |
| R5 | `remote.origin.push=refs/heads/*:refs/heads/x/*` | `git push origin feat` | `refs/heads/feat:refs/heads/x/feat` |
| **R6** | `remote.origin.push=HEAD:refs/heads/main` | `git push origin` | **`HEAD:refs/heads/main e68cc4a..ce2957f`** |
| R7 | `remote.origin.push=refs/tags/*` | `git push origin` | `refs/tags/light`, `refs/tags/v9` (tags only) |
| R8 | `remote.origin.push=HEAD:refs/heads/main` | `git push origin HEAD` | `HEAD:refs/heads/feat` (not remapped) |
| R9 | same | `git push origin feat` | `refs/heads/feat:refs/heads/feat` (src `feat` ≠ config src `HEAD`) |
| P1 | `push.default=current`, `remote.pushDefault=fork` | `git push` | `To …/fork.git … refs/heads/feat:refs/heads/feat` (went to **fork**, not origin) |
| P2 | `push.default=current`, `branch.feat.pushRemote=fork` | `git push` | went to **fork** |
| P3 | `branch.feat.pushRemote=fork` | `git push origin HEAD` | went to origin (an explicit remote wins) |
| AS1 | `push.autoSetupRemote=true` | `git push` | `refs/heads/feat:refs/heads/feat`, `branch 'feat' set up to track 'origin/feat'.` |
| AM1 | local tag also named `feat` | `git push origin feat` | `error: src refspec feat matches more than one` (nothing) |
| AM2 | same | `git push origin HEAD` | `HEAD:refs/heads/feat` |
| RT1/RT2 | remote has `refs/tags/feat`, no branch | `git push origin HEAD` / `feat` | both `…:refs/heads/feat [new branch]` |
| D1 | detached HEAD | `git push origin HEAD` | `error: The destination you provided is not a full refname` (nothing) |
| D2 | detached, `push.default=current` | `git push` | `fatal: You are not currently on a branch.` |
| Uu | none | `git push -q -u origin HEAD` | remote gets `refs/heads/feat`; config gets `branch.feat.remote origin`, `branch.feat.merge refs/heads/feat` |
| GC1 | none, run from another cwd | `git -C <work> push origin HEAD` | `HEAD:refs/heads/feat` (uses `<work>`'s repo and HEAD) |
| **PL2** | current branch named `+x`, local branch `x` exists | `git push origin +x` | **`refs/heads/x:refs/heads/x`**: a forced push of a *different* branch. `git check-ref-format --branch '+x'` accepts the name. |

Direct answers:
- **Can a bare `git push` or `git push origin` push `main`, or several branches, while on a feature branch?** Yes: B1 and B2 (`matching`), R1 and R2 (wildcard `remote.origin.push`), U1 and U2 (`upstream` → `main`), R6 (`HEAD:refs/heads/main` in `remote.origin.push`). A bare `git push` can also go to a remote other than origin (P1, P2).
- **Can `git push origin HEAD` push to a differently named remote branch?** Not under any config tested: U3, R4, R8, B3 and P3 all gave `HEAD:refs/heads/feat`. Its known failure modes are extra pushes (tags, submodules, extra URLs; see Q2), a fatal error in detached HEAD (D1), and a refusal under `remote.origin.mirror` (M3).
- **Can `git push origin <current-branch>` go elsewhere?** Yes: R3 and R5 (`remote.origin.push`), U4 (`push.default=upstream`; this comes from the `refspec_append_mapped` source path and is not stated in the git-push `<refspec>` text), and PL2 (a branch name starting with `+`).

### Q2. Tags and other widening config

- `--follow-tags` doc: "also push annotated tags in `refs/tags` that are missing from the remote but are pointing at commit-ish that are reachable from the refs being pushed". The git-config entry `push.followTags` reads: "If set to true, enable `--follow-tags` option by default. You may override … by specifying `--no-follow-tags`." In source, `git_push_config` sets `TRANSPORT_PUSH_FOLLOW_TAGS` from `push.followtags` (builtin/push.c v2.53.0).
  - T1 `push.followTags=true`, `git push origin HEAD` → `HEAD:refs/heads/feat [new branch]` **and `refs/tags/v9:refs/tags/v9 [new tag]`**.
  - T2 (`git push origin feat`) and T3 (`push.default=current`, `git push`) also published `v9`. The lightweight tag `light` was not pushed. T4 with `--no-follow-tags` published the branch only.
  - **So yes, the config alone makes every candidate form publish annotated tags.**
- `remote.<name>.mirror`: "pushing to this remote will automatically behave as if the `--mirror` option was given" (git-config). `--mirror` pushes "all refs under `refs/`", force-updates, and deletes remote refs that no longer exist locally (git-push `--mirror`). In source, `cmd_push` sets `TRANSPORT_PUSH_MIRROR|TRANSPORT_PUSH_FORCE` when `remote->mirror` (builtin/push.c).
  - M1 (`git push origin`) and M2 (`git push`) pushed **main, other, feat, `refs/remotes/origin/*`, `refs/tags/light`, `refs/tags/v9`**.
  - M3 (`origin HEAD`) and M4 (`origin feat`) failed with `fatal: --mirror can't be combined with refspecs`.
- `push.recurseSubmodules` (`on-demand`/`only`), or `submodule.recurse=true` when that is unset (git-push CONFIGURATION `push.recurseSubmodules`):
  - SM1c `push.recurseSubmodules=on-demand`, `git push origin HEAD` → `Pushing submodule 'sub'` / `To …/sub.git * [new branch] HEAD -> feat`, then the superproject push. **This publishes to a second repository.**
  - SM2b `submodule.recurse=true` alone did the same.
  - When the submodule was not on a same-named branch, the push failed instead (`fatal: HEAD does not match the named branch in the superproject`).
- `remote.<name>.pushurl`: "A configured remote can have multiple push URLs; in this case a push goes to all of them" (git-config). P4, with two `remote.origin.pushurl` values, gave `git push origin HEAD` → `To …/remote.git` **and** `To …/fork.git`, each with `HEAD:refs/heads/feat`. This widens the destination, not the refs.
- `push.autoSetupRemote`: "assume `--set-upstream` on default push when no upstream tracking exists … takes effect with push.default options simple, upstream, and current" (git-config). AS1 pushed only feat → feat. It does **not** widen the refs; it only writes `branch.feat.*` config.
- The `--force` doc warns that force "applies to all the refs that are pushed … with push.default set to matching or with multiple push destinations configured with `remote.<name>.push`" (git-push `-f`). Mirror implies force (source above).
- `push.pushOption`, `push.gpgSign`, `push.negotiate`, `push.useBitmaps` and `push.useForceIfIncludes` change transport behaviour, not which refs are pushed (git-push CONFIGURATION text). `push.useForceIfIncludes` only matters with `--force-with-lease`, which is not a candidate flag. None of these were tested empirically.

### Q3. A read-only, network-free way to compute what would be published?

- **`git push --dry-run` is not network-free.** The doc says only "Do everything except actually send the updates" (git-push `-n`). DR1 with `GIT_TRACE=1` shows `trace: run_command: … 'git-receive-pack '…/DR1/remote.git''`, so it opens the transport and reads the remote's ref advertisement. For a real `origin` that means SSH or HTTPS, credentials and latency. DR2, with a missing remote path, failed `fatal: '…/missing.git' does not appear to be a git repository … Could not read from remote repository.` (exit 128). **DR3: it runs the repo's `pre-push` hook** (`pre-push ran: origin …/remote.git`) unless `--no-verify` is passed. A PreToolUse hook that dry-runs would execute repo-controlled code. Dry-run output is exact, though (DR4 under `matching` listed `main` and `other`).
- **`@{push}` / `%(push)` are local but incomplete.** gitrevisions: `@{push}` "reports the branch 'where we would push to' if git push were run while branchname was checked out". `git for-each-ref --format='%(push) %(push:remotename) %(push:remoteref)' refs/heads/feat` returned these:

  | Config | `%(push)` | Real push |
  |---|---|---|
  | `matching` | `refs/remotes/origin/feat` | main + other (B1): **wrong** |
  | `remote.origin.push=refs/heads/*:refs/heads/*` | `refs/remotes/origin/feat` | all branches (R1): **wrong** |
  | `remote.origin.mirror=true` | `refs/remotes/origin/feat` | all refs (M1): **wrong** |
  | `push.followTags=true` | `refs/remotes/origin/feat` | feat + v9 (T3): incomplete |
  | `upstream`, tracks origin/main | `refs/remotes/origin/main` | feat → main (U1): correct |
  | `remote.origin.push=refs/heads/feat:refs/heads/main` | `refs/remotes/origin/main`, remoteref `refs/heads/main` | correct |
  | default, no upstream | empty | error (A1) |

  `git rev-parse @{push}` also failed with `unknown revision` whenever the tracking ref did not exist locally. Conclusion: it can be used to *detect* some unsafe cases, never to *prove* safety.
- **`matching` depends on remote state** (which branches exist "on both ends"), so it cannot be computed locally. The `refs/remotes/origin/*` copies may be stale. That case therefore has to ask.
- **`git config` behaviour, measured.**
  - `--get` on a multi-valued key returned the last value with exit 0, so use `--get-all` for `remote.origin.push` and `remote.origin.pushurl`.
  - An unset key gives exit 1.
  - `--type=bool` normalises `yes` to `true`, and a bad value gives `fatal: bad boolean config value 'maybe'` with exit 128. Any exit other than 0 or 1 should mean "ask".
  - Keys are case-insensitive: setting `PUSH.FollowTags` was read back by `--get push.followtags`.

**Minimal rule set (allow only if all of these hold, otherwise ask).** D is the `-C` directory or the cwd. Run every read as `git -C D …`.

1. `B=$(git -C D symbolic-ref --short -q HEAD)` succeeds (not detached; D1, D2), B is not the default branch, and B does not start with `+` (PL2). A conservative allowlist regex for B is the simplest guard.
2. `remote.origin.mirror` is unset or false (M1, M2).
3. `remote.origin.push` has no values (R1–R7). If set at all, ask. This is the simplest rule; the HEAD form is in fact immune (R4, R8).
4. `push.followTags` (with `--type=bool`) is not true (T1–T3).
5. `push.recurseSubmodules` is unset, `no` or `check`, and `submodule.recurse` is not true (SM1c, SM2b). `check` refuses rather than pushes, per the doc; this was not tested.
6. `remote.origin.pushurl` has at most one value (P4). `url.<base>.pushInsteadOf` rewriting was not tested (see Not pursued).
7. Bare forms only (`git push`, `git push origin`):
   - For `git push`, the push remote resolves to `origin`: the first set value of `branch.B.pushRemote`, then `remote.pushDefault`, then `branch.B.remote` is `origin` or none is set (P1, P2).
   - `push.default` is unset, `simple` or `current`, **or** it is `upstream`/`tracking` and `branch.B.merge` is unset or equals `refs/heads/B`. `matching` always asks (B1, B2, U1, U2).
8. `git push origin B` form: if `push.default` is `upstream`/`tracking`, require `branch.B.merge` to be unset or equal to `refs/heads/B` (U4). Rule 3 covers R3.
9. `git push origin HEAD` form: needs only rules 1–6 (U3, R4, R8, B3, P3 show no remapping).
10. `-q` and `-u`/`--set-upstream` do not change the refs pushed (Uu). `-u` writes `branch.B.remote`/`branch.B.merge` to local config.

Simplest safe subset, if the parser should stay small: allow only `git push [-q] [-u|--set-upstream] origin HEAD` plus rules 1–6, and ask for every other form. Rules 7–8 exist only to keep the bare and `<branch>` forms.

## Not pursued

- `url.<base>.pushInsteadOf` / `url.<base>.insteadOf` rewriting the push URL of `origin`: a destination question, not tested.
- Whether `origin`'s URL points at the expected host (a hook could pin it): outside the question.
- Environment-injected config (`GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT/KEY/VALUE`, `GIT_DIR`) differing between the hook's process and the Bash tool's process: not established.
- `include.path` / `includeIf` and worktree-specific config (`extensions.worktreeConfig`): assumed handled by `git -C D config`, not tested.
- `push.recurseSubmodules=check` and `only` values: doc read only, not run.
- Exact line numbers in `builtin/push.c` v2.53.0: raw GitHub fetch failed (TLS errors from sandbox curl and WebFetch); only function-level cites.
- Context7 git docs: no Context7 tool was available in this session; git-scm.com and the local 2.53.0 man pages were used instead.
- Whether a `pre-push` hook can be relied on as a second layer: out of scope (the design doc rejects it).
- Branch names that need shell quoting, or that collide with the `tag` keyword (`git push origin tag`): parser concern, not tested.
