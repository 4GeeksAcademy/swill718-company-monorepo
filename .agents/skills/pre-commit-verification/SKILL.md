---
name: pre-commit-verification
description: Verify the intended changes and report commit readiness before a requested commit or when asked for a pre-commit check.
---

# Pre-commit verification

Use this skill before a requested commit, or when asked to assess changes for
commit readiness. It supports, but does not replace, the delivery workflow in
[AGENTS.md](../../../AGENTS.md). Invoking it does not authorize a commit.

## Input

Identify the requested outcome, acceptance criteria, and intended files. If the
intended scope is unclear, ask before staging or committing. Keep unrelated
changes intact and never include them implicitly.

## Procedure

1. Read the required context and applicable guidance in `AGENTS.md`. Inspect
   `git status --short`, the staged and unstaged diffs, and the contents of
   relevant untracked files. Do not rely on `git diff` to show untracked files.
2. Compare the intended changes with each acceptance criterion, including
   relevant failure and edge cases. Note any ambiguity or unverified behavior.
3. Run the smallest relevant existing tests, type checks, and builds. For
   documentation-only work, review links and consistency and run documentation
   checks if available. Record commands and outcomes; do not claim a check passed
   if it was not run.
4. Review the intended changes for correctness, unintended edits, documentation
   drift, and sensitive data. Update relevant context if the change makes it
   inaccurate. Do not expose sensitive content in the report.
5. If a commit is requested, confirm the intended files and inspect the staged
   diff after staging. If it differs from the verified changes, re-verify the
   affected content. Do not stage unrelated work.
6. Report using the format below. Commit only when explicitly requested and
   the repository workflow permits it. If validation failed or was blocked,
   disclose it and obtain explicit developer confirmation before committing.

## Required report

- **Scope:** intended files and any excluded unrelated changes.
- **Acceptance:** each criterion and its result: pass, fail, or unverified,
  with evidence or a reason.
- **Checks:** each command or documentation review and its result; identify
  skipped or blocked checks and why.
- **Review:** findings and their resolution, or state that none were found.
- **Commit readiness:** ready, blocked, or not assessed, with the reason.

## Acceptance criteria

The skill is complete only when all of the following are observable:

1. The report identifies the intended scope and distinguishes unrelated work.
2. Every requested acceptance criterion has a pass, fail, or unverified result
   backed by evidence or an explicit reason.
3. The report records relevant checks and their outcomes, including failures,
   skipped checks, and blockers; no unrun check is reported as passed.
4. The intended changes, including untracked files and any staged content,
   have been reviewed for correctness, documentation drift, and sensitive data,
   or the report identifies what could not be reviewed.
5. Readiness is blocked if a required criterion or check failed or is
   unverified. A readiness report alone is never permission to commit.

Example: for a documentation-only change, list the changed files, verify their
relative links and consistency, report those reviews and any documentation
checks, and mark readiness blocked if a required link cannot be verified.
