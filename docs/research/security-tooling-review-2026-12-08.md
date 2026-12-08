# Security tooling review (2026-12-08)

Which community-trusted security plugins, skills and scanners to add to this setup, and what was done.
Evidence: GitHub stars and push dates from `gh api` on 2026-12-08; vendor docs linked inline.

## Outcome

| Action | State | Evidence |
|---|---|---|
| Removed `security-pro` (davila7) + wshobson `security-scanning`, `security-compliance`, `backend-api-security` | Done | `claude plugin uninstall` ×4; none left in `~/.claude/settings.json` |
| zizmor hook + `workflow-lint` CI job (zizmor + actionlint) | Merged, PR #101 (13d2443c) | 10/10 checks green; both clean on current workflows |
| CodeQL default setup (python, actions, javascript-typescript) | On | First run succeeded; 2 alerts dismissed "used in tests" (regex hash-checks our own page's inline `<script>`, not a sanitizer) |
| Trail of Bits plugins: `agentic-actions-auditor`, `supply-chain-risk-auditor`, `insecure-defaults`, `differential-review`, `sharp-edges` | Installed (marketplace `trailofbits`, tracks `main`) | No hooks or MCP declared or on disk; `supply-chain-risk-auditor` sends package names only to public registries |
| Offline skill-scanner audit of `~/.claude` | Done | No malicious content found (below) |
| gstack pinned (`auto_upgrade: false` in `~/.gstack/config.yaml`) | Done, at v1.91.212.0 (f00b8bc79) | `bash -x bin/gstack-session-update` exits at the `auto_upgrade` guard; `update_check` stays on (version notice only) |
| Claude Code sandbox | Pending | Needs `sudo apt-get install -y bubblewrap socat`, then a fresh session |

## Shortlist (why these five)

| # | Tool | Gap | Trust | Data leaves machine? |
|---|---|---|---|---|
| 1 | [zizmor](https://docs.zizmor.sh) + [actionlint](https://github.com/rhysd/actionlint) | Workflow security / correctness | 7.3k★ MIT / 4.5k★ MIT | No (`--offline`) |
| 2 | [trailofbits/skills](https://github.com/trailofbits/skills) (selected) | Auditor-grade review skills | Trail of Bits, 8.7k★, markdown-first | No (skills); package names for supply-chain audit |
| 3 | CodeQL default setup | Python dataflow SAST beyond Ruff S | GitHub, free for public repos | Runs on GitHub |
| 4 | [Claude Code sandbox](https://code.claude.com/docs/en/sandboxing) | OS-level FS/network isolation for Bash | Anthropic `sandbox-runtime`, Apache-2.0 | No |
| 5 | [Cisco skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) | Malicious skills/plugins | Cisco AI Defense, 2.8k★, Apache-2.0 | No (static analyzers) |

Kept: `security-guidance` (official; Stop-review cost tunable via `ENABLE_STOP_REVIEW=0`), built-in `/security-review`, existing gitleaks + pip-audit + Ruff S.

Rejected:
- **Semgrep Guardian plugin/MCP**: sends file contents to `scanner.semgrep.ai`, telemetry on, self-updating. Use the local `semgrep --metrics off` CLI if CodeQL leaves gaps.
- **Snyk Studio / agent-scan, GitGuardian AI hooks**: SaaS upload plus token. Client consent only.
- **`claude-code-security-review` Action**: stale about 10 months, not hardened against prompt injection.
- **Scorecard, harden-runner**: low marginal value for a solo repo, and both send data to external services.
- **`security-pro`**: its plugin source is the whole repo, and the root `.mcp.json` starts unpinned `npx -y mcp-remote` (Linear) plus Neon.
- **wshobson security plugins**: generic persona prompts that duplicate the `security-auditor`, `secops` and `owasp-security-audit` skills.

## skill-scanner audit (2.3.3, offline, `--lenient --use-behavioral --policy balanced`)

Scanned: `~/.claude/skills` (441), `~/.agents/skills` (20), forge skills (40), and 12 of the 14 enabled plugins.

- About 1,580 CRITICAL findings come from `eval` / `child_process` inside bundled `node_modules` (gstack, mattpocock-skills). They are noise.
- High-signal hits were read by hand. All are false positives:
  - `security-guidance/hooks/llm.py` "env exfiltration" is its review call to `ANTHROPIC_BASE_URL`.
  - The gstack "fetch-execute" hits are checksum-verified Bun install instructions.
  - The "AWS/GitHub keys" are redaction-test strings.
  - The prompt-injection hits are browser test fixtures.
- Watch item: gstack self-updated (`git pull --ff-only` from `garrytan/gstack`, about 2 GB with `node_modules`) and some scripts call `sudo`. Now pinned (Outcome table); upgrade only by a deliberate `/gstack-upgrade` after reading the diff.
- claude-mem 10.0.7: scanning all 402 MB timed out at 1 hour (`node_modules` is 398 MB). The plugin's own 4 MB (scripts, ui, modes, skills, hooks) scanned in 64 s: 67 findings, 39 CRITICAL. All read by hand; none malicious:
  - `child_process` / `Function` / `eval` hits are the worker launcher and bundled codegen (schema validators, template indent helpers).
  - The `DATA_EXFIL_ENV_DUMP` hit is `worker-wrapper.cjs` passing `process.env` to its own child worker.
  - Outbound hosts: `127.0.0.1:37777` (local worker), plus Gemini and OpenRouter, which are used only if `CLAUDE_MEM_PROVIDER` selects them. It is set to `claude`, so observations go to Anthropic only.
  - Real sharp edge: `smart-install.js` runs an unverified `curl -LsSf https://astral.sh/uv/install.sh | sh` when it cannot find `uv`. It does not fire here: `~/.local/bin/uv` exists and is on its fallback path list.
- Gaps:
  - `owasp-security-audit` has no install path.
  - Without the LLM judge the scanner's rules catch only about 8% of malicious skills (its own README), so treat this run as a coarse pass.

## Caveats

- Bash permission deny rules match command text. They are not a boundary; the sandbox network allowlist is.
- The sandbox covers Bash only. Hooks, MCP servers and plugin monitors run unsandboxed.
- Skill supply chain: Snyk's ToxicSkills study found prompt injection in 36% of 3,984 published skills. Prefer markdown-only skills, or ones maintained by Anthropic or a known vendor. Re-scan after installs.
