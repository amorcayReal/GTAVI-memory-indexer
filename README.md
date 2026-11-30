# GTAVI Memory Indexer

Tools for indexing software interoperability observations by artifact SHA-256 and relative virtual address (RVA). The dashboard shows which functions have been identified, documented, or corroborated for each build.

## Prerequisites

- **Try the example, validate records, build the index, or profile a log** with Python 3.11 or newer. These commands use only the standard library. Use Git if you are preparing a contribution.
- **Capture a new inventory from a local executable** with Python, the Python MCP SDK, [REA](https://github.com/morluto/rea), and its Ghidra provider. An existing complete REA inventory is enough to use the dashboard.
- **Submit a function batch** with one JSON record per function and original, address-specific evidence. A pull request may add **1 to 100 functions**, including batches of several dozen. See [the contribution workflow](CONTRIBUTING.md).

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

The tracker accepts a local REA inventory containing complete `binary_overview` and `list_procedures` results from the same executable. If you already have one, build the index and pass that inventory directly to `tracker.py`.

### Capture with REA and Ghidra

1. Install Node.js and npm using a version supported by [REA](https://github.com/morluto/rea#what-you-can-analyze).
2. Install Ghidra 12.2 or a later supported 12.x release and a compatible 64-bit JDK. Ghidra 12.2 requires JDK 25 or newer. Set `GHIDRA_INSTALL_DIR` to the extracted Ghidra directory and `JAVA_HOME` to the JDK home. See the [official REA installation guide](https://github.com/morluto/rea/blob/main/docs/getting-started/installation.md).
3. Put an executable you are authorized to analyze under `inputs/`. From this repository's root, run the following PowerShell commands. Replace the paths and build filename with your own values.

```powershell
$env:GHIDRA_INSTALL_DIR = 'C:\Tools\ghidra_12.2_PUBLIC'
$env:JAVA_HOME = 'C:\Tools\jdk-25'
$node = (Get-Command node -ErrorAction Stop).Source

python -m pip install "mcp>=2,<3"
New-Item -ItemType Directory -Force .local/rea | Out-Null
npm.cmd install --prefix .local/rea rea-agents@7.0.0
$rea = (Resolve-Path '.local/rea/node_modules/rea-agents/scripts/rea.mjs').Path
& $node $rea doctor --provider ghidra

python capture_rea.py inputs/build.exe .local/build.json -- $node $rea mcp
python indexer.py build
python tracker.py --inventory .local/build.json
```

Run the doctor check before the capture and resolve any Ghidra provider errors it reports. On Linux or macOS, export the same variables, use `npm` instead of `npm.cmd`, and pass `node .local/rea/node_modules/rea-agents/scripts/rea.mjs mcp` after `--`. The Python script starts the REA server itself.

Keep executables, captures, generated databases, and raw diagnostic logs in local ignored paths. Open `.local/progress.html` to see which records match the build. Follow [CONTRIBUTING.md](CONTRIBUTING.md) to prepare a batch for review.

## Profile a diagnostic log

`profile_victory.py` summarizes timing reports from a local VIctory log between two ISO 8601 timestamps with explicit time zones. Run `python profile_victory.py --help` for arguments. Compare the same scene and camera position when benchmarking.
