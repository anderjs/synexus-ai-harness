import asyncio
import os
from hashlib import sha256
from pathlib import Path

from .domain import RepositoryError
from .settings import Repository
from .snapshots import Snapshot


async def git(path: Path, *args: str) -> str:
    proc = await asyncio.create_subprocess_exec(
        "git",
        "--no-optional-locks",
        *args,
        cwd=path,
        env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, _ = await proc.communicate()
    if proc.returncode:
        raise RepositoryError("Check Git root, branch and initial commit")
    return os.fsdecode(out).removesuffix("\n")


async def inspect_repo(repo: Repository, validate: bool = True) -> Snapshot:
    path = repo.path
    if not path.is_dir() or Path(await git(path, "rev-parse", "--show-toplevel")).resolve() != path:
        raise RepositoryError("Configure an existing Git root")
    branch = await git(path, "symbolic-ref", "--short", "HEAD")
    if validate and branch != repo.expected_branch:
        raise RepositoryError(f"Unexpected branch: {branch}")
    if validate and await git(path, "ls-files", "-u", "-z"):
        raise RepositoryError("Resolve Git conflicts first")
    changes = await git(path, "status", "--porcelain=v1", "-z", "-uall")
    if validate and changes and not repo.allow_dirty_worktree:
        raise RepositoryError("Working tree is dirty")
    head = await git(path, "rev-parse", "HEAD")
    files = await asyncio.to_thread(fingerprints, path, changes)
    index = await git(path, "ls-files", "--stage", "-z")
    stats: dict[str, str] = {}
    # Numstat intentionally excludes source lines, credentials and binary content.
    if changes and not validate:
        diff = await git(
            path,
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--no-renames",
            "--numstat",
            "-z",
            "HEAD",
            "--",
        )
        for entry in diff.split("\0"):
            if entry:
                added, removed, name = entry.split("\t", 2)
                stats[name] = "Binary" if added == "-" else f"+{added} −{removed}"
    return Snapshot(
        diff_stats=stats,
        head=head,
        files=files,
        branch=branch,
        index=sha256(os.fsencode(index)).hexdigest(),
    )


# Porcelain -z emits rename destinations before their original path.
def fingerprints(path: Path, changes: str) -> dict[str, str]:
    entries = iter(changes.rstrip("\0").split("\0") if changes else [])
    files: dict[str, str] = {}
    for entry in entries:
        name = entry[3:]
        if set(entry[:2]) & {"R", "C"}:
            files[next(entries)] = "source"
        file = path / name
        digest = sha256()
        if file.is_symlink():
            digest.update(os.fsencode(os.readlink(file)))
        elif file.is_file():
            with file.open("rb") as stream:
                while data := stream.read(64 * 1024):
                    digest.update(data)
        files[name] = entry[:2] + digest.hexdigest()
    return files
