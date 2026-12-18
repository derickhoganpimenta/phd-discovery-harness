#!/usr/bin/env python3
"""Create a reproducible within-block schedule for SASI experiment arms."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from pathlib import Path

FACTORIAL_ARMS = ["B1", "B2", "B3", "B4"]
ALL_ARMS = ["B0", *FACTORIAL_ARMS]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blocks", nargs="+", required=True, help="predefined block IDs")
    parser.add_argument("--replicates", type=int, required=True, help="complete randomized blocks")
    parser.add_argument("--seed", type=int, required=True, help="schedule generation seed")
    parser.add_argument("--include-baseline", action="store_true", help="include B0 once per block")
    parser.add_argument("--output", type=Path, required=True, help="CSV schedule output path")
    args = parser.parse_args()
    if args.replicates < 1:
        parser.error("--replicates must be positive")
    if len(set(args.blocks)) != len(args.blocks):
        parser.error("block IDs must be unique")
    if args.output.exists() or args.output.with_suffix(args.output.suffix + ".json").exists():
        parser.error("refusing to overwrite an existing schedule or schedule manifest")

    arms = ALL_ARMS if args.include_baseline else FACTORIAL_ARMS
    rng = random.Random(args.seed)
    rows = []
    order = 0
    for replicate in range(1, args.replicates + 1):
        for block in args.blocks:
            sequence = arms.copy()
            rng.shuffle(sequence)
            for position, arm in enumerate(sequence, start=1):
                rows.append({
                    "replicate": replicate,
                    "block_id": block,
                    "arm": arm,
                    "order_index": position,
                    "schedule_seed": args.seed,
                    "unit_order": order,
                })
                order += 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    metadata = {
        "seed": args.seed,
        "blocks": args.blocks,
        "replicates": args.replicates,
        "arms_per_block": arms,
        "row_count": len(rows),
        "schedule_sha256": digest,
        "confirmatory_use": False,
        "note": "Pilot/design utility only; sample size and confirmatory analysis require preregistration.",
    }
    args.output.with_suffix(args.output.suffix + ".json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
