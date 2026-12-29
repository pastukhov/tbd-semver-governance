# GitHub governance setup

## Local commit validation

Run the installer from the target checkout with Bash and Git available.

```bash
"$SKILL_DIR/scripts/install_git_hooks.sh"
```

The hook depends on the validator at its installed path. Keep the skill there.
If another hook manager is active, integrate the validator into that manager.
Local hooks can be bypassed, so validate the PR commit range in CI too.

## GitHub Rulesets

From the target checkout, inspect effective rules and preview the proposed repository
ruleset. Use Git, Python 3.8+ and an authenticated GitHub CLI.

```bash
gh api repos/{owner}/{repo}/rules/branches/main
"$SKILL_DIR/scripts/github_ruleset.py" --dry-run
```

Substitute the URL-encoded target branch for main. The script selects a repository
branch ruleset scoped exclusively to the exact branch ref. Inherited rules, patterns
and classic protection can apply alongside it. Inspect these before creating a
new ruleset. Multiple exact matches require `--ruleset-name`. A missing name
plans creation. Inactive matches require manual review.

Existing required checks take precedence over discovery. For a new policy without
explicit checks the script reads check runs and commit statuses on the branch tip.
Push checks can omit PR-only jobs. Verify names against a real PR. For this project:

```bash
"$SKILL_DIR/scripts/github_ruleset.py" --ruleset-name main-codex --dry-run \
  --check validate --check semver-tests --check ruleset-tests --check codex-review-gate
```

Explicit checks replace the list. Retained names keep their integration IDs.
New names accept any source until restricted in GitHub. Verify the expected app
before applying. Never use `--allow-clear-checks` to mask an API failure.

The policy blocks deletion and force pushes, requires PRs, dismisses stale
approvals, requires resolved conversations and makes checks strict. New rulesets
default to zero approvals. Only change review counts when requested.

Review the JSON and the operation on stderr. POST creates an active repository
ruleset. PUT updates only its rules, preserving unrelated rules and leaving scope,
bypass actors and enforcement untouched. Unchanged policies need no write.
With authorization and repository Administration write permission, repeat the
reviewed command without `--dry-run`, then verify effective rules and rerun the
preview. Import JSON through Settings → Rules → Rulesets for a new ruleset only.
Importing creates another ruleset. Classic protection and automatic branch
deletion settings are managed separately.

## Release diagnostics

Compare the default branch and tag patterns with workflow triggers. Check
checkout history, tag reachability and write permissions. A tag pushed with
the built-in GitHub Actions token normally does not trigger a second push
workflow. Consider a reusable release workflow called by the tagging job.
Keep a tag trigger for independently pushed tags and avoid duplicate releases.
