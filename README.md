# GTAVI Memory Indexer

Tools for indexing software interoperability observations by artifact SHA-256 and relative virtual address (RVA). The dashboard shows which functions have been identified, documented, or corroborated for each build.

## Try the synthetic example

Run from the repository root with Python 3.11 or newer. The example uses synthetic addresses and requires only the Python standard library.

```sh
python indexer.py validate
python indexer.py build
python indexer.py search "GPU mapping"
python tracker.py --inventory examples/inventory.json
```

The validator and search each find one example record. Open `.local/progress.html` to see the synthetic build and its one tracked function.

## Work with a local build

See [CONTRIBUTING.md](CONTRIBUTING.md) for the record schema, evidence guidelines, and pull request workflow.

The tracker accepts a local REA inventory containing complete `binary_overview` and `list_procedures` results for one artifact. To capture through an installed REA MCP server, install the Python MCP SDK in your environment, configure Ghidra and Java for your REA installation, then pass the server command after `--`.

```sh
python capture_rea.py inputs/build.exe .local/build.json -- node /path/to/rea.mjs mcp
python tracker.py --inventory .local/build.json
```

Keep executables, captures, generated databases, and raw diagnostic logs in local ignored paths.

## Profile a diagnostic log

`profile_victory.py` summarizes timing reports from a local VIctory log between two ISO 8601 timestamps with explicit time zones. Run `python profile_victory.py --help` for arguments. Compare the same scene and camera position when benchmarking.
