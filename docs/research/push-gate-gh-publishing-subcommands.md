# Which gh subcommands and `gh api` calls publish to GitHub (write refs, tags, releases, or merge)?

**Created:** 2026-12-21
**Author:** aa-ma-researcher (Claude), for push-gate plan
**Reviewed-Through-Date:** 2026-12-21 (local gh 2.46.0 `--help`; cli/cli source at tag `v2.46.0` and `trunk`; docs.github.com REST and GraphQL reference; all fetched on this date)
**Valid-Through:** 2027-Q1, or sooner if the installed gh leaves 2.46.0 (`gh version 2.46.0 (2025-12-13 Ubuntu 2.46.0-4)`). Upstream is at 2.108.0, which adds `pr update-branch` and `pr revert`. GitHub adding new REST or GraphQL write endpoints would also invalidate this.
**Sources:**
- local `gh <cmd> --help`, gh 2.46.0 (`/usr/bin/gh`): the help text for each subcommand in the table, and the "Help" column cites line numbers in that text
- https://github.com/cli/cli/blob/v2.46.0/pkg/cmd/api/api.go , https://github.com/cli/cli/blob/trunk/pkg/cmd/api/api.go: how `gh api` picks the HTTP method
- https://github.com/cli/cli/blob/v2.46.0/pkg/cmd/pr/create/create.go: when `pr create` pushes, prompts, forks, or aborts when not on a TTY
- https://github.com/cli/cli/blob/trunk/pkg/cmd/repo/sync/sync.go , https://github.com/cli/cli/blob/trunk/pkg/cmd/repo/sync/http.go: `repo sync` in local mode and in remote mode
- https://github.com/cli/cli/blob/trunk/pkg/cmd/pr/checkout/checkout.go: the git commands `pr checkout` runs (none of them push)
- https://github.com/cli/cli/blob/trunk/pkg/cmd/pr/merge/merge.go , https://github.com/cli/cli/blob/trunk/pkg/cmd/pr/merge/http.go: the merge, auto-merge and merge-queue mutations, and how the remote branch is deleted
- https://github.com/cli/cli/blob/trunk/pkg/cmd/pr/update-branch/update_branch.go , https://cli.github.com/manual/gh_pr_update-branch: `pr update-branch` (not in 2.46.0)
- https://github.com/cli/cli/blob/trunk/pkg/cmd/pr/revert/revert.go , https://cli.github.com/manual/gh_pr_revert: `pr revert` (not in 2.46.0)
- https://github.com/cli/cli/blob/trunk/pkg/cmd/repo/create/create.go: `repo create --push` runs `git push`
- https://github.com/cli/cli/blob/trunk/pkg/cmd/release/create/create.go , https://github.com/cli/cli/blob/trunk/pkg/cmd/release/delete/delete.go: the release tag is created server-side, and `--cleanup-tag` deletes the ref
- https://github.com/cli/cli/blob/trunk/pkg/cmd/alias/set/set.go , https://github.com/cli/cli/blob/trunk/api/queries_branch_issue_reference.go: alias rules, and `CreateLinkedBranch` (used by `issue develop`)
- https://github.com/cli/cli/releases/latest: the latest upstream is 2.108.0
- https://docs.github.com/en/rest/git/refs , https://docs.github.com/en/rest/branches/branches , https://docs.github.com/en/rest/pulls/pulls , https://docs.github.com/en/rest/repos/contents , https://docs.github.com/en/rest/releases/releases: REST endpoints that write
- https://docs.github.com/en/graphql/reference/pulls , https://docs.github.com/en/graphql/reference/git , https://docs.github.com/en/graphql/reference/branches , https://docs.github.com/en/graphql/reference/commits: GraphQL mutations that write
- `docs/superpowers/specs/2026-12-21-push-gate-design.md:47` , `:52`: the current gated set and the quote-strip matching rule that the findings are checked against

## Answer
Besides `gh pr merge`, `gh api …/merge` and `gh release create`, these gh 2.46.0 subcommands also write a ref or merge on the remote:
- `gh pr create` pushes the current branch (`HEAD:refs/heads/<b>`) when it is not yet on a remote and `--head` is absent. It does this only after an interactive prompt, and it may fork first. When it cannot prompt, it aborts instead of pushing.
- `gh repo create --source … --push` runs `git push`.
- `gh repo sync <owner/repo>` updates a remote branch, by POST `merge-upstream` or by PATCH `git/refs` (with `--force`, a force update).
- `gh pr close -d` deletes the remote branch.
- `gh issue develop` creates a remote branch.
- `gh release edit`, `upload`, `delete` (and `--cleanup-tag`, which deletes the tag ref) and `delete-asset` all write.
- `gh repo edit --default-branch` changes the default branch.
- Newer gh adds two more: `pr update-branch` (a server-side merge or rebase) and `pr revert` (a new branch and PR).

`gh api` uses GET unless one of these is given: `-X/--method`, a `-f/-F` field, or `--input`, which switch it to POST. `gh api graphql` therefore always POSTs, and the name of its mutation (`mergePullRequest`, `updateRef`, `createCommitOnBranch`, …) sits inside a quoted `query=` value. The design's quote-strip rule removes that value, so these mutations would not be gated.

## Evidence

### 1. Subcommand table (gh 2.46.0 unless marked)

| Subcommand | Writes to remote? | What | Citation |
|---|---|---|---|
| `gh pr merge` (already gated) | YES | GraphQL `mergePullRequest`. With `--auto`, or when a merge queue is required and `--admin` is absent, it sends `enablePullRequestAutoMerge` (`payload.auto = true`), so the server merges later. `-d` deletes the remote branch through `api.BranchDeleteRemote`, except for auto-merge and cross-repo PRs. It never runs `git push`. Locally it runs checkout, pull and `branch -D`. | trunk `pkg/cmd/pr/merge/http.go`, `merge.go`; help lines 6-9, 18, 21 |
| `gh pr merge --disable-auto` | YES (PR state only) | GraphQL `disablePullRequestAutoMerge`. No ref is written. | trunk `pkg/cmd/pr/merge/http.go` |
| `gh pr create` | CONDITIONAL | Pushes only when `--head` is empty **and** no remote-tracking ref equals HEAD's commit (`determineTrackingBranch` compares hashes). On a TTY it prompts "Where should we push the '%s' branch?" and offers the pushable remotes, "Create a fork of …", "Skip pushing the branch" or "Cancel". Without a TTY (`!opts.IO.CanPrompt()`) it prints `aborted: you must first push the current branch to a remote, or use the --head flag` and returns SilentError, so **there is no silent push off a TTY**. `handlePush` runs `api.ForkRepo` (if fork was chosen) and then `gitClient.Push(remote, "HEAD:refs/heads/<branch>")`, with up to 3 retries after a fork. It always creates the PR (POST). | v2.46.0 `pkg/cmd/pr/create/create.go` (`NewCreateContext`, `determineTrackingBranch`, `handlePush`); help lines 3-5 |
| `gh pr create --dry-run` | CONDITIONAL | Help: "Print details instead of creating the PR. May still push git changes." On trunk, `handlePush` is called on the dry-run path without a `DryRun` check. | help line 36; trunk `pkg/cmd/pr/create/create.go` |
| `gh pr create --head <b>` | NO push (creates the PR) | Help: "Use `--head` to explicitly skip any forking or pushing behavior". | help line 5; v2.46.0 `create.go` (`isPushEnabled` is set only when head is empty) |
| `gh pr update-branch` (not in 2.46.0) | YES | GraphQL `updatePullRequestBranch`, with MERGE by default or REBASE under `--rebase`. It changes the PR head branch on the server and runs no local git. | https://cli.github.com/manual/gh_pr_update-branch ; trunk `pkg/cmd/pr/update-branch/update_branch.go`; GraphQL pulls ref ("Merge or Rebase HEAD from upstream branch into pull request branch"). Local 2.46.0 does not have it: `gh pr update-branch --help` prints the parent `gh pr` help. |
| `gh pr revert` (not in 2.46.0) | YES | Calls `api.PullRequestRevert` (`RevertPullRequestInput`), which "Create[s] a pull request that reverts the changes from a merged pull request". That implies a new branch on the server; the branch name is not established. No git push. | https://cli.github.com/manual/gh_pr_revert ; trunk `pkg/cmd/pr/revert/revert.go`; GraphQL pulls ref |
| `gh pr close -d/--delete-branch` | YES | "Delete the local and remote branch after close". | `gh pr close --help` line 8 |
| `gh pr checkout` | NO | Runs `git fetch <remote> <refspec> --no-tags`, `checkout` (`-b … --track`, `--detach FETCH_HEAD`), `merge --ff-only` or `reset --hard` (`--force`), `config branch.<b>.remote/pushRemote/merge`, and the submodule commands. It never pushes. Its API calls are PR lookup and default-branch reads; that they are read-only is inferred from the function names. | trunk `pkg/cmd/pr/checkout/checkout.go`; help lines 1-10 |
| `gh repo sync` (no argument: local destination) | NO | `git fetch <remote> refs/heads/<b>`, then `merge --ff-only FETCH_HEAD` or `reset --hard FETCH_HEAD` (`--force`), or an update or create of the local branch. It does not push. | trunk `pkg/cmd/repo/sync/sync.go` (`executeLocalRepoSync`); help line 7 |
| `gh repo sync <owner/repo>` (remote destination) | YES | POST `repos/{o}/{r}/merge-upstream` `{branch}`. On `upstreamMergeErr` it falls back to PATCH `repos/{o}/{r}/git/refs/heads/{b}` `{sha, force}`; `--force` sends `force: true` (help: "Hard reset the branch of the destination repository"). | trunk `pkg/cmd/repo/sync/http.go` (`triggerUpstreamMerge`, `syncFork`); help lines 18, 31-35 |
| `gh repo create --source … --push` | YES | `GitClient.Push(remote, "HEAD")` (remote defaults to `origin`). For a bare repo it runs `push <remote> --mirror`. `--push` without `--source` is an error. In interactive mode it asks "Would you like to push commits from the current branch to %q?". It also creates the repo. | trunk `pkg/cmd/repo/create/create.go`; help lines 8-10, 32 |
| `gh repo create` (without `--push`) | YES (new repo, not a ref in an existing repo) | Creates a remote repository. With `--add-readme` or `--template` the server makes the first commit. | help lines 1-10, 20, 36 |
| `gh repo edit --default-branch <b>` | YES | "Set the default branch name for the repository". | `gh repo edit --help` line 15 |
| `gh repo rename` / `repo delete` / `repo archive` / `repo fork` | YES (repo level) | Rename, delete, archive, or create a fork. None writes a ref in the current repo, but all are destructive or publishing actions. | `gh repo {rename,delete,archive,fork} --help` line 1 |
| `gh issue develop <n>` (without `--list`) | YES | Creates a branch on the remote ("Name of the branch to create", `--branch-repo`) through `api.CreateLinkedBranch`; `-c` checks it out locally. | `gh issue develop --help` lines 7-11, 24-31; trunk `api/queries_branch_issue_reference.go` |
| `gh release create` (already gated) | YES | Creates the release (POST `/releases`). "If a matching git tag does not yet exist, one will automatically get created from the latest state of the default branch", or from `--target`. gh itself never runs `git push` for a tag. If the tag exists only locally, it errors "please push it before continuing". | help lines 6-9; trunk `pkg/cmd/release/create/create.go`; REST releases (`target_commitish` "determines where the Git tag is created from … Unused if the Git tag already exists") |
| `gh release edit` | YES | PATCH the release. `--tag`, `--target` and `--draft=false` (publish) can change which tag the release uses or cause one to be created. Whether publishing a draft creates the tag ref is **not established**. | help lines 4-16, 23-24; REST releases |
| `gh release upload` | YES (assets) | Uploads assets; `--clobber` overwrites. No ref. | help lines 1-11 |
| `gh release delete` | YES | DELETE the release. `--cleanup-tag` also sends DELETE `repos/{o}/{r}/git/refs/tags/<tag>` (a ref deletion) and deletes the local tag. | help line 7; trunk `pkg/cmd/release/delete/delete.go` (`deleteTag`) |
| `gh release delete-asset` | YES (asset) | Deletes a release asset. No ref. | help lines 1-7 |
| `gh workflow run` | YES (indirect) | Creates a `workflow_dispatch` event at `--ref`. It writes no ref itself, but the workflow it starts may push or release. | help lines 1-4, 20 |
| `gh run rerun` | YES (indirect) | Reruns a workflow run. It has the same indirect effect as `workflow run`. | `gh run rerun --help` line 1 |
| `gh api …` | DEPENDS on method and endpoint | See §2. | help lines 13-20, 62 |
| `gh alias set` / `gh <alias>` / `gh <extension>` | DEPENDS | See §3. | help (`alias set`, `extension`) |

### 2. `gh api`: default method and the endpoints that write

- **Default method.** The help says: "The default HTTP request method is `GET` normally and `POST` if any parameters were added. Override the method with `--method`." Adding `-f/--raw-field` "will automatically switch the request method to `POST`" (local `gh api --help` lines 13-20; `-X, --method string … (default "GET")` line 62).
- **The exact rule** (the same at v2.46.0 and trunk): `opts.RequestMethodPassed = c.Flags().Changed("method")`, then `if !opts.RequestMethodPassed && (len(params) > 0 || opts.RequestInputFile != "") { method = "POST" }` (v2.46.0 and trunk `pkg/cmd/api/api.go`, `apiRun`). So `-f`, `-F` **and `--input`** each make it POST unless `-X` was given. `-X GET` with fields sends a query string (help lines 19-20, example line 84).
- **GraphQL.** Nothing forces POST for `graphql`; it follows the same rule (`isGraphQL := opts.RequestPath == "graphql"`, same files). In practice a GraphQL call always carries `-f query=…`, so it is always POST, and the endpoint path never names the operation.

REST endpoints that merge, or that write refs or published content:

| Method + path | Effect | Citation |
|---|---|---|
| `PUT /repos/{o}/{r}/pulls/{n}/merge` | Merge a PR | https://docs.github.com/en/rest/pulls/pulls |
| `PUT /repos/{o}/{r}/pulls/{n}/update-branch` | Merge base into the PR head branch | same |
| `POST /repos/{o}/{r}/merges` | Merge a branch or commit into a base branch (merge commit) | https://docs.github.com/en/rest/branches/branches |
| `POST /repos/{o}/{r}/merge-upstream` | Sync a fork branch with upstream | same |
| `POST /repos/{o}/{r}/branches/{b}/rename` | Rename a branch | same |
| `POST /repos/{o}/{r}/git/refs` | Create a ref (branch or tag) | https://docs.github.com/en/rest/git/refs |
| `PATCH /repos/{o}/{r}/git/refs/{ref}` | Update a ref (`force` allowed) | same |
| `DELETE /repos/{o}/{r}/git/refs/{ref}` | Delete a ref | same |
| `PUT /repos/{o}/{r}/contents/{path}` | Create or update a file as a commit on `branch` ("Default: the repository's default branch") | https://docs.github.com/en/rest/repos/contents |
| `DELETE /repos/{o}/{r}/contents/{path}` | Delete a file as a commit (same default branch) | same |
| `POST /repos/{o}/{r}/releases`, `PATCH`/`DELETE …/releases/{id}` | Create (may create a tag from `target_commitish`), edit, or delete a release | https://docs.github.com/en/rest/releases/releases |
| `PATCH /repos/{o}/{r}` with `default_branch` | Change the default branch (the API behind `repo edit --default-branch`) | inferred from `gh repo edit --help` line 15; the REST page was **not fetched** |

GraphQL mutations that do the same (sent through `gh api graphql -f query='mutation …'`):
- `mergePullRequest`, `enablePullRequestAutoMerge`, `enqueuePullRequest`, `updatePullRequestBranch`, `revertPullRequest` (https://docs.github.com/en/graphql/reference/pulls)
- `createRef`, `updateRef`, `updateRefs` ("Creates, updates, and/or deletes multiple refs atomically"), `deleteRef` (https://docs.github.com/en/graphql/reference/git)
- `mergeBranch` (https://docs.github.com/en/graphql/reference/branches)
- `createCommitOnBranch` ("Appends a commit to the given branch as the authenticated user") (https://docs.github.com/en/graphql/reference/commits)
- `createLinkedBranch`: exists in gh source (`api/queries_branch_issue_reference.go`); its GraphQL reference page was **not located**.

**Checked against the design's matcher** (an observation, not a recommendation). The design gates `gh … merge` after it strips single-quoted strings (`docs/superpowers/specs/2026-12-21-push-gate-design.md:47`, `:52`).
- **Still caught:** the unquoted paths `…/pulls/N/merge`, `/merges` and `/merge-upstream`, because each contains the substring `merge`.
- **Not caught:** `git/refs`, `contents`, `update-branch`, `branches/{b}/rename`, `releases` called through `gh api`, the default-branch PATCH, and every GraphQL mutation. A GraphQL mutation name sits inside the quoted `query='…'`, so the strip removes it, and `gh api graphql` is otherwise indistinguishable from a read.

### 3. Aliases and extensions (note only)

- **Aliases.** `gh alias set` defines "a word that will expand to a full gh command". When the expansion starts with `!`, or `--shell` was given, it "is a shell expression that will be evaluated through the `sh` interpreter" (local `gh alias set --help` lines 1, 11-13). A new alias cannot take the name of a core command or extension ("Could not create alias %s: already a gh command or extension"). A shell alias is stored with a `!` prefix (trunk `pkg/cmd/alias/set/set.go`). Because of this, `gh <word>` can expand to `pr merge …`, or run any shell, and the command text never shows it. The aliases are configured locally: `gh alias list` shows only `co: pr checkout`, which is read-only.
- **Extensions.** "All arguments passed to the `gh <extname>` invocation will be forwarded to the `gh-<extname>` executable". An extension cannot override a core command (local `gh extension --help` lines 3-8). An extension is an arbitrary binary, so what it does is not visible in the command text. No extensions are installed locally (`gh extension list` printed nothing).

## Not pursued
- How trunk `pr create` behaves off a TTY: the GitHub blob view cut the file off before `handlePush`, and raw.githubusercontent failed on TLS. Newer gh may handle `remote.pushDefault`/`pushRemote` differently; only v2.46.0 was established.
- Whether publishing a draft release (`release create --draft`, then `release edit --draft=false`) creates the tag ref only at publish time: neither the REST docs nor the gh source says.
- What `release edit --tag <new>` does to the existing tag ref (renames it, or creates a new one): not established.
- The branch name and mechanism that `pr revert` / `revertPullRequest` creates: not established.
- The gh version that introduced `pr update-branch` and `pr revert`: not looked up.
- The REST page for `PATCH /repos/{o}/{r}` (`default_branch`) and the GraphQL `updateRepository` mutation: not fetched.
- Other write surfaces that do not touch git refs: `gh gist create`, `secret set`, `variable set`, `ruleset`, `cache delete`, `repo deploy-key`, `label create`, `codespace`, `pr edit --base` (the help files were captured but not analysed).
- Context7 for gh docs: its tools were not available to this agent (deferred, with no loader), so it was not called.
- Fetching source with Bash `curl`: blocked by the sandbox's network (all attempts returned 000). Everything came through WebFetch.
- Line-level anchors in the cli/cli source: WebFetch did not keep the gutter, so the source is cited at file and function level.
