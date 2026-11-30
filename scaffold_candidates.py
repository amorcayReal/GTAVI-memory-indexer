#!/usr/bin/env python3
"""Scaffold candidate records from a local REA inventory.

This helper creates reviewable JSON records for functions that are present in an
inventory but not yet referenced in the record set. It never analyzes a function;
generated records are candidates with pending status and must be edited before
submission.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from records import validate_record
from tracker import read_inventory


def slug(value):
    value = re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")
    return value or "function"


def existing_rvas(records_dir, sha256):
    result = set()
    existing_ids = set()
    directory = Path(records_dir)
    if not directory.is_dir():
        return result, existing_ids
    for path in sorted(directory.glob("*.json")):
        try:
            from records import load_record

            record = load_record(path)
        except Exception:
            continue
        existing_ids.add(record["id"])
        for evidence in record.get("evidence", []):
            if evidence.get("artifact_sha256") == sha256:
                try:
                    result.add(int(evidence["rva"], 16))
                except (TypeError, ValueError):
                    pass
    return result, existing_ids


def make_id(sha256, rva, name, used):
    base = "cand-{}-{:x}".format(sha256[:8], rva)
    candidate = base
    suffix = 2
    while candidate in used:
        candidate = "{}-{}".format(base, suffix)
        suffix += 1
    used.add(candidate)
    return candidate


def main(argv=None):
    parser = argparse.ArgumentParser(prog="scaffold_candidates.py")
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--records-dir", default="index/records")
    parser.add_argument("--output-dir", default=".local/candidate-batch")
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--offset", type=int, default=0)
    args = parser.parse_args(argv)

    if not (1 <= args.limit <= 10000):
        print("error: --limit must be between 1 and 10000", file=sys.stderr)
        return 1

    try:
        build = read_inventory(args.inventory)
    except (OSError, ValueError) as exc:
        print("error: {}".format(exc), file=sys.stderr)
        return 1

    sha256 = build["sha256"]
    functions = build["functions"]
    referenced, used_ids = existing_rvas(args.records_dir, sha256)
    def rva_int(value):
        return int(value, 16) if isinstance(value, str) else int(value)

    available = [f for f in functions if rva_int(f["rva"]) not in referenced]
    selected = available[args.offset : args.offset + args.limit]

    if not selected:
        print("ok: no unreferenced functions in the requested range")
        return 0

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    created = 0
    for function in selected:
        rva = int(function["rva"], 16) if isinstance(function["rva"], str) else int(function["rva"])
        name = function.get("name") or "0x{:x}".format(rva)
        record_id = make_id(sha256, rva, name, used_ids)
        record = {
            "schema_version": 1,
            "id": record_id,
            "kind": "candidate",
            "title": "Candidate {}".format(name)[:120],
            "summary": (
                "Candidate identified from a local REA inventory. "
                "Analysis is pending; replace this summary with observed behavior "
                "and distinguish observations from interpretations."
            ),
            "status": "pending",
            "contributors": ["your-handle"],
            "evidence": [
                {
                    "artifact_sha256": sha256,
                    "rva": "0x{:x}".format(rva),
                    "method": "rea",
                    "note": "Identified from REA inventory; analysis pending.",
                }
            ],
            "related_ids": [],
        }
        validate_record(record)
        path = output_dir / "{}.json".format(record_id)
        if path.exists():
            print("error: output already exists: {}".format(path), file=sys.stderr)
            return 1
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        created += 1

    print(
        "ok: created {} candidate records in {} ({} unreferenced remain after this batch)".format(
            created, output_dir, max(0, len(available) - args.offset - created)
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())