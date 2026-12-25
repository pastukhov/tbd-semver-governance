#!/usr/bin/env python3
"""Preview or enforce a repository ruleset for one GitHub branch."""

import argparse
import copy
import json
from itertools import count
import re
import subprocess
import sys
from urllib.parse import quote


def api(path, method="GET", body=None):
    cmd = ["gh", "api", "--method", method, path]
    if body is not None:
        cmd.extend(["--input", "-"])
    result = subprocess.run(cmd, input=json.dumps(body) if body is not None else None,
                            text=True, stdout=subprocess.PIPE, check=True)
    return json.loads(result.stdout)


def pages(path, key=None):
    separator = "&" if "?" in path else "?"
    for page in count(1):
        data = api(f"{path}{separator}per_page=100&page={page}")
        batch = data[key] if key else data
        yield from batch
        if len(batch) < 100:
            return


def find_ruleset(root, branch, name):
    ref = f"refs/heads/{branch}"
    matches = []
    for item in pages(f"{root}/rulesets?includes_parents=false"):
        if item["source_type"] != "Repository" or item["target"] != "branch":
            continue
        if name and item["name"] != name:
            continue
        detail = api(f"{root}/rulesets/{item['id']}")
        scope = detail["conditions"]["ref_name"]
        if not name and "~DEFAULT_BRANCH" in scope["include"] and branch == api(root)["default_branch"]:
            raise ValueError("Dynamic default-branch ruleset found. Review scope before creating a named ruleset")
        if scope == {"include": [ref], "exclude": []}:
            matches.append(detail)
        elif name:
            raise ValueError("Named ruleset does not exclusively target " + ref)
    if len(matches) > 1:
        raise ValueError("Multiple matching rulesets. Specify --ruleset-name")
    if matches:
        if matches[0]["enforcement"] != "active":
            raise ValueError("Refusing to activate an inactive ruleset")
        return matches[0]
    return None


def discover(root, branch):
    sha = api(f"{root}/commits/{quote(branch, safe='')}")["sha"]
    commit = f"{root}/commits/{sha}"
    names = {status["context"] for status in pages(commit + "/statuses")}
    names.update(run["name"] for run in pages(commit + "/check-runs", "check_runs"))
    return sorted(name for name in names if name.strip())


def build(root, branch, current, args):
    rules = copy.deepcopy(current["rules"]) if current else []
    by_type = {rule["type"]: rule for rule in rules}
    for kind in ("deletion", "non_fast_forward", "pull_request"):
        if kind not in by_type:
            by_type[kind] = {"type": kind}
            rules.append(by_type[kind])

    pr = by_type["pull_request"].setdefault("parameters", {})
    pr.setdefault("required_approving_review_count", 0)
    pr.setdefault("require_code_owner_review", False)
    pr.setdefault("require_last_push_approval", False)
    pr.update(dismiss_stale_reviews_on_push=True, required_review_thread_resolution=True)
    if args.required_approvals is not None:
        pr["required_approving_review_count"] = args.required_approvals

    kind = "required_status_checks"
    status = by_type.get(kind, {"type": kind, "parameters": {}})
    params = status["parameters"]
    previous = params.get(kind, [])
    names = args.check or [c["context"] for c in previous] or discover(root, branch)
    if any(not name.strip() for name in names):
        raise ValueError("Blank check name")
    if names:
        # Keep distinct integrations even when they share a context.
        params[kind] = []
        for name in dict.fromkeys(names):
            existing = [c for c in previous if c["context"] == name]
            params[kind].extend(existing or [{"context": name}])
        params["strict_required_status_checks_policy"] = True
        if kind not in by_type:
            rules.append(status)
    elif not args.allow_clear_checks:
        raise ValueError("No checks detected. Pass --check explicitly")
    elif kind in by_type:
        rules.remove(status)

    payload = {
        "name": current["name"] if current else args.ruleset_name or f"{branch}-governance",
        "target": "branch", "enforcement": "active",
        "conditions": {"ref_name": {"include": [f"refs/heads/{branch}"], "exclude": []}},
        "rules": rules,
    }
    if current is None:
        payload["bypass_actors"] = []
    elif "bypass_actors" in current:
        payload["bypass_actors"] = current["bypass_actors"]
    else:
        print("Warning: bypass_actors unavailable. Do not import this incomplete preview.",
              file=sys.stderr)
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", help="owner/repo (defaults to current GitHub repository)")
    parser.add_argument("--branch", help="defaults to repository default branch")
    parser.add_argument("--ruleset-name", help="select or create a named ruleset")
    parser.add_argument("--check", action="append", help="replace check list (repeatable)")
    parser.add_argument("--required-approvals", type=int, choices=range(7))
    parser.add_argument("--allow-clear-checks", action="store_true",
                        help="allow a policy without checks if discovery returns none")
    parser.add_argument("--dry-run", action="store_true", help="print import JSON without writing")
    args = parser.parse_args(argv)
    repo = args.repo or subprocess.check_output(
        ["gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"],
        text=True).strip()
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or any(part in (".", "..") for part in repo.split("/")):
        parser.error("Expected --repo owner/repo")
    root = f"repos/{repo}"
    branch = args.branch or api(root)["default_branch"]
    subprocess.run(["git", "check-ref-format", "refs/heads/" + branch], check=True)
    current = find_ruleset(root, branch, args.ruleset_name)
    payload = build(root, branch, current, args)
    path = root + "/rulesets"
    method, body = "POST", payload
    if current:
        path += f"/{current['id']}"
        method = "PUT" if current["rules"] != payload["rules"] else "unchanged"
        body = {"rules": payload["rules"]}
    print(f"{method} {path} ({branch})", file=sys.stderr)
    if args.dry_run:
        print(json.dumps(payload, indent=2))
    elif method != "unchanged":
        if current and api(path)["updated_at"] != current["updated_at"]:
            raise ValueError("Ruleset changed during planning. Retry --dry-run")
        result = api(path, method, body)
        print(f"Saved ruleset {result['name']} (id {result['id']})")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
        sys.exit(f"Ruleset operation failed: {exc}")
