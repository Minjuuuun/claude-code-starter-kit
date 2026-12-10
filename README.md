# Claude Code Starter Kit — Tested Safety Hooks & Skills (MIT)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)

Zero-dependency `PreToolUse` safety hooks and structured skills for **Claude Code**, maintained by **kdata-works**.

## Why
When running Claude Code with fewer prompts, two failure modes keep happening:
1. Destructive shell commands (`rm -rf`, `git push --force main`, `git reset --hard`, `curl | sh`)
2. Accidentally committing API keys, private keys, or `.env` secrets into git history

These hooks intercept `Bash` calls **before execution** via Claude Code's native `PreToolUse` hook API (`permissionDecision: "deny"`) and explain why so Claude self-corrects cleanly.

## Included
| Component | Type | What it does |
|---|---|---|
| `.claude/hooks/guard_bash.py` | PreToolUse Hook | Blocks destructive bash commands with clear reason |
| `.claude/hooks/secret_scan_commit.py` | PreToolUse Hook | Scans staged files on `git commit` for leaked keys/tokens |
| `.claude/skills/review-changes` | Skill (`/review-changes`) | Structured code review (bugs, edge cases, security, tests) |
| `.claude/skills/commit-message` | Skill (`/commit-message`) | Conventional commit generator from staged diff |

## 30-Second Install
```bash
git clone https://github.com/Minjuuuun/claude-code-starter-kit.git
./claude-code-starter-kit/install.sh /path/to/your/project
```
Or download the pre-packaged zip ($0+ on Gumroad): https://kdataworks.gumroad.com/l/ijjug

## Verify It Works (2-Second Local Test)
```bash
python3 .claude/hooks/guard_bash.py <<< '{"tool_name":"Bash","tool_input":{"command":"rm -rf /"}}'
# -> {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", ...}}
```

## Full Toolkit & Live Data MCP Tools (kdata-works)
Need the complete set of 10 hooks, 8 skills + 3 subagents, 12 Cursor rules, 10 stack templates, and Python/TS MCP server starter?
- **All 5 Packs Bundle ($49, save $35)**: https://kdataworks.gumroad.com/l/jlxfut
- **Claude Code Hooks Pack (all 10 hooks, $15)**: https://gumroad.com/l/wzogvr
- **Claude Code Skills Pack (8 skills + 3 subagents, $19)**: https://gumroad.com/l/obymih
- **MCP Server Starter Kit (Python + TS, 52 tests, $29)**: https://gumroad.com/l/tiiksm
- **Pay-per-result MCP Data Actors on Apify ($5/mo free credit)**: https://apify.com/kdata-works
