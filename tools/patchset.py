#!/usr/bin/env python3
"""Replay the committed patchset as an isolated Git application snapshot."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".work"
GIT_ENV = {
    **{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_NO_REPLACE_OBJECTS": "1",
    "GIT_TERMINAL_PROMPT": "0",
}


def git(repo, *args, data=None, env=GIT_ENV):
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "credential.helper=", "-c", "core.hooksPath=/dev/null", *args],
        input=data,
        stdout=subprocess.PIPE,
        check=True,
        env=env,
    ).stdout


def git_text(repo, *args):
    return git(repo, *args).decode().strip()


def patch_inputs(maintenance, groups):
    if not isinstance(groups, list) or not groups:
        raise ValueError("patches must be a non-empty ordered list of feature groups")

    patches = {}
    tests = []
    for group in groups:
        if not isinstance(group, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", group) or group in patches:
            raise ValueError(f"invalid or duplicate patch group: {group!r}")
        directory = f"{maintenance}:patches/{group}"
        git(ROOT, "cat-file", "-e", f"{directory}/README.md")
        patches[group] = git(ROOT, "show", f"{directory}/changes.patch")
        contract = json.loads(git(ROOT, "show", f"{directory}/tests.json"))["bun_test"]
        if not isinstance(contract, list) or not contract or not all(
            isinstance(path, str) and re.fullmatch(r"tests/[a-zA-Z0-9_-]+\.test\.ts", path) for path in contract
        ):
            raise ValueError(f"{group}/tests.json must list Bun tests from the application tests directory")
        tests.extend(contract)
    return patches, list(dict.fromkeys(tests))


def replay(target, upstream, maintenance, patches, tests, branch, snapshot, message, source):
    tag_ref = f"refs/tags/{upstream['tag']}"
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="replay-", dir=target.parent) as temporary:
        repo = Path(temporary) / "application"
        repo.mkdir()
        git(repo, "init", "--quiet", "--object-format=sha1")
        git(repo, "fetch", "--no-tags", "--no-write-fetch-head", "--", source, f"{tag_ref}:{tag_ref}")
        base = git_text(repo, "rev-parse", f"{tag_ref}^{{commit}}")
        if base != upstream["commit"]:
            raise ValueError(f"{tag_ref} resolves to {base}, expected {upstream['commit']}")
        if git_text(repo, "rev-parse", "--is-shallow-repository") != "false":
            raise ValueError("the application requires complete upstream history")

        git(repo, "read-tree", base)
        for group, patch in patches.items():
            print(f"Applying {group}", file=sys.stderr)
            git(repo, "apply", "--cached", "--whitespace=error", data=patch)
        tree = git_text(repo, "write-tree")
        if git(repo, "ls-tree", tree, "--", ".github/workflows"):
            raise ValueError("the application tree must have no active GitHub Actions workflows")
        date = f"@{git_text(ROOT, 'show', '-s', '--format=%ct', maintenance)} +0000"
        identity = {
            **GIT_ENV,
            "GIT_AUTHOR_NAME": "copilot-proxy patchset",
            "GIT_AUTHOR_EMAIL": "patchset@users.noreply.github.com",
            "GIT_AUTHOR_DATE": date,
            "GIT_COMMITTER_NAME": "copilot-proxy patchset",
            "GIT_COMMITTER_EMAIL": "patchset@users.noreply.github.com",
            "GIT_COMMITTER_DATE": date,
        }
        commit = git(repo, "commit-tree", tree, "-p", base, "-m", message, env=identity).decode().strip()
        git(repo, "branch", snapshot, commit)
        # The index was populated without checking out files. Start the switch with an empty index.
        git(repo, "read-tree", "--empty")
        git(repo, "switch", "--quiet", "--create", branch, commit)
        validate_tests(repo, tests)
        repo.rename(target)


def validate_tests(repo, tests):
    for test in tests:
        if not (repo / test).is_file():
            raise ValueError(f"test contract names a missing application test: {test}")


def generate(args):
    maintenance = git_text(ROOT, "rev-parse", "HEAD^{commit}")
    manifest = json.loads(git(ROOT, "show", f"{maintenance}:patchset.json"))
    upstream = manifest["upstream"]
    tag = upstream["tag"]
    base = upstream["commit"]
    revision = manifest["revision"]
    if not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+\.git", upstream["repository"]):
        raise ValueError("upstream repository must be a public GitHub HTTPS URL")
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag) or not re.fullmatch(r"[0-9a-f]{40}", base):
        raise ValueError("upstream requires an exact vMAJOR.MINOR.PATCH tag and its peeled commit SHA")
    if type(revision) is not int or revision < 1:
        raise ValueError("revision must be a positive integer")
    release = f"patchset-{tag}" if revision == 1 else f"patchset-{tag}-r{revision}"
    branch = f"application/{tag}"
    snapshot = f"snapshots/{tag}/{maintenance}"
    message = f"Apply copilot-proxy patchset to {tag}\n\nMaintenance-Commit: {maintenance}\nUpstream-Commit: {base}"
    target = (ROOT / args.output if args.output else WORK / "applications" / maintenance).resolve()
    if WORK.resolve() != WORK or not target.is_relative_to(WORK) or target == WORK:
        raise ValueError("application output must be inside this checkout's .work directory")
    patches, tests = patch_inputs(maintenance, manifest["patches"])

    if not target.exists():
        source = upstream["repository"]
        if args.upstream_repo:
            source = str(args.upstream_repo.resolve(strict=True))
            if git_text(source, "rev-parse", "--is-shallow-repository") != "false":
                raise ValueError("--upstream-repo must have complete upstream history")
        replay(target, upstream, maintenance, patches, tests, branch, snapshot, message, source)

    if not (target / ".git").is_dir():
        raise ValueError(f"application output exists and is not an isolated Git checkout: {target}")
    commit = git_text(target, "rev-parse", "HEAD^{commit}")
    if (
        git_text(target, "symbolic-ref", "--short", "HEAD") != branch
        or git_text(target, "rev-parse", f"refs/heads/{snapshot}") != commit
        or git_text(target, "show", "-s", "--format=%B", commit) != message
        or git_text(target, "rev-parse", "HEAD^", f"refs/tags/{tag}^{{commit}}") != f"{base}\n{base}"
        or git_text(target, "status", "--porcelain")
    ):
        raise ValueError(f"application output differs from the requested clean snapshot: {target}. Use a fresh --output path.")
    validate_tests(target, tests)

    print(json.dumps({
        "maintenance": maintenance,
        "upstream_tag": tag,
        "upstream_commit": base,
        "application_branch": branch,
        "application_snapshot": snapshot,
        "application_commit": commit,
        "application_tree": git_text(target, "rev-parse", "HEAD^{tree}"),
        "release": release,
        "path": str(target),
        "bun_test": tests,
    }, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("generate", help="replay the patchset at HEAD and print its identity as JSON")
    command.add_argument("--output", type=Path, help="alternate application path under .work")
    command.add_argument("--upstream-repo", type=Path, help="fetch the pinned tag from a local Git repository")
    try:
        generate(parser.parse_args())
    except (KeyError, OSError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Patchset replay failed: {error}")


if __name__ == "__main__":
    main()
