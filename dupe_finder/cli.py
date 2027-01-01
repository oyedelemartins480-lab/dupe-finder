"""Command line entry point."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from .core import Stats, find_duplicates


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    raise AssertionError


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="dupes", description="Find duplicate files by content.")
    ap.add_argument("folders", nargs="+", type=Path)
    ap.add_argument("--min-kb", type=float, default=0, help="ignore files smaller than this")
    ap.add_argument("--move-to", type=Path, metavar="DIR",
                    help="move the extra copies here, keeping the oldest in place")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    for folder in args.folders:
        if not folder.is_dir():
            ap.error(f"{folder} is not a folder")

    stats = Stats()
    groups = find_duplicates(args.folders, max(1, int(args.min_kb * 1024)), stats, args.move_to)
    wasted = sum(g[0].stat().st_size * (len(g) - 1) for g in groups)

    if args.json:
        print(json.dumps([[str(p) for p in g] for g in groups], indent=2))
    else:
        for g in groups:
            print(f"{human(g[0].stat().st_size)} x {len(g)}")
            print(f"  keep   {g[0]}")
            for p in g[1:]:
                print(f"  extra  {p}")
        print(f"\nScanned {stats.files} files ({human(stats.bytes_total)}), read {human(stats.bytes_read)}.")
        print(f"{sum(len(g) - 1 for g in groups)} extra copies are using {human(wasted)}.")

    if args.move_to and groups:
        args.move_to.mkdir(parents=True, exist_ok=True)
        moved = 0
        for g in groups:
            for p in g[1:]:
                dest, i = args.move_to / p.name, 1
                while dest.exists():
                    dest = args.move_to / f"{p.stem} ({i}){p.suffix}"
                    i += 1
                shutil.move(p, dest)
                moved += 1
        print(f"Moved {moved} files to {args.move_to}/. Check them, then delete that folder.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
