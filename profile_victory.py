#!/usr/bin/env python3
"""Summarize VIctory victory_gpu timing logs (stdlib only)."""
import argparse
import io
import json
import re
import sys
from datetime import datetime
from statistics import median

ANSI = re.compile(r"\x1b\[[0-9;]*m")
LEAD = re.compile(r"^(\S+)\s+INFO\s+victory_gpu::(host|copystat):\s*(.*)$")
LOG_START = re.compile(r"^\d{4}-\d{2}-\d{2}T\S+\s")
POWERSHELL_PREFIX = re.compile(r"^victory\.exe\s*:\s*", re.IGNORECASE)
FRAME = re.compile(
    r"^([\d.]+) fps, ([\d.]+) ms/frame \([\d.]+ preparing: copies ([\d.]+) ms ([\d.]+) MB, "
    r"textures [\d.]+ ms [\d.]+ MB; ([\d.]+) on the GPU; ([\d.]+) copying back ([\d.]+) MB"
)
FRAME_KEYS = ("fps", "frame_ms", "copy_prep_ms", "copy_mb", "gpu_phase_ms", "back_ms", "back_mb")
BACK = re.compile(r"what shaders wrote: ([\d.]+) ms finding \d+ pieces that differ, ([\d.]+) ms putting them back")
CARD_WAIT = re.compile(r"\(([\d.]+) ms(?: of the waiting)?\)")


def parse_ts(value):
    try:
        timestamp = datetime.fromisoformat(value)
    except ValueError:
        return None
    return timestamp if timestamp.tzinfo is not None else None


def card_copy_metrics(body):
    if not body.startswith("host copies in the card's memory:"):
        return {}
    m = re.search(
        r"per frame: (?P<card_upload_mb>[\d.]+) MB sent up in \d+ ranges, (?P<card_compared_pieces>\d+) pieces compared on the card, "
        r"(?P<card_fetch_pieces>\d+) of them fetched \((?P<card_fetch_mb>[\d.]+) MB\) with (?P<card_fetch_waits>[\d.]+) more waits for the card \((?P<card_fetch_submit_and_wait_ms>[\d.]+) ms\)",
        body,
    )
    if not m:
        return {}
    return {k: float(v) for k, v in m.groupdict().items()}


def metrics_for(source, body):
    if source == "host":
        match = FRAME.match(body)
        if match:
            return dict(zip(FRAME_KEYS, map(float, match.groups())))
        return card_copy_metrics(body)
    if body.startswith("frame account per frame:"):
        match = BACK.search(body)
        if match:
            return dict(zip(("back_scan_ms", "back_sync_ms"), map(float, match.groups())))
    if body.startswith("waiting for the card per frame:"):
        values = CARD_WAIT.findall(body.partition("; the longest")[0])
        if len(values) == 5:
            return {"card_wait_ms": sum(map(float, values[:4])),
                    "card_wait_nothing_back_ms": float(values[4])}
    return {}


def log_rows(log):
    with open(log, "rb") as raw:
        wrapped = raw.peek(2).startswith((b"\xff\xfe", b"\xfe\xff"))
        encoding = "utf-16" if wrapped else "utf-8-sig"
        with io.TextIOWrapper(raw, encoding=encoding, errors="replace") as stream:
            if not wrapped:
                yield from (ANSI.sub("", line) for line in stream)
                return

            # Windows PowerShell can fold one timestamped event across physical lines.
            parts = []
            for line in stream:
                clean = POWERSHELL_PREFIX.sub("", ANSI.sub("", line).strip())
                if LOG_START.match(clean):
                    if parts:
                        yield re.sub(r"\s+:(?=\s)", ":", " ".join(parts))
                    parts = [clean]
                elif parts and clean:
                    parts.append(clean)
            if parts:
                yield re.sub(r"\s+:(?=\s)", ":", " ".join(parts))


def main():
    ap = argparse.ArgumentParser(prog="profile_victory.py")
    ap.add_argument("log")
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    a = ap.parse_args()
    start, end = parse_ts(a.start), parse_ts(a.end)
    if start is None or end is None:
        ap.error("--start and --end require an ISO timestamp with a UTC offset")
    if start > end:
        ap.error("--start must be at or before --end")
    acc, n = {}, 0
    try:
        for line in log_rows(a.log):
            match = LEAD.match(line)
            if not match:
                continue
            time, source, body = match.groups()
            timestamp = parse_ts(time)
            if timestamp is None or not start <= timestamp <= end:
                continue
            metrics = metrics_for(source, body)
            if metrics:
                n += 1
                for key, value in metrics.items():
                    acc.setdefault(key, []).append(value)
    except OSError as exc:
        sys.exit(f"error: cannot read {a.log}: {exc}")
    if not acc:
        sys.exit("error: no matching VIctory metrics in range")
    summary = {key: {"samples": len(values), "median": round(median(values), 4)}
               for key, values in sorted(acc.items())}
    print(json.dumps({"start": a.start, "end": a.end, "lines": n, "metrics": summary}, indent=2))


if __name__ == "__main__":
    main()
