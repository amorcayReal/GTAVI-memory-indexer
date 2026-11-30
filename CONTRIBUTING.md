# Contributing

## Before you start

Fork and clone the repository. Install Git and Python 3.11 or newer, then run the [synthetic example](README.md#try-the-synthetic-example) to check your setup. For a new REA capture, follow the [REA and Ghidra setup](README.md#capture-with-rea-and-ghidra). You can also use existing evidence or another analysis tool and document the method in each record.

## Plan a batch

A pull request can add **1 to 100 functions**. Batches of several dozen functions are welcome. Group them around a shared question, build, or subsystem so reviewers can follow the evidence. If you have more than 100 functions, split them into separate pull requests with distinct scopes.

Check existing records and open issues for the same SHA-256 and function-entry RVAs. Update a matching record when you add evidence for the same function and build. If you want to coordinate a batch before submitting it, comment on the relevant issue with the build SHA-256 and the function list or address range you plan to cover.

## Add a record

1. Create a working branch and copy `index/records/example.json` to `index/records/<id>.json` for each new function. The filename must match the unique lowercase `id` field.
2. Replace the synthetic SHA-256 in each evidence entry with the executable's SHA-256 in lowercase. On Windows, use `(Get-FileHash inputs/build.exe -Algorithm SHA256).Hash.ToLowerInvariant()`. Use the function-entry RVA for dashboard matching. If the tool reports a virtual address, subtract that build's image base. Include any individual instruction or call-site addresses in the note, along with the relevant observation. Use `rea`, `runtime`, or `reference` for the evidence method.
3. Use `kind: candidate` with `status: pending` when a function has been identified but needs analysis. Use `in-progress` while working on it. For a documented function use `kind: function` with `status: observed`. Use `corroborated` only when independent evidence supports the finding. Keep uncertain interpretations as `kind: hypothesis` and `status: hypothesis`.
4. Link related records with `related_ids`. Add your name or handle to `contributors`. Distinguish observed behavior from interpretations in the summary.

The repository contains derived research records only. Keep game executables, game assets, full disassembly, raw REA captures, private paths, and runtime logs out of commits. Local captures can be stored in `.local/`. Contributions should contain original notes rather than copied code.

## Validate and open the pull request

```sh
python indexer.py validate
python indexer.py build
git diff --check
```

Stage the intended JSON files and run `git diff --cached --check` and `git diff --cached --stat` before committing. Push your branch to your fork and open a pull request against `main`. In the description, give the number of functions added and updated, the build SHA-256, the scope of the batch, the analysis tools and versions used where known, and any findings that still need confirmation. Link the coordinating issue if there is one.

## Track a build

If you have a complete local REA inventory for a build, run `python tracker.py --inventory .local/build.json` after building the index. Open `.local/progress.html` to see identified candidates and their statuses. The inventory is local and is not needed to contribute an individual record.

The complete REA function count measures inventory size. Dashboard progress covers the subset that has matching records for the build.
