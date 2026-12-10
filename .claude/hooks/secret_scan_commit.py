#!/usr/bin/env python3
"""PreToolUse (Bash): before Claude runs `git commit`, scan what is about to be committed
for API keys, tokens, private keys and hard-coded passwords. Blocks the commit if found.

What is scanned:
  - plain `git commit`           -> the staged diff (added lines only)
  - `git commit -a` / `-am`      -> all tracked changes
  - `git add … && git commit …`  -> all tracked changes + untracked files (the add hasn't run yet)
False positive? Put `secret-scan: allow` in a comment on that line.
Findings are shown masked (first 4 characters only) — the hook never prints a secret.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _hooklib import debug, find_secrets, git_args, pre_tool_decision, project_dir, read_input, split_segments  # noqa: E402

MAX_FILE_BYTES = 1_000_000
MAX_FINDINGS = 10


def git(root, *args):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=30, errors="replace")
    return r.stdout if r.returncode == 0 else ""


def added_lines_by_file(diff):
    """Parse unified diff -> {file: [(new_line_no, text)]} for added lines."""
    out, cur, n = {}, None, 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            p = line[4:]
            cur = p[2:] if p.startswith("b/") else None
        elif line.startswith("@@"):
            try:
                n = int(line.split("+", 1)[1].split(",")[0].split(" ")[0]) - 1
            except (IndexError, ValueError):
                n = 0
        elif cur and line.startswith("+") and not line.startswith("+++"):
            n += 1
            out.setdefault(cur, []).append((n, line[1:]))
        elif cur and not line.startswith("-"):
            n += 1
    return out


def scan(root, wide):
    findings = []
    diff = git(root, "diff", "HEAD" if wide else "--cached", "--no-color", "--unified=0", "--no-ext-diff")
    if not diff and wide:  # no HEAD yet (first commit)
        diff = git(root, "diff", "--cached", "--no-color", "--unified=0") + git(root, "diff", "--no-color", "--unified=0")
    for f, lines in added_lines_by_file(diff).items():
        text = "\n".join(t for _, t in lines)
        for i, name, masked in find_secrets(text):
            findings.append((f, lines[i - 1][0], name, masked))
    if wide:
        for f in git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
            p = os.path.join(root, f)
            if not f or not os.path.isfile(p) or os.path.getsize(p) > MAX_FILE_BYTES:
                continue
            try:
                with open(p, encoding="utf-8", errors="strict") as fh:
                    text = fh.read()
            except (UnicodeDecodeError, OSError):
                continue  # binary
            for ln, name, masked in find_secrets(text):
                findings.append((f, ln, name, masked))
    return findings


def main():
    data = read_input()
    if data.get("tool_name") != "Bash":
        return 0
    command = (data.get("tool_input") or {}).get("command") or ""
    if "commit" not in command:
        return 0
    commit, wide = False, False
    for seg in split_segments(command):
        sub, rest = git_args(seg)
        if sub == "add":
            wide = True
        if sub == "commit":
            commit = True
            if any(a == "--all" or (a.startswith("-") and not a.startswith("--") and "a" in a) for a in rest):
                wide = True
    if not commit:
        return 0
    root = project_dir(data)
    findings = scan(root, wide)
    debug("secret_scan_commit", data, "%d finding(s) wide=%s" % (len(findings), wide))
    if not findings:
        return 0
    lines = ["%s:%d  %s  (%s)" % (f, ln, name, masked) for f, ln, name, masked in findings[:MAX_FINDINGS]]
    if len(findings) > MAX_FINDINGS:
        lines.append("… and %d more" % (len(findings) - MAX_FINDINGS))
    reason = ("Blocked by secret_scan_commit hook: the commit would include what looks like secrets:\n  "
              + "\n  ".join(lines)
              + "\nMove them to environment variables or an ignored .env file, unstage, and commit again. "
                "Tell the user which files were affected. If a line is a false positive, add the comment `secret-scan: allow` on it.")
    pre_tool_decision("deny", reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
