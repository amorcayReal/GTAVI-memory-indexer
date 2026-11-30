import argparse
import contextlib
import json
import re
import sqlite3
import sys
from pathlib import Path

from dashboard import render_dashboard


def read_inventory(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "overview" not in data or "procedures" not in data:
        raise ValueError(f"{path}: expected object with overview and procedures")

    def unwrap(env, name):
        if not isinstance(env, dict):
            raise ValueError(f"{path}: {name} must be an envelope object")
        env = env.get("result", env) if "result" in env else env
        subject = env.get("subject") if isinstance(env, dict) else None
        digest = None
        if isinstance(subject, dict):
            if isinstance(subject.get("digest"), dict):
                digest = subject["digest"].get("sha256")
            elif isinstance(subject.get("identity"), dict):
                digest = subject["identity"].get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError(f"{path}: {name} subject digest sha256 must be lowercase 64 hex")
        if env.get("operation") != name:
            raise ValueError(f"{path}: {name} operation must be {name}")
        return digest, env.get("normalized_result")
    odigest, overview = unwrap(data["overview"], "binary_overview")
    pdigest, procs = unwrap(data["procedures"], "list_procedures")
    if odigest != pdigest:
        raise ValueError(f"{path}: envelope digests differ")
    if not isinstance(overview, dict) or not isinstance(procs, list):
        raise ValueError(f"{path}: normalized_result shape invalid")
    image_base = overview.get("image_base")
    count = overview.get("procedure_count")
    if not isinstance(image_base, str) or not re.fullmatch(r"0x[0-9a-fA-F]+", image_base):
        raise ValueError(f"{path}: overview.image_base must be hex string")
    if type(count) is not int or len(procs) != count:
        raise ValueError(f"{path}: procedure list length != procedure_count (partial snapshot)")
    base = int(image_base, 16)
    seen, functions = set(), []
    for i, p in enumerate(procs):
        if not isinstance(p, dict):
            raise ValueError(f"{path}: procedures[{i}] must be object")
        proc = p.get("procedure")
        if not isinstance(proc, dict) or type(proc.get("external")) is not bool:
            raise ValueError(f"{path}: procedures[{i}] missing external flag")
        if proc["external"]:
            continue
        addr = p.get("address")
        if not isinstance(addr, str) or not re.fullmatch(r"0x[0-9a-fA-F]+", addr):
            raise ValueError(f"{path}: procedures[{i}] internal address must be plain 0xhex")
        va = int(addr, 16)
        if va - base < 0:
            raise ValueError(f"{path}: procedures[{i}] VA below image_base")
        rva = va - base
        if rva in seen:
            continue
        seen.add(rva)
        name = p.get("value")
        if not isinstance(name, str) or not name:
            name = hex(rva)
        functions.append({"rva": rva, "name": name})
    return {"sha256": odigest, "functions": functions}


def read_records(database):
    uri = Path(database).resolve().as_uri() + '?mode=ro'
    with contextlib.closing(sqlite3.connect(uri, uri=True)) as conn:
        rows = conn.execute('SELECT raw_json FROM records ORDER BY id').fetchall()
    return [json.loads(row[0]) for row in rows]


def compute_progress(build, records):
    inv = {int(f["rva"]): f["name"] for f in build.get("functions", [])}
    rank = {"todo": 0, "in-progress": 1, "documented": 2, "corroborated": 3}
    best = {}
    ids = {}
    for rec in records:
        kind = rec.get("kind")
        if kind not in ("candidate", "function", "hypothesis"):
            continue
        for ev in rec.get("evidence", []):
            if ev.get("artifact_sha256") != build.get("sha256"):
                continue
            rva = int(ev.get("rva", "0"), 16)
            if rva not in inv:
                continue
            status = rec.get("status")
            if kind == "candidate":
                st = {"pending": "todo", "in-progress": "in-progress"}.get(status, "todo")
            elif kind == "function" and status in ("observed", "corroborated"):
                st = "documented" if status == "observed" else "corroborated"
            else:
                st = "in-progress"
            best[rva] = max(best.get(rva, -1), rank[st])
            ids.setdefault(rva, set()).add(rec.get("id", ""))
    counts = {"todo": 0, "in-progress": 0, "documented": 0, "corroborated": 0}
    rows = []
    for rva in sorted(best):
        st = [k for k, v in rank.items() if v == best[rva]][0]
        counts[st] += 1
        rows.append({"rva": rva, "name": inv[rva], "status": st,
                     "record_ids": sorted(ids[rva])})
    return {"total": len(inv), "candidates": len(rows), "counts": counts, "rows": rows}


def count_related_records(sha256, records):
    counts = {'structure': 0, 'relation': 0}
    seen = {'structure': set(), 'relation': set()}
    for rec in records:
        kind = rec.get('kind')
        if kind not in seen:
            continue
        for ev in rec.get('evidence', []):
            if ev.get('artifact_sha256') == sha256:
                if rec['id'] not in seen[kind]:
                    seen[kind].add(rec['id'])
                    counts[kind] += 1
                break
    return counts


def main(argv=None):
    p = argparse.ArgumentParser(prog="tracker.py")
    p.add_argument("--db", default=".local/index.sqlite3")
    p.add_argument("--inventory", action="append", required=True)
    p.add_argument("--output", default=".local/progress.html")
    a = p.parse_args(argv)
    builds = {}
    for path in a.inventory:
        build = read_inventory(path)
        sha = build["sha256"]
        if sha in builds:
            raise ValueError(f"duplicate build sha256 {sha} in {path}")
        builds[sha] = build
    records = read_records(a.db)
    reports = [
        {
            **compute_progress(build, records),
            "sha256": sha,
            "related_counts": count_related_records(sha, records),
        }
        for sha, build in builds.items()
    ]
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_dashboard(reports), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
