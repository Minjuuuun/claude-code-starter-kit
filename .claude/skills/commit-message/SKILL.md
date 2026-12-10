---
name: commit-message
description: Writes a Conventional Commits message (type, optional scope, subject, body, footer) from the currently staged git diff. Use when the user says "write a commit message", "commit message for this", "what should I call this commit", or asks to commit staged changes with a good message.
allowed-tools: Bash(git diff:*), Bash(git log:*), Bash(git status:*), Read
---

# Conventional commit message from the staged diff

Write one commit message that says what changed and why, in the format the
team's tooling can parse. Base it on what is staged — nothing else.

## Step 1 — Read what is staged

1. `git diff --staged --stat` then `git diff --staged`.
2. If nothing is staged, check `git status --short`. Tell the user nothing
   is staged and list the modified files. Do not stage files yourself
   unless the user asked you to commit.
3. `git log --oneline -15` to learn the repo's habits: does it already use
   Conventional Commits? Which scopes appear? Capitalised subjects or not?
   Follow the existing habit where it does not conflict with the spec.

## Step 2 — Pick the type

| Type | Use when the staged change… |
|---|---|
| `feat` | adds a capability a user or caller can see |
| `fix` | corrects wrong behaviour |
| `perf` | makes the same behaviour faster or lighter |
| `refactor` | restructures code with no behaviour change |
| `test` | only adds or changes tests |
| `docs` | only documentation or comments |
| `build` | build system, dependencies, packaging |
| `ci` | CI configuration |
| `chore` | maintenance that fits nothing above |
| `style` | formatting only |
| `revert` | reverts an earlier commit |

If the diff mixes a feature with an unrelated fix, say it should be two
commits and show how to split it (`git restore --staged <file>` when the
parts are in different files, `git restore --staged -p <file>` or
`git add -p` when they share a file), then write the message for the
larger part and a one-line message for the other.

## Step 3 — Scope

Optional. Use the module, package, or area name already used in the log
(`feat(auth): …`). If none is obvious, leave it out rather than invent one.

## Step 4 — Subject line

- Imperative mood: "add", "fix", "remove" — not "added" or "adds".
- Lower case after the colon unless the log shows otherwise.
- No trailing period. Whole first line ≤ 72 characters (aim for ~50).
- Say the effect, not the mechanics: `fix(cart): keep discount when
  quantity changes`, not `fix: change if statement in cart.js`.

## Step 5 — Body and footer

Add a body (after one blank line, wrapped at ~72 chars) when the why is not
obvious from the subject: the problem, the approach, side effects. Skip it
for trivial changes.

Footer rules:
- Breaking change: add `!` after type/scope **and** a footer
  `BREAKING CHANGE: <what breaks and how to migrate>`.
- Issue references if visible in branch name or diff: `Refs: #123` or
  `Closes: #123`. Never invent issue numbers.

## Output template

````
```
<type>(<scope>): <subject>

<body — optional>

<footer — optional>
```
Why this type: <one line>
<If relevant: "Consider splitting: …">
````

Return the message in a single fenced block so it can be copied directly.
Only run `git commit` if the user explicitly asked to commit; then use
`git commit -F` with a file or a heredoc so newlines survive.

## Don'ts

- Don't describe unstaged changes.
- Don't write "update files", "misc fixes", or "WIP".
- Don't list every file in the body; git already records that.
- Don't use `feat` for internal refactors to make a release look bigger.
- Don't add emoji, sign-offs or co-author lines unless the repo uses them.
