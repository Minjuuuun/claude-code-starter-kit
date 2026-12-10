#!/usr/bin/env bash
# 30-second installer for Claude Code Starter Kit (kdata-works, MIT)
set -euo pipefail
TARGET="${1:-.}"
mkdir -p "$TARGET/.claude/hooks" "$TARGET/.claude/skills"
cp -R "$(dirname "$0")/.claude/hooks/"* "$TARGET/.claude/hooks/"
cp -R "$(dirname "$0")/.claude/skills/"* "$TARGET/.claude/skills/"
if [ ! -f "$TARGET/.claude/settings.json" ]; then
  cp "$(dirname "$0")/.claude/settings.json" "$TARGET/.claude/settings.json"
  echo "Installed hooks, skills, and .claude/settings.json into $TARGET"
else
  echo "Hooks and skills copied into $TARGET/.claude/. Merge .claude/settings.json manually to keep your existing settings."
fi
