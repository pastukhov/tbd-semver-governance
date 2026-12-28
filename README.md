# TBD + SemVer Governance Skill

A reusable Codex skill that enforces a strict Trunk-Based Development workflow with SemVer versioning derived from Conventional Commits.

The repository contains the skill definition, governance scripts, and CI automation to keep pull requests and releases consistent.

## Install This Skill

Install by placing this repository in your Codex skills directory:

```bash
export CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
mkdir -p "$CODEX_HOME/skills"
git clone git@github.com:pastukhov/tbd-semver-governance.git \
  "$CODEX_HOME/skills/tbd-semver-governance"
```

Verify installation:

```bash
test -f "$CODEX_HOME/skills/tbd-semver-governance/SKILL.md" && echo "installed"
```

Then invoke the skill in Codex with:

```text
$tbd-semver-governance
```

## What This Skill Enforces

- Exactly one long-lived branch (default branch).
- All work starts from the latest default-branch commit.
- Changes are merged only through pull requests.
- Conventional Commits are mandatory.
- SemVer versioning is computed from commit history.
- GitHub Rulesets and review gates are automated for GitHub repositories.

## Repository Layout

- `SKILL.md` - skill behavior and execution workflow.
- `AGENTS.md` - contributor and agent operating rules for this repository.
- `agents/openai.yaml` - skill UI metadata.
- `scripts/` - executable governance tooling.
- `references/` - supporting policy reference.
- `.github/workflows/` - Codex review automation and gate checks.

## Quick Start

### 1) Install local commit message validation

```bash
scripts/install_git_hooks.sh
```

### 2) Validate skill structure

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator/scripts/quick_validate.py" .
```

### 3) Preview GitHub Rulesets

Run from the target checkout with Git, Python 3.8+ and authenticated GitHub CLI.

```bash
scripts/github_ruleset.py --dry-run
scripts/github_ruleset.py --ruleset-name main-codex --dry-run \
  --check validate --check semver-tests --check ruleset-tests --check codex-review-gate
```

See [Ruleset setup](references/ci_cd_policy.md#github-rulesets) before applying changes.

## Script Reference

### `scripts/validate_conventional_commit.sh`
Checks a commit message file against Conventional Commits.

Example:

```bash
scripts/validate_conventional_commit.sh .git/COMMIT_EDITMSG
```

### `scripts/install_git_hooks.sh`
Installs a `commit-msg` hook that runs the validator script.

### `scripts/github_ruleset.py`

Manage one repository branch ruleset with the GitHub Rulesets API.
The existing `scripts/enforce_github_branch_protection.sh` forwards the same flags.

- `--repo owner/repo` and `--branch branch` override repository and default branch detection.
- `--ruleset-name name` selects an exact name or creates it if missing.
- `--check name` replaces the required list. Repeat for every desired context.
- `--required-approvals N` sets 0–6 approvals. Omit to preserve the current count.
- `--allow-clear-checks` permits a ruleset without checks if discovery returns none.
- `--dry-run` prints importable JSON to stdout and the operation to stderr.
  If GitHub hides bypass actors, the preview omits that field and warns on stderr. Do not import incomplete previews.
  Without `--dry-run`, the script can write to GitHub.

Run offline tests with `python3 -B -m unittest discover -s tests -v`.

## CI Automation

- `codex-review-gate.yml` requires an authentic completed Codex connector v1 summary for the exact current PR head with **both** finding flags false, no exact-head inline findings and all conversations resolved.
- Enable automatic Codex reviews on every push in the connector settings. Otherwise comment `@codex review` after pushing. The gate runs only from trusted main, verifies the latest normal CI attempt including all three jobs against authoritative current main, and publishes a status on the exact PR head without checking out PR code. It refreshes on CI and authentic review events; main advancement invalidates stale proof.
- Require `validate`, `semver-tests`, `ruleset-tests`, `codex-review-gate` and conversation resolution on main. Bind each check to its verified GitHub Actions app after actual proof, keep strict checks and no bypass. Missing, stale or unrecognized review metadata blocks the gate.

## Recommended Development Flow

1. Create a short-lived branch from latest `origin/main`.
2. Implement and validate changes locally.
3. Open PR to `main`.
4. Resolve Codex and CI feedback.
5. Merge only when required checks pass.

## Troubleshooting

- `gh is not authenticated`: run `gh auth login`.
- Missing required checks in auto-detection: pass explicit `--check` values.
- Commit blocked locally: fix commit message to Conventional Commit format.

## Release pipeline

With full Git history and tags, run `python3 scripts/next_semver.py` (Python 3.8+).
It prints the next stable tag or nothing when no release is due. It never writes
Git refs. The base is the highest stable `vMAJOR.MINOR.PATCH` reachable from HEAD,
or `0.0.0` for the first release. Run `bash tests/next_semver.sh` for isolated tests.

On pushes to main, the tagging job pushes the annotated tag and calls
`release-on-tag.yml` directly. This avoids relying on a push event from
`GITHUB_TOKEN`. Separately pushed version tags use the same release job.
A scheduled and manually dispatchable reconciliation on main checks the latest tagged release first and republishes only when absent, including after token-created merges suppress push events or a later docs-only commit. API errors fail closed. Run `bash tests/pending_release.sh` for offline reconciliation tests.
