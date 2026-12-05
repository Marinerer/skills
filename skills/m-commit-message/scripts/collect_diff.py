#!/usr/bin/env python3
"""Collect read-only Git context for a commit-message draft."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import difflib
from io import StringIO
import json
import os
from pathlib import Path
import stat
import subprocess
import sys


MAX_FILE_UNITS = 512 * 1024
MAX_FILE_LINES = 20_000
MAX_FILE_BYTES = MAX_FILE_UNITS * 4
MAX_DIFF_UNITS = 70_000
MAX_DIFFS = 51
BINARY_MARKER = "# Binary file contents omitted."


@dataclass
class Change:
    status: str
    path: str
    old_path: str
    old_mode: str = "000000"
    new_mode: str = "000000"
    old_oid: str = ""
    new_oid: str = ""


@dataclass
class Content:
    text: str = ""
    marker: str = ""


def git(repo: Path, *args: str, input_data: bytes | None = None) -> bytes:
    return subprocess.run(
        ["git", "--no-pager", "-C", str(repo), *args],
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1"},
        input=input_data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    ).stdout


def tracked(repo: Path, *scope: str) -> list[Change]:
    raw = git(
        repo, "diff", "--raw", "-z", "--no-abbrev", "--find-renames",
        "--no-ext-diff", "--no-textconv", "--ignore-submodules=none",
        "--diff-filter=ACDMRT", *scope, "--",
    )
    fields = iter(raw.rstrip(b"\0").split(b"\0"))
    changes = []
    for header in fields:
        if not header:
            break
        old_mode, new_mode, old_oid, new_oid, status = header[1:].decode("ascii").split()
        old_path = os.fsdecode(next(fields))
        path = os.fsdecode(next(fields)) if status[0] in "RC" else old_path
        changes.append(Change(status[0], path, old_path, old_mode, new_mode, old_oid, new_oid))
    return changes


def select_changes(repo: Path, staged_only: bool, include_unstaged: bool) -> tuple[str, list[Change]]:
    staged = tracked(repo, "--cached")
    if staged_only or (staged and not include_unstaged):
        return "staged", staged

    if include_unstaged:
        try:
            base = git(repo, "rev-parse", "--verify", "HEAD^{tree}").decode("ascii").strip()
        except subprocess.CalledProcessError:
            base = git(repo, "hash-object", "-t", "tree", "--stdin", input_data=b"").decode("ascii").strip()
        scope = "combined"
        changes = tracked(repo, base)
    else:
        scope = "working-tree"
        changes = tracked(repo)

    by_path = {change.path: change for change in changes}
    untracked = git(repo, "ls-files", "--others", "--exclude-standard", "-z")
    for entry in filter(None, untracked.split(b"\0")):
        path = os.fsdecode(entry)
        existing = by_path.get(path)
        if existing is None:
            by_path[path] = Change("A", path, path, new_mode="100644")
        elif include_unstaged and existing.status == "D":
            by_path[path] = replace(existing, status="M", new_mode="")
    return scope, list(by_path.values())


def binary_paths(repo: Path, changes: list[Change], scope: str) -> set[str]:
    paths = {os.fsencode(path) for change in changes for path in (change.old_path, change.path)}
    if not paths:
        return set()
    options = ["--cached"] if scope == "staged" else []
    result = git(repo, "check-attr", "--stdin", "-z", *options, "diff", input_data=b"\0".join(paths) + b"\0")
    fields = result.split(b"\0")
    paths_and_drivers = list(zip(fields[::3], fields[2::3]))
    binary_drivers = {b"unset"}
    for driver in {value for _, value in paths_and_drivers} - {b"set", b"unset", b"unspecified"}:
        try:
            configured = git(repo, "config", "--type=bool", "--get", f"diff.{os.fsdecode(driver)}.binary")
        except subprocess.CalledProcessError as error:
            if error.returncode != 1:
                raise
        else:
            if configured.strip() == b"true":
                binary_drivers.add(driver)
    return {os.fsdecode(path) for path, driver in paths_and_drivers if driver in binary_drivers}


def text_units(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


def describe_content(data: bytes) -> Content:
    if b"\0" in data:
        return Content(marker="binary")
    if len(data) > MAX_FILE_BYTES:
        return Content(marker="oversized")
    text = data.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    if text_units(text) > MAX_FILE_UNITS or text.count("\n") >= MAX_FILE_LINES:
        return Content(marker="oversized")
    return Content(text=text)


def read_blob(repo: Path, oid: str) -> Content:
    size = int(git(repo, "cat-file", "-s", oid))
    if size > MAX_FILE_BYTES:
        return Content(marker="oversized")
    return describe_content(git(repo, "cat-file", "blob", oid))


def read_worktree(repo: Path, relative: str) -> Content:
    path = repo / relative
    mode = path.lstat().st_mode
    if stat.S_ISLNK(mode):
        return describe_content(os.fsencode(os.readlink(path)))
    if not stat.S_ISREG(mode):
        return Content(marker="unavailable")
    with path.open("rb") as stream:
        return describe_content(stream.read(MAX_FILE_BYTES + 1))


def label(path: str) -> str:
    if any(ord(char) < 32 or 0xD800 <= ord(char) <= 0xDFFF for char in path):
        return json.dumps(path)
    return path


def render_diff(repo: Path, change: Change, scope: str, binary: set[str]) -> str:
    old_label, new_label = label(f"a/{change.old_path}"), label(f"b/{change.path}")
    header = [f"diff --git {old_label} {new_label}"]
    if change.status == "A":
        header.append("new file")
    elif change.status == "D":
        header.append("deleted file")
    elif change.new_mode and change.old_mode != change.new_mode:
        header.extend((f"old mode {change.old_mode}", f"new mode {change.new_mode}"))
    if change.status in "RC":
        action = "rename" if change.status == "R" else "copy"
        header.extend((f"{action} from {label(change.old_path)}", f"{action} to {label(change.path)}"))
    if "160000" in {change.old_mode, change.new_mode}:
        return "\n".join([*header, "# Submodule reference changed."])
    if change.old_path in binary or change.path in binary:
        return "\n".join([*header, BINARY_MARKER])

    try:
        before = Content() if change.status == "A" else read_blob(repo, change.old_oid)
        if change.status == "D":
            after = Content()
        elif scope == "staged":
            after = read_blob(repo, change.new_oid)
        else:
            after = read_worktree(repo, change.path)
    except FileNotFoundError:
        return ""

    markers = {before.marker, after.marker}
    if "unavailable" in markers:
        return ""
    if "binary" in markers:
        return "\n".join([*header, BINARY_MARKER])
    if "oversized" in markers:
        return "\n".join([*header, f"# Full diff omitted for this large file. Status: {change.status}."])
    if before.text != after.text:
        diff = difflib.unified_diff(
            StringIO(before.text).readlines(), StringIO(after.text).readlines(),
            fromfile="/dev/null" if change.status == "A" else old_label,
            tofile="/dev/null" if change.status == "D" else new_label,
        )
        for line in diff:
            header.append(line.removesuffix("\n"))
            if not line.endswith("\n"):
                header.append(r"\ No newline at end of file")
    elif len(header) == 1:
        return ""
    return "\n".join(header)


def fit_diff(diff: str, limit: int) -> tuple[str, bool]:
    data = diff.encode("utf-16-le")
    if len(data) <= limit * 2:
        return diff, False

    marker = "\n# Diff shortened to share the input budget.\n"
    available = limit - len(marker)
    head_bytes = available * 3 // 4 * 2
    tail_bytes = available * 2 - head_bytes
    head = data[:head_bytes].decode("utf-16-le", errors="ignore")
    tail = data[-tail_bytes:].decode("utf-16-le", errors="ignore")
    head = head.rpartition("\n")[0] or head
    tail = tail.partition("\n")[2]
    return (head + marker + tail).rstrip("\n"), True


def collect(repo: Path, args: argparse.Namespace) -> dict[str, str | int | list[str]]:
    scope, candidates = select_changes(repo, args.staged, args.include_unstaged)
    paths = set(args.paths)
    if paths:
        candidates = [change for change in candidates if change.path in paths or change.old_path in paths]

    selected = candidates
    if len(candidates) > MAX_DIFFS:
        last = len(candidates) - 1
        selected = [candidates[index * last // (MAX_DIFFS - 1)] for index in range(MAX_DIFFS)]

    binary = binary_paths(repo, selected, scope)
    diffs = []
    remaining = MAX_DIFF_UNITS
    skipped = 0
    truncated = 0
    for index, candidate in enumerate(selected):
        diff = render_diff(repo, candidate, scope, binary)
        if not diff:
            skipped += 1
            continue
        share = remaining // (len(selected) - index)
        diff, shortened = fit_diff(diff, share)
        diffs.append(diff)
        remaining -= text_units(diff)
        truncated += shortened
    return {
        "scope": scope,
        "candidateCount": len(candidates),
        "omittedByBudget": len(candidates) - len(selected),
        "truncatedDiffs": truncated,
        "skippedWithoutDiff": skipped,
        "diffs": diffs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--staged", action="store_true", help="only read staged changes")
    scope.add_argument("--include-unstaged", action="store_true", help="read final tracked changes and untracked files")
    parser.add_argument("paths", nargs="*", help="exact repository-relative file paths")
    args = parser.parse_args()
    try:
        root = Path(os.fsdecode(git(args.repo, "rev-parse", "--show-toplevel").removesuffix(b"\n")))
        print(json.dumps(collect(root, args), ensure_ascii=False))
    except subprocess.CalledProcessError as error:
        print(error.stderr.decode(errors="replace").strip() or str(error), file=sys.stderr)
        return 1
    except OSError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
