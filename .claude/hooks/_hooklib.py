"""Shared helpers for the hooks in this folder. Keep this file next to them.

Standard library only. Python 3.8+.
"""
import json
import os
import re
import sys
import time

# ---------------------------------------------------------------- input/output

def read_input():
    """Parse the JSON object Claude Code sends on stdin. Returns {} on bad input."""
    try:
        data = json.load(sys.stdin)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def project_dir(data=None):
    """Project root: $CLAUDE_PROJECT_DIR, else the cwd from the hook input, else os.getcwd()."""
    d = os.environ.get("CLAUDE_PROJECT_DIR") or (data or {}).get("cwd") or os.getcwd()
    return os.path.realpath(d)


def emit(obj):
    """Print one JSON object to stdout (Claude Code only parses stdout that is a single JSON object)."""
    sys.stdout.write(json.dumps(obj))
    sys.stdout.flush()


def pre_tool_decision(decision, reason):
    """PreToolUse: decision is 'deny', 'ask' or 'allow'."""
    emit({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    })


def post_tool_context(text):
    """PostToolUse: add a note Claude will see after the tool result."""
    emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}})


# ---------------------------------------------------------------- debug log

def debug(script, data, msg):
    """Append one line to .claude/logs/hooks-debug.log when CLAUDE_HOOKS_DEBUG=1."""
    if os.environ.get("CLAUDE_HOOKS_DEBUG") != "1":
        return
    try:
        logdir = os.path.join(project_dir(data), ".claude", "logs")
        os.makedirs(logdir, exist_ok=True)
        line = "%s %s %s %s\n" % (
            time.strftime("%Y-%m-%dT%H:%M:%S"),
            script,
            data.get("hook_event_name", "?"),
            msg.replace("\n", " | ")[:500],
        )
        with open(os.path.join(logdir, "hooks-debug.log"), "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


# ---------------------------------------------------------------- secrets

# (name, regex). Specific token formats first; the generic assignment rule last.
SECRET_PATTERNS = [
    ("private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("AWS secret access key", re.compile(r"(?i)aws_secret_access_key\s*[=:]\s*['\"]?[A-Za-z0-9/+=]{40}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}\b")),
    ("GitLab token", re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}\b")),
    ("Slack webhook", re.compile(r"https://hooks\.slack\.com/services/[A-Za-z0-9/]{20,}")),
    ("Stripe live key", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{20,}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_\-]{32,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("credentials in URL", re.compile(r"\b[a-z][a-z0-9+.\-]*://[^/\s:@'\"]+:[^/\s:@'\"]{6,}@[^\s'\"]+")),
    ("hard-coded secret", re.compile(
        r"(?i)\b(?:api[_-]?key|secret[_-]?key|client[_-]?secret|auth[_-]?token|access[_-]?token|password|passwd)\b"
        r"\s*[:=]\s*['\"]([^'\"\s]{12,})['\"]")),
]

# Values that look like secrets but are placeholders.
_PLACEHOLDER = re.compile(
    r"(?i)(x{4,}|\*{4,}|changeme|change_me|example|sample|dummy|placeholder|your[_-]|<[^>]+>|\$\{|\{\{|redacted|test|fake)")

ALLOW_PRAGMA = "secret-scan: allow"


def mask(s):
    s = s.strip()
    return (s[:4] + "…" + "(%d chars)" % len(s)) if len(s) > 4 else "…"


def find_secrets(text):
    """Return a list of (line_no, pattern_name, masked_value) for one blob of text."""
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        if ALLOW_PRAGMA in line:
            continue
        for name, rx in SECRET_PATTERNS:
            m = rx.search(line)
            if not m:
                continue
            value = m.group(1) if m.groups() else m.group(0)
            if name in ("hard-coded secret", "credentials in URL") and _PLACEHOLDER.search(value):
                continue
            hits.append((i, name, mask(value)))
            break  # one finding per line is enough
    return hits


def redact(text):
    """Replace anything that matches a secret pattern with [REDACTED]."""
    for _, rx in SECRET_PATTERNS:
        text = rx.sub("[REDACTED]", text)
    return text


# ---------------------------------------------------------------- shell parsing

import shlex

_OPS = {";", "&&", "||", "|", "&", "|&", "\n", "(", ")"}


def split_segments(command):
    """Split a shell command line into simple commands (lists of words).

    Best effort: handles quotes and ; && || | & operators. On a parse error it falls
    back to whitespace splitting so a guard never crashes open.
    """
    try:
        lex = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=";&|()")
        lex.whitespace_split = True
        lex.commenters = ""
        tokens = list(lex)
    except ValueError:
        tokens = command.replace(";", " ; ").replace("&&", " && ").replace("||", " || ").replace("|", " | ").split()
    segs, cur = [], []
    for t in tokens:
        if t in _OPS or set(t) <= set(";&|()"):
            if cur:
                segs.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        segs.append(cur)
    return [strip_prefixes(s) for s in segs if s]


_PREFIX_CMDS = {"command", "builtin", "exec", "nohup", "time", "nice", "env", "then", "do", "else", "if", "while", "until", "!"}


def strip_prefixes(words):
    """Drop leading VAR=value assignments and wrappers like `env`, `nohup`, `time`."""
    i = 0
    while i < len(words):
        w = words[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w) or w in _PREFIX_CMDS:
            i += 1
            continue
        break
    return words[i:]


def git_args(words):
    """For a `git ...` segment return (subcommand, rest) with global options skipped, else (None, [])."""
    if not words or os.path.basename(words[0]) != "git":
        return None, []
    i = 1
    while i < len(words):
        w = words[i]
        if w in ("-C", "-c", "--git-dir", "--work-tree", "--namespace"):
            i += 2
            continue
        if w.startswith("-"):
            i += 1
            continue
        return w, words[i + 1:]
    return None, []
