import re
import json
from pathlib import Path

ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]{0,79}$")
KINDS = ('function', 'structure', 'relation', 'observation', 'hypothesis', 'candidate')
STATUSES = ('observed', 'hypothesis', 'corroborated', 'pending', 'in-progress')


def _validate_candidate_status(kind, status):
    if kind == 'candidate' and status not in ('pending', 'in-progress'):
        raise ValueError('candidate requires pending or in-progress')
    if kind != 'candidate' and status in ('pending', 'in-progress'):
        raise ValueError('pending/in-progress reserved for candidate')


def _nonblank_string(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonblank string")
    return value


def _unique_strings(values, limit, label):
    if not isinstance(values, list) or not (1 <= len(values) <= limit):
        raise ValueError(f"{label} must be a list of 1..{limit} items")
    out = []
    for item in values:
        _nonblank_string(item)
        if item in out:
            raise ValueError(f"duplicate {label} entry: {item}")
        out.append(item)
    return out


def validate_record(data):
    if not isinstance(data, dict):
        raise ValueError("record must be a dict")
    expected_keys = {
        "schema_version",
        "id",
        "kind",
        "title",
        "summary",
        "status",
        "contributors",
        "evidence",
        "related_ids",
    }
    actual_keys = set(data.keys())
    if actual_keys != expected_keys:
        raise ValueError(
            "record keys must be exactly: schema_version, id, kind, title, summary, status, contributors, evidence, related_ids"
        )
    schema_version = data["schema_version"]
    if type(schema_version) is not int or schema_version != 1:
        raise ValueError("schema_version must be the integer 1")
    rec_id = _nonblank_string(data.get("id"))
    if len(rec_id) > 80 or not ID_PATTERN.match(rec_id):
        raise ValueError("id must be a lowercase slug of at most 80 chars")
    kind = data.get("kind")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    status = data.get("status")
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    _validate_candidate_status(kind, status)
    if kind == "hypothesis" and status != "hypothesis":
        raise ValueError("hypothesis kind requires hypothesis status")
    title = _nonblank_string(data.get("title"))
    if len(title) > 120:
        raise ValueError("title must be at most 120 chars")
    summary = _nonblank_string(data.get("summary"))
    if len(summary) > 2000:
        raise ValueError("summary must be at most 2000 chars")
    contributors = _unique_strings(data.get("contributors"), 10, "contributors")
    evidence = data.get("evidence")
    if not isinstance(evidence, list) or not (1 <= len(evidence) <= 10):
        raise ValueError("evidence must be a list of 1..10 items")
    for item in evidence:
        _validate_evidence(item)
    related_ids = data.get("related_ids", [])
    if not isinstance(related_ids, list) or len(related_ids) > 50:
        raise ValueError("related_ids must be a list of at most 50 items")
    seen = set()
    for rid in related_ids:
        _nonblank_string(rid)
        if len(rid) > 80 or not ID_PATTERN.match(rid):
            raise ValueError(f"related id {rid} is not a lowercase slug")
        if rid in seen:
            raise ValueError(f"duplicate related id: {rid}")
        seen.add(rid)
    return data


def _validate_evidence(item):
    if not isinstance(item, dict) or set(item) != {"artifact_sha256", "rva", "method", "note"}:
        raise ValueError("evidence keys must be artifact_sha256, rva, method, note")
    sha = item["artifact_sha256"]
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise ValueError("artifact_sha256 must be 64 lowercase hex chars")
    rva = item["rva"]
    if not isinstance(rva, str) or not re.fullmatch(r"0x[0-9a-f]+", rva):
        raise ValueError("rva must be 0x-prefixed hex")
    if item["method"] not in ("rea", "runtime", "reference"):
        raise ValueError("method must be rea, runtime, or reference")
    note = item["note"]
    if not isinstance(note, str) or not note.strip() or len(note) > 500:
        raise ValueError("note must be a nonblank string of at most 500 chars")


def load_record(path):
    p = Path(path)
    def _no_dupes(pairs):
        seen = set()
        for key, _ in pairs:
            if key in seen:
                raise ValueError(f"duplicate JSON object key: {key}")
            seen.add(key)
        return dict(pairs)
    try:
        with p.open("r", encoding="utf-8") as fh:
            record = json.load(fh, object_pairs_hook=_no_dupes)
    except ValueError as exc:
        raise ValueError(f"{p}: invalid JSON record: {exc}") from exc
    validate_record(record)
    if p.stem != record["id"]:
        raise ValueError(f"{p}: filename stem must match id")
    return record
