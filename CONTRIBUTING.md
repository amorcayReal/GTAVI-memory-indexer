# Contributing

This index is open to contributors. You can submit a small, focused pull request for one function or one related finding. Check existing records and open issues first, then comment on an issue to claim a function. Include its RVA and the SHA-256 of the executable so others can avoid duplicating the work.

## Add a record

1. Copy `index/records/example.json` to `index/records/<id>.json`. The filename must match the lowercase `id` field.
2. Record the executable's SHA-256 in each evidence entry and use an RVA relative to its image base. State how you obtained the evidence with `rea`, `runtime`, or `reference`. Give concrete addresses and observations in the note.
3. Use `kind: candidate` with `status: pending` when a function has been identified but needs analysis. Use `in-progress` while working on it. For a documented function use `kind: function` with `status: observed`. Use `corroborated` only when independent evidence supports the finding. Keep uncertain interpretations as `kind: hypothesis` and `status: hypothesis`.
4. Link related records with `related_ids`. Add your name or handle to `contributors`. Distinguish observed behavior from interpretations in the summary.
5. Run `python indexer.py validate` and `python indexer.py build` before opening a pull request. Describe the evidence and any remaining uncertainty in the pull request.

The repository contains derived research records only. Keep game executables, game assets, full disassembly, raw REA captures, private paths, and runtime logs out of commits. Local captures can be stored in `.local/`. Contributions should contain original notes rather than copied code.

## Track a build

If you have a complete local REA inventory for a build, run `python tracker.py --inventory .local/build.json` after building the index. Open `.local/progress.html` to see identified candidates and their statuses. The inventory is local and is not needed to contribute an individual record.

The count of identified candidates grows as contributors discover functions. The complete REA function count is an inventory size, not a count of functions already assigned for analysis. Open a GitHub issue with a build SHA-256, a target RVA, and a short question to propose a new batch. Contributors can split the batch into separate issues or pull requests.
