# Plan: reference 1,000 analyzed functions

This branch prepares a repeatable workflow for growing the index from the
current small example set to 1,000 referenced functions. The repository keeps
derived research records only; executables, captures, databases, and logs stay
local and ignored.

## Strategy

- Work in **batches of 1 to 100 functions** per pull request, as required by
  `CONTRIBUTING.md`.
- Reach 1,000 functions with about **10 focused pull requests**.
- Group each batch by build SHA-256, subsystem, address range, or research
  question so reviewers can follow the evidence.
- Prefer documenting one build thoroughly before mixing builds.
- Start with `kind: candidate`, `status: pending` for newly identified
  functions, then promote them to `observed`, `corroborated`, or `hypothesis`
  as analysis progresses.

## Prerequisites

1. Obtain an executable you are authorized to analyze and place it under
   `inputs/`.
2. Install REA and Ghidra as described in `README.md`.
3. Run `python capture_rea.py inputs/build.exe .local/build.json -- ...`.
4. Run `python indexer.py build`.
5. Run `python tracker.py --inventory .local/build.json` and open
   `.local/progress.html`.

## Batch workflow

1. Create or update a branch from `main`.
2. Select up to 100 internal functions from the local inventory that are not
   already referenced for that build SHA-256.
3. Copy `index/records/example.json` or scaffold records with
   `scaffold_candidates.py`.
4. Replace synthetic data with the real build SHA-256 and function-entry RVA.
5. Analyze each function and update `kind`, `status`, `title`, `summary`,
   contributors, and notes.
6. Run:

   ```sh
   python indexer.py validate
   python indexer.py build
   git diff --check
   ```

7. Commit only the intended JSON records.
8. Open a pull request with the function count, build SHA-256, scope, tools,
   and open questions.

## Tracking progress

- `python indexer.py search "<term>"` searches titles, IDs, and summaries.
- `tracker.py` shows which inventory functions already have matching records.
- Keep a running count in each pull request description until 1,000 referenced
  functions is reached.

## Notes

- Do not commit executables, captures, databases, disassembly, or logs.
- Keep contributions to 1-100 functions per pull request.
- Use `rea`, `runtime`, or `reference` as the evidence method and explain the
  method when it is not REA.
- Use `candidate` + `pending`/`in-progress` only for candidate records.