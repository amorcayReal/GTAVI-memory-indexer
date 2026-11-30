#!/usr/bin/env python3
"""Standalone Python 3.11 SQLite indexer CLI for JSON records."""

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

RECORD_FIELDS = ("id", "kind", "title", "summary", "status", "contributors", "evidence", "related_ids")
EVIDENCE_FIELDS = ("artifact_sha256", "rva", "method", "note")


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    return 1


def load_records(records_dir):
    try:
        from records import load_record
    except ImportError as exc:
        raise ValueError("cannot import load_record from records: %s" % exc)
    directory = Path(records_dir)
    if not directory.is_dir():
        raise ValueError("records dir not found: %s" % directory)
    try:
        paths = sorted(directory.glob("*.json"))
    except OSError as exc:
        raise ValueError("cannot list records dir: %s" % exc)
    records = []
    for path in paths:
        try:
            record = load_record(path)
        except Exception as exc:
            raise ValueError("failed to load %s: %s" % (path, exc))
        if not isinstance(record, dict):
            raise ValueError("record is not an object: %s" % path)
        for field in RECORD_FIELDS:
            if field not in record:
                raise ValueError("missing field %r in %s" % (field, path))
        records.append(record)
    return records


def validate_records(records):
    ids = set()
    for record in records:
        rid = record["id"]
        if not isinstance(rid, str) or not rid:
            raise ValueError("record id must be a non-empty string")
        if rid in ids:
            raise ValueError("duplicate record id: %s" % rid)
        ids.add(rid)
    for record in records:
        rid = record["id"]
        related = record["related_ids"]
        if not isinstance(related, list):
            raise ValueError("related_ids must be a list on %s" % rid)
        for other in related:
            if other == rid:
                raise ValueError("self reference on %s" % rid)
            if other not in ids:
                raise ValueError("unknown related id %r on %s" % (other, rid))
        evidence = record["evidence"]
        if not isinstance(evidence, list):
            raise ValueError("evidence must be a list on %s" % rid)
        for item in evidence:
            if not isinstance(item, dict):
                raise ValueError("evidence entry must be an object on %s" % rid)
            for field in EVIDENCE_FIELDS:
                if field not in item:
                    raise ValueError("missing evidence field %r on %s" % (rid, field))


def open_db(db_path):
    path = Path(db_path)
    parent = path.parent
    if str(parent):
        os.makedirs(str(parent), exist_ok=True)
    return sqlite3.connect(str(path))


def create_schema(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS records (
            id TEXT PRIMARY KEY,
            kind TEXT,
            title TEXT,
            summary TEXT,
            status TEXT,
            contributors TEXT,
            related_ids TEXT,
            raw_json TEXT
        );
        CREATE TABLE IF NOT EXISTS evidence (
            record_id TEXT,
            artifact_sha256 TEXT,
            rva TEXT,
            method TEXT,
            note TEXT
        );
        """
    )


def cmd_validate(args):
    try:
        records = load_records(args.records_dir)
        validate_records(records)
    except ValueError as exc:
        return fail(str(exc))
    print("ok: %d records" % len(records))
    return 0


def cmd_build(args):
    try:
        records = load_records(args.records_dir)
        validate_records(records)
    except ValueError as exc:
        return fail(str(exc))
    try:
        conn = open_db(args.db)
    except sqlite3.Error as exc:
        return fail("cannot open database: %s" % exc)
    try:
        with conn:
            create_schema(conn)
            conn.execute("DELETE FROM records")
            conn.execute("DELETE FROM evidence")
            conn.executemany(
                "INSERT INTO records (id, kind, title, summary, status, contributors, related_ids, raw_json)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        record["id"],
                        record["kind"],
                        record["title"],
                        record["summary"],
                        record["status"],
                        json.dumps(record["contributors"], sort_keys=True),
                        json.dumps(record["related_ids"], sort_keys=True),
                        json.dumps(record, sort_keys=True),
                    )
                    for record in sorted(records, key=lambda item: item["id"])
                ],
            )
            conn.executemany(
                "INSERT INTO evidence (record_id, artifact_sha256, rva, method, note) VALUES (?, ?, ?, ?, ?)",
                [
                    (
                        record["id"],
                        item["artifact_sha256"],
                        item["rva"],
                        item["method"],
                        item["note"],
                    )
                    for record in sorted(records, key=lambda item: item["id"])
                    for item in record["evidence"]
                ],
            )
    except sqlite3.Error as exc:
        return fail("database error: %s" % exc)
    finally:
        conn.close()
    print("ok: built %d records into %s" % (len(records), args.db))
    return 0


def cmd_search(args):
    query = (args.query or "").strip()
    if not query:
        return fail("empty query")
    conn = None
    try:
        conn = sqlite3.connect(Path(args.db).resolve().as_uri() + "?mode=ro", uri=True)
        matches = []
        for row in conn.execute("SELECT raw_json FROM records ORDER BY id"):
            rec = json.loads(row[0])
            haystacks = [rec.get(k, "") for k in ("title", "id", "summary")]
            if any(query.casefold() in str(value).casefold() for value in haystacks):
                matches.append(rec)
        print(json.dumps(matches, indent=2))
        return 0
    except sqlite3.Error as exc:
        return fail(f"database error: {exc}")
    except ValueError as exc:
        return fail(f"invalid json: {exc}")
    finally:
        if conn is not None:
            conn.close()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="indexer.py", description="SQLite record indexer CLI")
    parser.add_argument("--records-dir", default="index/records")
    parser.add_argument("--db", default=".local/index.sqlite3")
    parser.add_argument("command", choices=("validate", "build", "search"))
    parser.add_argument("query", nargs="?")
    args = parser.parse_args(argv)
    if args.command == "validate":
        return cmd_validate(args)
    if args.command == "build":
        return cmd_build(args)
    return cmd_search(args)


if __name__ == "__main__":
    sys.exit(main())
