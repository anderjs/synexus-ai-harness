"""Repository comparisons are pure; only the inspector talks to Git."""

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Snapshot:
    head: str
    index: str
    branch: str
    files: Mapping[str, str]
    diff_stats: Mapping[str, str] = field(default_factory=dict[str, str], compare=False)

    def compare(self, after: "Snapshot", *, read_only: bool) -> "ChangeSet":
        paths = sorted(
            name
            for name in self.files.keys() | after.files.keys()
            if self.files.get(name) != after.files.get(name)
        )
        metadata_changed = (self.head, self.index, self.branch) != (
            after.head,
            after.index,
            after.branch,
        )
        protected_changed = any(name in self.files for name in paths)
        return ChangeSet(
            paths, metadata_changed or protected_changed or (read_only and bool(paths))
        )


@dataclass(frozen=True)
class ChangeSet:
    paths: list[str]
    unexpected: bool
