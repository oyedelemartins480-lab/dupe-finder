"""Three passes, each cheaper than hashing everything."""
from __future__ import annotations

import hashlib
import os
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

CHUNK = 1024 * 1024
HEAD = 4096


@dataclass
class Stats:
    files: int = 0
    bytes_total: int = 0
    bytes_read: int = 0


def walk(roots: Iterable[Path], min_size: int, stats: Stats, exclude: Path | None = None) -> Iterator[tuple[Path, int]]:
    seen: set[tuple[int, int]] = set()
    for root in roots:
        for folder, _, names in os.walk(root):
            for name in names:
                path = Path(folder, name)
                if exclude and path.resolve().is_relative_to(exclude.resolve()):
                    continue
                try:
                    info = path.lstat()
                except OSError:
                    continue
                if not path.is_file() or path.is_symlink() or info.st_size < min_size:
                    continue
                # Hard links share storage, so deleting one frees nothing.
                key = (info.st_dev, info.st_ino)
                if key in seen:
                    continue
                seen.add(key)
                stats.files += 1
                stats.bytes_total += info.st_size
                yield path, info.st_size


def _digest(path: Path, limit: int | None, stats: Stats) -> str | None:
    h = hashlib.blake2b(digest_size=20)
    try:
        with path.open("rb") as fh:
            if limit:
                data = fh.read(limit)
                stats.bytes_read += len(data)
                h.update(data)
            else:
                while data := fh.read(CHUNK):
                    stats.bytes_read += len(data)
                    h.update(data)
    except OSError:
        return None  # unreadable or deleted mid-scan: never report it as a duplicate
    return h.hexdigest()


def _regroup(groups: Iterable[list[Path]], key: Callable[[Path], str | None]) -> list[list[Path]]:
    out = []
    for group in groups:
        buckets = defaultdict(list)
        for path in group:
            if (k := key(path)) is not None:
                buckets[k].append(path)
        out += [b for b in buckets.values() if len(b) > 1]
    return out


def find_duplicates(roots: Iterable[Path], min_size: int = 1, stats: Stats | None = None,
                    exclude: Path | None = None) -> list[list[Path]]:
    """Groups of identical files, biggest waste first. Oldest file first in each group."""
    stats = stats or Stats()
    by_size = defaultdict(list)
    for path, size in walk(roots, min_size, stats, exclude):
        by_size[size].append(path)

    small = [g for size, g in by_size.items() if len(g) > 1 and size <= HEAD]
    large = [g for size, g in by_size.items() if len(g) > 1 and size > HEAD]
    large = _regroup(large, lambda p: _digest(p, HEAD, stats))
    groups = _regroup(small + large, lambda p: _digest(p, None, stats))

    for g in groups:
        g.sort(key=lambda p: (p.stat().st_mtime, len(str(p)), str(p)))
    return sorted(groups, key=lambda g: g[0].stat().st_size * (len(g) - 1), reverse=True)
