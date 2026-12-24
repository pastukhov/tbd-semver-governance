# GitHub governance setup

## Local commit validation

Run the installer from the target checkout with Bash and Git available.

```bash
"$SKILL_DIR/scripts/install_git_hooks.sh"
```

The hook depends on the validator at its installed path. Keep the skill there.
If another hook manager is active, integrate the validator into that manager.
Local hooks can be bypassed, so validate the PR commit range in CI too.

## Branch protection

Use Bash 4+, Python 3, Git and authenticated GitHub CLI. Confirm the target
repository and default branch. Check existing rulesets and classic protection,
including review counts, required contexts and their app IDs.

```bash
"$SKILL_DIR/scripts/enforce_github_branch_protection.sh" --dry-run
```

The script looks at check runs and commit statuses on the branch tip. When
both lists are empty it reads required contexts from branch metadata. A push
can run unrelated jobs and omit PR-only jobs. Compare with actual PR checks.
For this repository the explicit preview is

```bash
"$SKILL_DIR/scripts/enforce_github_branch_protection.sh" --dry-run \
  --check validate --check semver-tests --check codex-review-gate --required-approvals 0
```

Each explicit list replaces discovery. Zero approvals means no required human
approval. Confirm that the Codex gate runs and blocks unresolved review threads.
Use the target project's own names and approval policy elsewhere.

Applying the script replaces classic protection and enables automatic branch
deletion after merge. The JSON preview covers only the protection request.
It uses names alone and may lose app restrictions or other existing rules.
Stop if the proposed settings would weaken unrelated protections. Never use
`--allow-clear-checks` to work around discovery failures.

For an authorized configuration change, repeat the reviewed command without
`--dry-run` and verify both settings on GitHub. Report partial failures.

## Release diagnostics

Compare the default branch and tag patterns with workflow triggers. Check
checkout history, tag reachability and write permissions. A tag pushed with
the built-in GitHub Actions token normally does not trigger a second push
workflow. Consider a reusable release workflow called by the tagging job.
Keep a tag trigger for independently pushed tags and avoid duplicate releases.
