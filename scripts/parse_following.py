#!/usr/bin/env python3
"""PAUSED, INCOMPLETE DESIGN SCRIPT (scoring parts are stubs, no tests). NOT A WORKING PRODUCT.

Parse X data-archive following.js into a CSV of followed user ids.
Scrubbed for public release (Dec 7, 2026): no data is included.
Archive format (Twitter/X YTD export)::

    window.YTD.following.part0 = [ { "following" : { "accountId" : "...", ... } }, ... ]

Usage:
    python parse_following.py --help
    python parse_following.py data/following.js -o data/following_ids.csv
    python parse_following.py data/following.js --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path


ASSIGNMENT_RE = re.compile(
    r"window\.YTD\.following\.part\d+\s*=\s*",
    re.MULTILINE,
)


def strip_js_assignment(text: str) -> str:
    """Remove `window.YTD.following.partN =` prefix; return JSON array text."""
    text = text.strip()
    # BOM / leading junk
    if text.startswith("\ufeff"):
        text = text[1:]
    match = ASSIGNMENT_RE.search(text)
    if match:
        text = text[match.end() :]
    text = text.strip()
    # Trailing semicolon common in YTD dumps
    if text.endswith(";"):
        text = text[:-1].rstrip()
    return text


def extract_account_id(entry: dict) -> str | None:
    """Pull accountId from a following entry (several nesting shapes)."""
    if not isinstance(entry, dict):
        return None
    following = entry.get("following", entry)
    if not isinstance(following, dict):
        return None
    for key in ("accountId", "account_id", "userId", "user_id", "id"):
        val = following.get(key)
        if val is not None and str(val).strip():
            return str(val).strip()
    return None


def parse_following_js(path: Path) -> list[dict]:
    """Parse following.js; return list of {user_id, index} dicts."""
    raw = path.read_text(encoding="utf-8", errors="replace")
    json_text = strip_js_assignment(raw)
    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Failed to parse JSON from {path}: {exc}") from exc
    if not isinstance(data, list):
        raise SystemExit(f"Expected a JSON array in {path}, got {type(data).__name__}")

    rows: list[dict] = []
    seen: set[str] = set()
    for i, entry in enumerate(data):
        uid = extract_account_id(entry)
        if not uid:
            continue
        if uid in seen:
            continue
        seen.add(uid)
        rows.append({"user_id": uid, "archive_index": i})
    return rows


def write_ids_csv(rows: list[dict], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["user_id", "archive_index"])
        writer.writeheader()
        writer.writerows(rows)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Parse X archive following.js (window.YTD.following.part0 = [...]) "
            "into a CSV of user ids."
        )
    )
    p.add_argument(
        "following_js",
        nargs="?",
        type=Path,
        default=Path("data/following.js"),
        help="Path to following.js from the X data archive (default: data/following.js)",
    )
    p.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("data/following_ids.csv"),
        help="Output CSV path (default: data/following_ids.csv)",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and print counts; do not write CSV",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path: Path = args.following_js

    if not path.exists():
        if args.dry_run:
            print(
                f"[dry-run] {path} not found — empty-run safe. "
                "Drop your archive following.js there when it arrives."
            )
            return 0
        print(f"Error: {path} not found. Place archive following.js and retry.", file=sys.stderr)
        return 1

    rows = parse_following_js(path)
    print(f"Parsed {len(rows)} unique following ids from {path}")

    if args.dry_run:
        sample = rows[:5]
        for r in sample:
            print(f"  sample: user_id={r['user_id']} archive_index={r['archive_index']}")
        if len(rows) > 5:
            print(f"  ... and {len(rows) - 5} more")
        print("[dry-run] no CSV written")
        return 0

    write_ids_csv(rows, args.output)
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
