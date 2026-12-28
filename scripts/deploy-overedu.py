"""Activate a static Overedu release through an administrator-installed SSH command."""

import fcntl
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path


SITE_ROOT = Path("/var/www/overedu")
COMMAND = re.compile(r"(deploy|rollback) ([0-9a-f]{40})")
MAX_BYTES = 512 * 1024 * 1024
MAX_FILES = 50_000


def check_release(release, commit):
    site = release / "overedu"
    marker = json.loads((site / "release.json").read_text(encoding="utf-8"))
    if marker != {"commit": commit}:
        raise ValueError("release marker does not match the requested commit")
    if not (site / "index.html").is_file() or not (site / "institution-articles/index.json").is_file():
        raise ValueError("release is missing the homepage or article index")


def extract_release(stream, staging):
    size = 0
    names = set()
    with tarfile.open(fileobj=stream, mode="r|gz") as archive:
        for member in archive:
            parts = member.name.split("/")
            if parts[0] != "overedu" or any(part in ("", ".", "..") or "\\" in part for part in parts):
                raise ValueError("archive contains an invalid path")
            if not (member.isdir() or member.isfile()) or member.issparse():
                raise ValueError("archive contains a non-regular file")
            if member.name in names:
                raise ValueError("archive contains a duplicate path")
            size += member.size
            if size > MAX_BYTES or len(names) >= MAX_FILES:
                raise ValueError("archive exceeds release limits")
            names.add(member.name)
            destination = staging.joinpath(*parts)
            if member.isdir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(member) as source, destination.open("xb") as target:
                    shutil.copyfileobj(source, target)


def valid_release(releases, release):
    return release.parent == releases and release.is_dir() and not release.is_symlink()


def active_release(root, releases):
    link = root / "current"
    if not link.is_symlink():
        raise ValueError("current is not a release symlink")
    target = link.resolve(strict=True)
    if not valid_release(releases, target):
        raise ValueError("current points outside the releases directory")
    return target


def activate(root, target):
    with tempfile.TemporaryDirectory(prefix=".switch-", dir=root) as directory:
        candidate = Path(directory) / "current"
        candidate.symlink_to(target, target_is_directory=True)
        candidate.replace(root / "current")


def apply_release(root, action, commit, stream):
    releases = root / "releases"
    target = releases / f"frontend-{commit}"
    with (root / ".publish.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = active_release(root, releases)
        if action == "rollback":
            if current != target:
                raise ValueError("requested release is no longer active")
            previous = releases / (target / ".previous-release").read_text(encoding="utf-8").strip()
            if previous == target or not valid_release(releases, previous):
                raise ValueError("previous release is missing or invalid")
            activate(root, previous)
            return previous

        with tempfile.TemporaryDirectory(prefix=".stage-", dir=releases) as directory:
            staging = Path(directory) / "release"
            staging.mkdir(mode=0o755)
            extract_release(stream, staging)
            check_release(staging, commit)
            if target.exists():
                if not valid_release(releases, target):
                    raise ValueError("release path already exists and is invalid")
                check_release(target, commit)
            else:
                staging.rename(target)
        if current != target:
            (target / ".previous-release").write_text(current.name + "\n", encoding="utf-8")
            activate(root, target)
        return target


def main():
    match = COMMAND.fullmatch(os.environ.get("SSH_ORIGINAL_COMMAND", ""))
    if len(sys.argv) != 1 or not match:
        print("Expected a restricted SSH deploy or rollback command with a commit SHA.", file=sys.stderr)
        return 2
    try:
        # The administrator-owned release tree is served by the existing nginx worker.
        os.umask(0o022)
        target = apply_release(SITE_ROOT, *match.groups(), sys.stdin.buffer)
    except (OSError, ValueError, tarfile.TarError) as error:
        print(f"Release command failed: {error}", file=sys.stderr)
        return 1
    print(f"Active release: {target.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
