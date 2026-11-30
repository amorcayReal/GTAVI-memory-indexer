# GTAVI Memory Indexer

Community research project documenting Grand Theft Auto VI memory structures and Xbox-to-PC compatibility findings. Early work treats CPU and GPU memory as a unified index.

## How Contributions Work

1. Open a focused GitHub pull request. See [CONTRIBUTING.md](CONTRIBUTING.md) for the record workflow and how to claim a function.
2. Each contribution adds a canonical JSON record under `index/records/` describing a single artifact: its SHA256, an RVA (relative address), the analysis method used, and an original note explaining relevance.
3. Records are reviewed before merge. Evidence and hypotheses must be labelled separately, and related records referenced by ID.
4. Keep binaries and raw REA captures local. Share derived metadata in the record.
5. On merge, the canonical JSON records are used to build a local derived SQLite index for querying.

## Commands

Requires Python 3.11 (standard library only).

- `python indexer.py validate` - check all records against the schema.
- `python indexer.py build` - rebuild the local derived SQLite index from `index/records/`.
- `python indexer.py search memory` - query the built index.

## Record Schema

See `index/records/example.json` for a worked example.

## Analysis Workflow

VIctory is referenced as an external source of related findings.
REA analysis defaults to MCP stdio.

Maintainers may use the local-coding-agent Strata profile with Coder IQ1_M for short bounded tasks. Contributors can use their own analysis tools and document the method in each evidence entry.

## Build progress dashboard

Save complete JSON `structuredContent` from REA MCP `binary_overview` and `list_procedures` (`detail=complete`) for the same opened PE into one local JSON object `{"overview": ..., "procedures": ...}`, e.g. `.local/build.json`. Raw evidence stays local.

To capture both responses automatically, install the optional MCP SDK with `python -m pip install "mcp>=2,<3"`. Set `GHIDRA_INSTALL_DIR` and `JAVA_HOME` for your REA installation, then pass the command that starts your REA MCP server after `--`.

```sh
python capture_rea.py inputs/build.exe .local/build.json -- node /path/to/rea.mjs mcp
```

```sh
python indexer.py build
python tracker.py --inventory .local/build.json
```

Open `.local/progress.html` in a browser. Repeat `--inventory` to include multiple builds.

The table matches records to functions by SHA-256 and RVA. Use `kind: candidate` and `status: pending` or `in-progress` to track work. An `observed` function is documented, a `corroborated` function has corroborating evidence, and a hypothesis marks work in progress.

The build inventory counts internal functions detected by REA. Progress uses the candidate count, which can grow as contributors identify more functions.
The dashboard also counts structure and relation records that cite the build. These counts are independent of function progress.

## Profile a VIctory run

Select a gameplay window in a VIctory diagnostic log. Use ISO timestamps with an explicit UTC offset.

```powershell
python profile_victory.py .\run.log.err --start '2026-11-30T00:09:26+01:00' --end '2026-11-30T00:10:18+01:00'
```

The JSON reports the median and sample count for each available metric. These are medians of the log's reporting windows. The `card_wait_ms` buckets describe time spent waiting for submitted GPU work. Read this alongside `gpu_phase_ms` because the two can overlap. The additional VRAM readback submission and wait time can also overlap the reported copy-back phase. Compare runs on the same scene and record the runner, cache state and settings.
