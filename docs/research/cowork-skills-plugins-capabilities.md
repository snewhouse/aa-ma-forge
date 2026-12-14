# What can Claude Cowork (Claude Desktop, Windows) do with Agent Skills and plugins, as of November 2026?

**Created:** 2026-11-12
**Author:** aa-ma-researcher (Claude), for Ste (ad-hoc: lightweight AA-MA skill set in Cowork)
**Reviewed-Through-Date:** 2026-11-12 (Cowork changelog head = Claude Desktop v5.1231.2, 2026-11-10; bundled Claude Code 2.1.321)
**Valid-Through:** 2027-Q1 (Cowork ships Desktop releases several times a week; re-check the changelog, the platform-support table and the cloud/local split before relying on this after 2027-02-28)
**Sources:**
- https://claude.com/docs/plugins/platform-support — per-component support matrix for chat / Cowork / Claude Code
- https://claude.com/docs/cowork/guide/plugins — Cowork plugin install, Git marketplaces, size limits
- https://claude.com/docs/cowork/overview — Cowork does not read `~/.claude`; loads account skills/plugins at session start
- https://claude.com/docs/plugins/overview — what each plugin component does per surface
- https://claude.com/docs/plugins/build — plugin folder, upload zip, `bin/` blocks install
- https://claude.com/docs/skills/overview — skills need code execution; three-stage loading; Agent Skills spec
- https://claude.com/docs/skills/how-to — SKILL.md fields, 1,024-char description, `${CLAUDE_SKILL_DIR}`, zip packaging
- https://code.claude.com/docs/en/skills — frontmatter allow-list for claude.ai uploads; synced-skill behaviour in Cowork
- https://agentskills.io/specification — Agent Skills open spec (frontmatter keys, limits) that Anthropic docs defer to
- https://support.claude.com/en/articles/13345190 — Get started with Cowork (cloud execution, memory, long tasks, scheduled tasks)
- https://support.claude.com/en/articles/15520349 — Cowork on web/desktop/mobile; 2026-10-06 move to cloud; local-file rules
- https://support.claude.com/en/articles/13455879 — Cowork on Team and Enterprise (cloud off by default on Enterprise)
- https://support.claude.com/en/articles/14479288 — Cowork architecture (cloud sandbox vs local Linux VM on Hyper-V)
- https://support.claude.com/en/articles/13837440 — Use plugins in Claude (hooks/sub-agents run in Cowork, not chat)
- https://support.claude.com/en/articles/12512180 — Use skills in Claude (upload zip, org provisioning, sharing)
- https://support.claude.com/en/articles/12512198 — How to create custom skills (states 200-char description limit — conflicts)
- https://support.claude.com/en/articles/13854387 — Scheduled tasks in Cowork
- https://support.claude.com/en/articles/14116274 — Projects in Cowork (memory, instructions, folders)
- https://support.claude.com/en/articles/8606394 — Context window per model for Cowork; Sonnet 5 compaction at 500K
- https://support.claude.com/en/articles/11647753 — Automatic context management (summarisation) needs code execution
- https://claude.com/docs/cowork/guide/projects — Cowork project = folders + instructions + project-scoped memory
- https://claude.com/docs/cowork/guide/dispatch — Dispatch background agent; plan prerequisites
- https://claude.com/docs/cowork/guide/network-access — shell commands in VM; github.com download-only (no `git push`)
- https://claude.com/docs/cowork/changelog — release notes (hooks on Windows, `.skill` uploads, CLAUDE.md, subagents)
- https://claude.com/docs/connectors/directory — one connector catalog serves claude.ai, Desktop, Code and Cowork
- https://claude.com/docs/connectors/microsoft/365 — M365 connector scope and admin consent
- https://claude.com/docs/connectors/slack/index — Slack connector is Team/Enterprise only
- https://claude.com/connectors/atlassian — Atlassian (Rovo) MCP connector listing
- `claude-code/skills/*/SKILL.md` (this repo, HEAD a5b57f10) — frontmatter keys our 40 skills actually use

## Answer

Cowork loads skills and plugins from your **claude.ai account** (Customize > Skills / Plugins), never from `~/.claude`. Plugin skills, commands (`/plugin:command`), agents (sub-agents), hooks and remote MCP connectors all load in Cowork; local MCP servers load only when the session reaches your desktop; a top-level `bin/` blocks install. Uploaded skills must use only the six Agent Skills spec frontmatter keys or the upload fails. Since 2026-10-06, new Cowork sessions on Pro/Max/Ultra run in a **cloud sandbox** and reach your connected Windows folders through the Desktop app. On Enterprise, cloud is off by default and sessions run locally in a Hyper-V Linux VM. Cowork has project-scoped persistent memory, scheduled tasks, sub-agents and auto-compaction. Dispatch is documented only for Pro/Max/Ultra.

## Evidence

### 1. Installing skills and plugins in Cowork

- **Cowork reads your account, not your disk.** "Cowork loads the ones enabled for your claude.ai account, synced at session start, and doesn't read the Claude Code CLI's `~/.claude` directory on your machine. To use a skill or plugin that exists only in `~/.claude`, add it in **Customize**." — https://claude.com/docs/cowork/overview. The Claude Code docs say the same: "Both interactive and scheduled Cowork sessions load the skills enabled for your claude.ai account" — https://code.claude.com/docs/en/skills ("Use skills in Cowork and cloud sessions").
- **Single skill upload (.zip).** Customize > Skills > "+" > Create skill > Upload a skill, as a ZIP "containing your skill folder" — https://support.claude.com/en/articles/12512180. The ZIP must hold `<skill-name>/SKILL.md` at top level; "a `SKILL.md` sitting at the root of the ZIP isn't recognized" — https://claude.com/docs/skills/how-to.
- **`.skill` files.** The changelog fixes "skills uploaded as a `.zip` or `.skill` file keeping only their `SKILL.md`" (v2.19675.1, 2026-10-05, listed under 3P) — https://claude.com/docs/cowork/changelog. That entry is the only primary mention of `.skill`. That `.skill` upload works on standard (non-3P) Cowork is **UNVERIFIED**.
- **Claude can write and save skills in-session.** Changelog entries cover saving "a skill Claude proposes in a conversation" and a "Record a skill" chooser on Windows (v1.46388.1, 2026-09-04, Cowork) — https://claude.com/docs/cowork/changelog.
- **Org-provisioned skills.** "Owners can also upload skills to provision them organization-wide—these skills automatically appear for all users". Skills can also be shared with people or groups, or published to the org library (Available / Installed by default / Required) — https://support.claude.com/en/articles/12512180. Owners can turn off user-created skills ("User-created skills" toggle, or the "Create skills" custom-role capability) — same article, "Can't create or upload a skill".
- **Plugins.** Install from Customize > Plugins > Discover, by **Upload plugin** (zip of the folder), or by adding a Git repo as a marketplace (GitHub and GitHub Enterprise; public GitLab and Bitbucket) — https://claude.com/docs/cowork/guide/plugins, https://claude.com/docs/plugins/platform-support. Limits: 200 MB uncompressed per plugin, 5,000 files, 25 self-added marketplaces, 500 plugins per marketplace — https://claude.com/docs/cowork/guide/plugins. Org Owners can sync a GitHub/GitLab repo and set each plugin to Not available / Available / Installed by default / Required — https://support.claude.com/en/articles/13455879.
- **What Cowork honours inside a plugin** (https://claude.com/docs/plugins/platform-support):

  | Component | Cowork |
  |---|---|
  | `skills/<name>/SKILL.md` | Loads |
  | `commands/*.md` | Loads; "you run it by typing `/plugin-name:command`" |
  | `agents/*.md` (sub-agents) | Loads |
  | `hooks/hooks.json` | Loads |
  | Remote MCP (`http`/`sse`, fixed URL) | Loads; connect from the plugin's Connectors tab |
  | Local MCP (command the app starts, `.mcpb`) | "Loads when the Cowork session runs on your computer" |
  | MCP using `${user_config.*}` | Ignored when a referenced option has no default; "Cowork doesn't prompt for values" |
  | Top-level `bin/` | **Can't be installed** (refuses the whole plugin) |
  | LSP servers, output styles, themes, `settings` | Ignored |

  The support article agrees: "Hooks and sub-agents run in Cowork and Claude Code, not in chat" — https://support.claude.com/en/articles/13837440.
- **Hooks really run in Cowork on Windows.** "Fixed plugin hooks silently doing nothing on Windows" (v1.24012.9, 2026-07-24, Cowork). Hooks also have a Windows caveat: on PCs without Git for Windows, a hook runs in PowerShell, and a failed `PreToolUse` hook that sets no `shell`, `args` or `onFailure` now **blocks** the tool call (breaking change, listed under 3P) — https://claude.com/docs/cowork/changelog.
- **Do hooks and agents run in *cloud* Cowork sessions?** The plugins overview says "Agents and hooks: run commands on your computer when certain events happen" — https://claude.com/docs/plugins/overview. No primary source says whether plugin hooks fire in a cloud-sandbox session or only when the Desktop app relays to the local machine. **UNVERIFIED.**
- **Path placeholders.** "Claude Code and Cowork replace `${CLAUDE_SKILL_DIR}` with the skill's folder when the skill loads" — https://claude.com/docs/skills/how-to. A 2026-09-17 fix covers plugin skills referencing `${CLAUDE_PLUGIN_ROOT}`/`${CLAUDE_SKILL_DIR}` running with blank paths — changelog.

### 2. Skill format limits

- **Spec keys only, for anything uploaded to claude.ai** (and so anything Cowork uses as a standalone skill): "claude.ai skill uploads, the Skills API, and packaging with `package_skill.py` … `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`". Any other key fails hard: "Unexpected key(s) in SKILL.md frontmatter: argument-hint. Allowed properties are: allowed-tools, compatibility, description, license, metadata, name" — https://code.claude.com/docs/en/skills ("Using skill frontmatter outside Claude Code").
  - Whether skills **inside an uploaded plugin** get the same allow-list check is **UNVERIFIED**. The Claude Code doc says plugin skills accept every field *in Claude Code*, but no source says whether the Cowork plugin upload validates them.
- **Field limits.** `name`: lowercase letters, digits and hyphens, ≤64 characters, must match the directory name. `description`: ≤1,024 characters. `compatibility`: ≤500 characters. `allowed-tools` is marked experimental — https://agentskills.io/specification, https://claude.com/docs/skills/how-to.
  - **Conflict:** support article 12512198 says description is "200 characters maximum" and lists an optional `dependencies` key — https://support.claude.com/en/articles/12512198. The newer claude.com docs and the spec say 1,024, and the upload validator's allow-list has no `dependencies`. Treat 200 as stale but **UNVERIFIED** in the live upload UI.
  - `allowed-tools` in a synced skill "goes through the normal permission flow" — https://code.claude.com/docs/en/skills.
- **Body size.** "Keep your main `SKILL.md` under 500 lines"; the spec recommends <5,000 tokens for the body — https://claude.com/docs/skills/how-to, https://agentskills.io/specification. Upload errors list "ZIP file exceeds size limits", but no standalone-skill size figure is published — https://support.claude.com/en/articles/12512180 (exact skill-zip limit **UNVERIFIED**; the plugin limit is 200 MB).
- **Scripts.** Skills "run in Claude's code sandbox, so **Code execution and file creation** must be on" — https://claude.com/docs/skills/overview. Where the code runs:
  - Cloud sessions: "Runs code and shell commands in an isolated environment on Anthropic's servers" — https://support.claude.com/en/articles/13345190.
  - Local sessions: "Shell commands and any code Claude writes execute inside a dedicated Linux VM … (… Hyper-V on Windows)" — https://support.claude.com/en/articles/14479288. So Windows users still get a **Linux** shell.
  - Network from that shell follows Settings > Capabilities egress. With "Package managers only", PyPI/npm/github.com are reachable, but `git push` and package publishing are blocked — https://claude.com/docs/cowork/guide/network-access.
- **Dynamic `!` commands are disabled.** In a Cowork session on your desktop, Claude Code "replaces every `!` command line with the `disableSkillShellExecution` placeholder" — https://code.claude.com/docs/en/skills ("How Claude Code handles the body of a synced skill").
- **references/ and assets/ are readable.** "Opens extra files only when needed: if the instructions point to scripts or reference files, Claude opens them at that point" — https://claude.com/docs/skills/overview. A Cowork fix restored loading account skills "through [the Skill tool] … so references to a skill's own folder resolve" (v2.7032.0, 2026-09-22) — changelog. The plugin viewer previews files ≤1 MB, but larger files "are still available to Claude at runtime" — https://claude.com/docs/cowork/guide/plugins.

### 3. File access, memory and projects

- **Connected folders.** "Claude can only read and write files in folders you've connected" — https://support.claude.com/en/articles/13345190. A cloud session reaches those folders "only while the desktop app is open on that computer and the session was started on desktop or is a scheduled task". When it needs a file, "Claude fetches a copy of just that file" to the cloud — https://support.claude.com/en/articles/15520349. Claude reads individual files up to 50 MB — https://claude.com/docs/cowork/guide/projects.
- **Across sessions.** Files persist on disk because they *are* your local folder. A project mounts its folders in every session: "Files Claude creates land in the project's folders; what Claude learns during the session is saved to the project's memory for next time" — https://claude.com/docs/cowork/guide/projects. So a skill that writes state files (for example AA-MA `tasks.md`) to a project folder will find them in the next session, provided the Desktop app is open.
- **Persistent memory.** Projects hold instructions, folders, links, linked chat projects, scheduled tasks and a "project-scoped memory store that persists across sessions" — https://claude.com/docs/cowork/guide/projects, https://support.claude.com/en/articles/14116274. Cloud sessions also share account memory with chat ("what comes up in a Cowork task carries back to chat"). Memory can be turned off per task from the "+" menu before the first message — https://support.claude.com/en/articles/13345190.
- **Instructions.** Global instructions (Settings > Cowork, or Settings > Your Claude in the unified UI). Folder instructions: "Claude can also update these on its own during a session" — https://support.claude.com/en/articles/13345190. Cowork sessions have a `CLAUDE.md`; edits Claude makes to it "no longer update your global instructions" (v5.1231.0, 2026-11-10) — changelog. Whether Cowork reads a `CLAUDE.md` already in a connected folder as project instructions is **UNVERIFIED**.
- **Enterprise caveat.** On Team/Enterprise without "Chat and Cowork unified", projects created from a local folder stay on that computer — https://support.claude.com/en/articles/14116274.

### 4. Long sessions, sub-agents, scheduling

- **Context and compaction.** Cowork context windows: Opus 5.5 / Opus 5 / Opus 4.7–4.8 / Sonnet 5–5.5 are 1M tokens; Opus 4.6 and Sonnet 4.6 are 200K; Haiku 5.5 is 500K. Note: "Sonnet 5 automatically compacts the conversation at 500K tokens" — https://support.claude.com/en/articles/8606394. Automatic context management "summarizes earlier messages"; the full history is kept for reference; it requires code execution — https://support.claude.com/en/articles/11647753. Marketing claim: "without conversation timeouts or context limits interrupting your progress" — https://support.claude.com/en/articles/13345190. The compaction threshold for models other than Sonnet 5 is **UNVERIFIED**, and so is what survives compaction (for example whether skill bodies are re-injected).
- **Session length.** No published hard cap. "Tasks can run for extended periods depending on complexity", and cloud sessions continue with the laptop closed — https://support.claude.com/en/articles/13345190. The practical limit is plan usage (`/usage`, `/cost` cards were added 2026-07-21) — changelog. A numeric limit is **UNVERIFIED / not found**.
- **Sub-agents and parallel work.** "Claude breaks complex work into smaller tasks and coordinates parallel workstreams" — https://support.claude.com/en/articles/13345190. Plugin `agents/*.md` load in Cowork — https://claude.com/docs/plugins/platform-support.
- **Dispatch.** A background agent that splits work into child Cowork or Code sessions; "Child tasks don't spawn further children of their own". Permission prompts auto-deny after 10 minutes. **Prerequisite: "Pro, Max, or Ultra plan and the latest Claude Desktop app on macOS or Windows"** — https://claude.com/docs/cowork/guide/dispatch. Dispatch on Team/Enterprise: **UNVERIFIED** (not listed).
- **Scheduled tasks.** Hourly, daily, weekly, weekdays or manual. Each run is its own Cowork session with the same connectors, skills and plugins. They run in the cloud with no device online, but "If a scheduled task requires local files or apps, it will only run locally" — https://support.claude.com/en/articles/13854387. Scheduled tasks outside a project can read but not save memory (v4.23118.0) — changelog.

### 5. Connectors in Cowork

- One catalog serves "claude.ai, Claude Desktop, Claude Mobile, Claude Code, and Cowork" — https://claude.com/docs/connectors/directory. In Cowork, connectors are called from Anthropic's cloud, so a custom connector must be reachable from Anthropic's IP ranges — https://support.claude.com/en/articles/13837440.
- **Microsoft 365** (SharePoint, OneDrive, Outlook, Teams): all plans. Work accounts need Entra Global Admin tenant consent. On Team/Enterprise an Owner adds the connector first. Write actions only if admins enable them — https://claude.com/docs/connectors/microsoft/365.
- **Slack connector:** Team and Enterprise only; requires the Claude in Slack app installed first — https://claude.com/docs/connectors/slack/index.
- **Atlassian (Rovo MCP):** listed in the directory with Jira, Confluence, Bitbucket and Loom read/write tools under the user's Atlassian permissions — https://claude.com/connectors/atlassian. The listing does not name Cowork explicitly; Cowork availability is inferred from the shared catalog (**UNVERIFIED** directly).
- **Can skills call them?** Yes, indirectly. "A skill can tell Claude how to use a connector, but it can't reach the service itself" — https://claude.com/docs/skills/how-to. Plugins bundle a connector with the skills that use it — https://claude.com/docs/extend/overview. On Enterprise, write-capable connector tools need per-task approval unless the Owner enables "Allow 'Always allow'" — https://support.claude.com/en/articles/13455879.

### 6. Cowork skills vs Claude Code skills

- **Same spec, same engine.** Both follow the Agent Skills spec — https://claude.com/docs/skills/overview. Cowork "uses the same agentic architecture that powers Claude Code" — https://claude.com/docs/cowork/overview. The Claude Code docs describe how "Claude Code loads the skills" in Cowork sessions — https://code.claude.com/docs/en/skills.
- **What differs** (https://code.claude.com/docs/en/skills):
  - Cowork does not read `~/.claude/skills` or project `.claude/skills`. Skills must be on the account.
  - Upload accepts only the six spec keys. Claude Code extensions (`when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `context: fork`, `agent`, `hooks`, `model`, `effort`, `paths`, `shell`, `disallowed-tools`) are rejected on upload.
  - `!` dynamic-context lines are replaced in Cowork.
- **Works unchanged?** Only if the SKILL.md uses spec-only frontmatter, has no `!` injection, references files via `${CLAUDE_SKILL_DIR}` or relative paths, and its scripts run on Linux with the egress allowed. It must also not rely on `git push`, `~/.claude` files, local CLIs (`uv`, `glab`, `gh`), or Claude-Code-only plugin parts (`bin/`, settings, output styles).
- **This repo today** (HEAD a5b57f10, `claude-code/skills/*/SKILL.md`):
  - 10 of 40 skills use non-spec keys (`when_to_use`, `disable-model-invocation`, `argument-hint`), so they would fail a standalone upload: `aa-ma-share`, `archive-aa-ma`, `assess-codebase`, `dispatching-parallel-agents`, `execute-aa-ma-full`, `operational-constraints`, `sole-dev-merge`, `system-mapping`, `understand-codebase`, `writing-for-agents`.
  - 25 of 40 single-line descriptions exceed 200 characters. This only matters if the 200-character figure in article 12512198 is still enforced.

## Implications for a lightweight AA-MA skill set in Cowork

1. **Package as one plugin**, uploaded via Customize > Plugins (or a GitHub marketplace repo). Use `skills/` + `commands/` (for `/aa-ma:plan`, `/aa-ma:execute` entry points) + optional `agents/`. **No top-level `bin/`**: it blocks install.
2. **Strip frontmatter to the six spec keys** and keep descriptions ≤200 characters to be safe against the conflicting limit. Fold `when_to_use` text into `description`. Replace `disable-model-invocation` with a command file.
3. **State lives in a Cowork project folder.** The five AA-MA files go in a connected local folder mounted by a project, with project instructions pointing at them. Project memory is a bonus, not the source of truth. Sessions need the Desktop app open for that folder.
4. **Do not depend on hooks for enforcement.** They load in Cowork, but whether they fire in cloud sessions is unverified, and Windows PowerShell semantics differ. Put gate checks in skill instructions and scripts invoked via `${CLAUDE_SKILL_DIR}`, written for a Linux sandbox and stdlib Python, with no `uv`/repo install.
5. **No `git push` from Cowork.** github.com is download-only in the sandbox. AA-MA "commit and push" steps must become "write files; user commits from a terminal".
6. **Enterprise (work account) check first.** Confirm with the TriNetX Owner:
   - whether Skills, User-created skills, plugin upload and "Run Cowork in the cloud" are enabled;
   - that Dispatch is not documented for Enterprise;
   - that write-connector tools (Atlassian, M365) need per-task approval by default.

## Not pursued

- Exact standalone skill ZIP size limit — not published in sources read; would need an upload test.
- Whether Cowork's plugin upload validates plugin-skill frontmatter against the spec allow-list — needs a live upload test.
- Hook execution location in cloud Cowork sessions — no doc found; needs a live test with a logging hook.
- Trust Center "Cowork desktop security architecture" PDF (trust.anthropic.com) — gated resource, not fetched.
- Third-party (3P) Desktop extensions page (`claude.com/docs/third-party/claude-desktop/extensions`) — out of scope (TriNetX is not assumed to be on 3P).
- `support.claude.com/en/articles/16761823` (unified Chat+Cowork) — downloaded, not analysed; may change UI paths cited here.
- GitHub `anthropics/claude-code` issues reporting Cowork compaction problems (#24677, #78750 per search snippets) — user reports, not primary docs; not opened.
- `anthropics/knowledge-work-plugins` repo as a reference plugin layout for Cowork — not inspected.
- Windows arm64 support for Cowork — one search snippet claimed it is unsupported; not confirmed in the pages read.
