---
name: tbd-semver-governance
description: Audit or configure trunk-based development, Conventional Commits, GitHub Rulesets for branch protection, PR review gates, and SemVer releases. Use for branch strategy, commit validation, PR delivery, CI policy, tagging, and release troubleshooting.
---

# Trunk-based development and SemVer

Work in the target repository. Resolve `SKILL_DIR` to the directory containing this
file. Run bundled tools as `"$SKILL_DIR/scripts/<script>"` from the target checkout.

## Choose the requested scope

- **Audit or advice** — inspect Git state, workflows and effective branch rules.
  Report discrepancies with evidence and suggested fixes. Leave settings and refs unchanged.
- **Configuration** — read [the setup guide](references/ci_cd_policy.md).
  Run `"$SKILL_DIR/scripts/github_ruleset.py" --dry-run` and compare the planned
  rules with effective branch rules, including inherited policies. Apply only
  requested changes. Verify the result with a second preview.
- **Code or PR work** — follow the delivery steps below. Installing hooks and changing
  repository settings are separate setup tasks.
- **Release investigation** — trace the merged commits, tag and release run separately.
  Identify the first missing step before proposing a retry.

## Deliver a change

1. Inspect `git status --short --branch`, the remote and the default branch. Preserve
   local edits. Use one long-lived branch and short-lived task branches based on
   the latest default branch. Reuse an existing task branch when appropriate.
2. Run project tests and validate commit subjects with
   `"$SKILL_DIR/scripts/validate_conventional_commit.sh" <message-file>`.
   Use `type(scope): subject` with optional scope and optional `!` before the colon.
3. Deliver through a PR only. When asked to publish, push the task branch and
   open a PR with verification results and risks. For squash merges, ensure the
   final message carries the intended version bump.
4. Before merging, verify required checks on the latest revision, required reviews,
   resolved conversations and branch freshness. Report pending or inaccessible
   checks explicitly. When Codex review is required, verify that the connector
   reviewed the current head SHA and that all findings are resolved. Merge only within the requested scope. After merge, verify
   automatic task branch deletion or remove the branch when authorized.

## Verify version and release

Inspect commits since the last release tag, or all history for the first release.
Apply the highest matching bump once.

| Signal | Bump |
| --- | --- |
| `!` before the colon or a `BREAKING CHANGE:` footer | Major |
| `feat` | Minor |
| `fix` | Patch |
| Other types alone | None |

Expect a version tag on the merged revision when a bump is due. Verify the
tag target, release workflow result and published artifacts independently.
See [release diagnostics](references/ci_cd_policy.md#release-diagnostics) if a tag exists without a release.
