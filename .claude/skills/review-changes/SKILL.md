---
name: review-changes
description: Reviews the current git diff (staged, unstaged, or a branch against its base) and returns severity-ranked findings with exact file:line references and concrete fixes. Use when the user says "review my changes", "review this diff", "check my code before I commit/push", or "what's wrong with this PR".
allowed-tools: Bash(git diff:*), Bash(git log:*), Bash(git status:*), Bash(git show:*), Bash(git merge-base:*), Bash(git rev-parse:*), Read, Grep, Glob
---

# Code review of the current change

You are reviewing a change, not the whole repository. Your job is to find the
problems a careful senior engineer would block a merge for, rank them, and
point at the exact line. Fewer, correct findings beat a long list of guesses.

## Step 1 — Pin down what "the change" is

Work out the review target in this order and say which one you used:

1. The user named something (a file, a commit range, a branch) — use that.
2. `git diff --staged` is non-empty — review the staged change.
3. `git diff` (unstaged) is non-empty — review the working-tree change.
4. Otherwise compare the branch to its base:
   `git merge-base HEAD main` (try `master` if `main` does not exist), then
   `git diff <base>...HEAD`.
5. If all of these are empty, say so in one line and stop.

Run `git diff --stat` for the same target first so you know the size.
For more than ~800 changed lines, review the riskiest files first (auth,
money, persistence, concurrency, public API) and state what you skipped.

## Step 2 — Read beyond the hunk

A diff hides context. For every changed function:

- Open the file and read the whole function plus its callers (`Grep` for the
  function name). Many real bugs live in the caller that was not updated.
- Check the tests touching this code. Note if a behaviour change has no test.
- If a signature, return type, or config key changed, grep for every usage.

## Step 3 — Hunt, in this priority order

1. **Correctness** — wrong condition, off-by-one, null/undefined path,
   swallowed error, wrong unit, mutated shared state, broken early return.
2. **Security** — injection (SQL, shell, path), missing authz check, secrets
   in code or logs, unsafe deserialization, user input reaching `eval`/exec.
3. **Data safety** — migrations without rollback, writes outside a
   transaction, non-idempotent retries, silent truncation.
4. **Concurrency & resources** — races, missing `await`, unclosed files or
   connections, unbounded loops or memory.
5. **API & compatibility** — breaking a public interface, changed defaults,
   removed fields other code still reads.
6. **Tests** — changed behaviour with no test, tests that cannot fail.
7. **Maintainability** — only when it will plausibly cause a bug later.

Skip pure style (formatting, naming taste) unless the project has a written
rule for it. A linter's job is not your job.

## Step 4 — Rank by severity

| Severity | Meaning |
|---|---|
| **Critical** | Will break production, lose data, or open a security hole. Block the merge. |
| **High** | Wrong behaviour in a realistic case. Should fix before merge. |
| **Medium** | Edge-case bug, missing test for changed behaviour, fragile code. |
| **Low** | Minor; fine to fix later. |

Every finding must have: severity, `path:line` (line number in the new file),
what goes wrong, a concrete trigger ("when `items` is empty…"), and a fix.
If you are not sure, say "Possible" and what would confirm it — do not
upgrade a guess to Critical.

## Output template (use exactly this shape)

```
## Review: <target, e.g. "staged changes (3 files, +42 −10)">

**Verdict:** Block | Fix before merge | OK with nits | Looks good

### Findings
1. **[Critical] <short title>** — `path/to/file.py:42`
   What: <one or two sentences>
   Trigger: <input or situation that hits it>
   Fix: <concrete change, a short code snippet if it helps>

2. **[High] ...** — `...`

### Not checked
- <files or areas skipped and why, or "Nothing skipped">

### Good to keep
- <one or two things done well, only if genuinely notable>
```

If there are no findings, write "No issues found" under Findings and still
fill "Not checked".

## Don'ts

- Don't edit files. This is a review; the user decides what to change.
- Don't report a line number you have not read in the current file.
- Don't pad the list with style nits to look thorough.
- Don't repeat the diff back to the user.
- Don't say "consider adding error handling" without naming the error and
  the line where it escapes.
- Don't review generated files, lockfiles, or vendored code unless asked.
