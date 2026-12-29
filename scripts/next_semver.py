#!/usr/bin/env python3
"""Print the next stable tag, or nothing if HEAD needs no release."""

import argparse
import re
import subprocess

NUMBER = r"(0|[1-9][0-9]*)"
TAG = re.compile(rf"v{NUMBER}\.{NUMBER}\.{NUMBER}")
SUBJECT = re.compile(r"([a-z]+)(?:\([a-z0-9._/-]+\))?(!)?:\s+\S")
BREAKING = re.compile(r"^BREAKING CHANGE:", re.MULTILINE)


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf-8", errors="replace")


def stable_tags():
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        raise SystemExit("Full history and tags required for release calculation")
    tags = git("tag", "--merged", "HEAD", "--list", "v*").splitlines()
    versions = {tuple(map(int, m.groups())): tag for tag in tags if (m := TAG.fullmatch(tag))}
    return versions


def latest_tag():
    versions = stable_tags()
    return versions[max(versions)] if versions else None


def next_tag(resume=False):
    versions = stable_tags()
    base = max(versions, default=(0, 0, 0))
    if resume and versions and versions[base] in git("tag", "--points-at", "HEAD").splitlines():
        return versions[base]
    revision = f"{versions[base]}..HEAD" if versions else "HEAD"
    bump = 0
    for message in git("log", "-z", "--format=%B", revision).split("\0"):
        subject, _, body = message.partition("\n")
        match = SUBJECT.match(subject)
        if (match and match[2]) or BREAKING.search(body):
            bump = 3
            break
        if match:
            bump = max(bump, {"feat": 2, "fix": 1}.get(match[1], 0))
    if not bump:
        return None
    version = list(base)
    version[-bump] += 1
    for i in range(1, bump):
        version[-i] = 0
    return "v" + ".".join(map(str, version))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", action="store_true", help="reuse a stable tag on HEAD")
    parser.add_argument("--latest-tag", action="store_true", help="latest stable tag reachable from HEAD")
    args = parser.parse_args()
    tag = latest_tag() if args.latest_tag else next_tag(args.resume)
    if tag:
        print(tag)
