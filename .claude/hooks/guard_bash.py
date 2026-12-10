#!/usr/bin/env python3
"""PreToolUse (Bash): block destructive shell commands, ask before risky ones.

DENY  -> Claude Code refuses the command and shows Claude the reason.
ASK   -> you get a permission prompt even if Bash is otherwise allowed.
Edit EXTRA_DENY / EXTRA_ASK below to add your own regexes (matched on the full command).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _hooklib import debug, git_args, pre_tool_decision, read_input, split_segments  # noqa: E402

EXTRA_DENY = [
    # (r"\bmy-prod-cli\s+drop\b", "drops production data"),
]
EXTRA_ASK = [
    # (r"\bkubectl\s+.*--context\s+prod", "targets the prod cluster"),
]

DANGER_RM_TARGETS = {"/", "/*", "~", "~/", "~/*", "$HOME", "$HOME/", "$HOME/*", "${HOME}", ".", "./", "..", "../", "*", ".*"}
SYSTEM_DIRS = re.compile(r"^/(bin|boot|dev|etc|home|lib|lib64|opt|private|proc|root|sbin|srv|sys|usr|var|System|Library|Applications|Users|Volumes)(/[^/]*)?/?$")

HOME_CHILD = re.compile(r"^(~|\$HOME|\$\{HOME\})/[^/]+/?$")  # ~/Documents, $HOME/code ...

RAW_DENY = [
    (r"\b(curl|wget)\b[^|;&]*\|\s*(sudo\s+)?(ba|z|da|k)?sh\b", "pipes a downloaded script straight into a shell"),
    (r"\b(curl|wget)\b[^|;&]*\|\s*(sudo\s+)?python[0-9.]*\b", "pipes a downloaded script straight into Python"),
    (r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", "fork bomb"),
    (r">\s*/dev/(sd[a-z]|disk[0-9]|nvme[0-9]|hd[a-z])", "writes directly to a disk device"),
    (r"(?i)\bdrop\s+(database|schema)\b", "drops a whole database/schema"),
]
RAW_ASK = [
    (r"(?i)\b(drop|truncate)\s+table\b", "drops or truncates a table"),
    (r"(?i)\bdelete\s+from\s+\w+\s*(;|$|\"|')", "DELETE without a WHERE clause"),
]


def check_segment(w):
    """Return (decision, reason) or None for one simple command."""
    name = os.path.basename(w[0])
    args = w[1:]

    # bash -c '...', sh -c, zsh -c, eval '...': check the inner command line too.
    if name in ("bash", "sh", "zsh", "dash", "ksh") and "-c" in args[:-1]:
        return check(args[args.index("-c") + 1])
    if name == "eval" and args:
        return check(" ".join(args))

    if name in ("sudo", "doas", "su"):
        return "deny", "runs a command as root (%s). Ask the user to run it themselves if it is really needed." % name

    if name == "rm":
        flags = "".join(a.lstrip("-") for a in args if a.startswith("-") and not a.startswith("--"))
        recursive = "r" in flags or "R" in flags or "--recursive" in args
        targets = [a for a in args if not a.startswith("-")]
        if recursive:
            for t in targets:
                tt = t.rstrip()
                if tt in DANGER_RM_TARGETS or SYSTEM_DIRS.match(tt) or HOME_CHILD.match(tt):
                    return "deny", "recursive delete of '%s' (home, root, a system folder or the whole current folder)." % t
        if "--no-preserve-root" in args:
            return "deny", "rm --no-preserve-root"

    if name in ("mkfs", "fdisk", "diskutil", "parted") or name.startswith("mkfs."):
        if name != "diskutil" or (args and args[0] in ("eraseDisk", "eraseVolume", "partitionDisk", "zeroDisk", "secureErase")):
            return "deny", "formats or repartitions a disk (%s)." % name
    if name == "dd" and any(a.startswith("of=/dev/") for a in args):
        return "deny", "dd writes to a device."
    if name in ("shutdown", "reboot", "halt", "poweroff"):
        return "deny", "%s would stop the machine." % name
    if name == "chmod" and any(a in ("777", "a+rwx", "-R777") for a in args) and any(a in ("-R", "--recursive") for a in args):
        return "deny", "recursive chmod 777 makes everything world-writable."

    sub, rest = git_args(w)
    if sub == "push":
        if any(a in ("-f", "--force") or (a.startswith("-") and not a.startswith("--") and "f" in a) for a in rest) \
                or any(a.startswith("+") for a in rest if not a.startswith("-")):
            return "deny", "git push --force rewrites remote history. Use --force-with-lease after checking with the user."
        if any(a.startswith("--force-with-lease") or a == "--force-if-includes" for a in rest):
            return "ask", "force-push (with lease)."
        if "--delete" in rest or "-d" in rest or any(a.startswith(":") for a in rest):
            return "ask", "deletes a remote branch."
        if any(re.search(r"(^|:)(main|master|production|prod|release)$", a) for a in rest if not a.startswith("-")):
            return "ask", "pushes directly to a protected branch."
    if sub == "reset" and "--hard" in rest:
        return "deny", "git reset --hard throws away uncommitted work. Use `git stash` first, or ask the user."
    if sub == "clean":
        f = "".join(a.lstrip("-") for a in rest if a.startswith("-") and not a.startswith("--"))
        if ("f" in f or "--force" in rest) and "n" not in f and "--dry-run" not in rest:
            return "deny", "git clean -f deletes untracked files for good. Run `git clean -n` to show the list to the user first."
    if sub in ("checkout", "restore") and ("." in rest or ":/" in rest) and "--staged" not in rest and "-S" not in rest:
        return "deny", "discards all uncommitted changes in the working tree."
    if sub == "branch" and any(a in ("-D",) or (a.startswith("-") and "D" in a and not a.startswith("--")) for a in rest):
        return "ask", "force-deletes a branch (unmerged commits can be lost)."
    if sub == "stash" and rest[:1] and rest[0] in ("drop", "clear"):
        return "ask", "drops stashed work."
    if sub in ("filter-branch", "filter-repo"):
        return "ask", "rewrites repository history."

    if name in ("npm", "pnpm", "yarn") and args[:1] == ["publish"]:
        return "ask", "publishes a package."
    if name == "cargo" and args[:1] == ["publish"]:
        return "ask", "publishes a crate."
    if name == "twine" and args[:1] == ["upload"] or name == "gem" and args[:1] == ["push"]:
        return "ask", "publishes a package."
    if name in ("terraform", "tofu") and args[:1] and args[0] in ("apply", "destroy"):
        return "ask", "changes real infrastructure (%s %s)." % (name, args[0])
    if name == "kubectl" and args[:1] and args[0] in ("delete", "drain", "replace"):
        return "ask", "kubectl %s changes a live cluster." % args[0]
    if name == "docker" and args[:2] in (["system", "prune"], ["volume", "prune"], ["volume", "rm"]):
        return "ask", "deletes Docker data."
    return None


def check(command):
    order = {"deny": 2, "ask": 1}
    best = None
    for rx, why in RAW_DENY + EXTRA_DENY:
        if re.search(rx, command):
            return "deny", why
    for seg in split_segments(command):
        r = check_segment(seg)
        if r and (best is None or order[r[0]] > order[best[0]]):
            best = r
            if r[0] == "deny":
                return best
    if best:
        return best
    for rx, why in RAW_ASK + EXTRA_ASK:
        if re.search(rx, command):
            return "ask", why
    return None


def main():
    data = read_input()
    if data.get("tool_name") not in ("Bash", "PowerShell"):
        return 0
    command = (data.get("tool_input") or {}).get("command") or ""
    r = check(command)
    if not r:
        debug("guard_bash", data, "allow: " + command[:200])
        return 0
    decision, why = r
    debug("guard_bash", data, "%s: %s :: %s" % (decision, why, command[:200]))
    prefix = "Blocked by guard_bash hook: " if decision == "deny" else "guard_bash hook wants confirmation: "
    pre_tool_decision(decision, prefix + why)
    return 0


if __name__ == "__main__":
    sys.exit(main())
