# Phase 3a · Held-out validation

Does a revision selected on one set of accepted papers also improve against
a different set? The commands below use only local files. They do not fetch
papers, start an evaluator or spend model credits.

## 1. Split the peers before revising

From the repository root, use an [editable install](../../CONTRIBUTING.md).
For each topic, start with at least 20 verified same-field, prior-year accepted
PDFs. Exclude every version of the candidate. Keep the source directory fixed.

```bash
python -m experiments.arch_autoresearch.validation split \
  scratch/isca/peers scratch/isca/pools --seed 42
```

The [splitter](pools.py) samples 10 papers per group with a fixed seed after
deduplicating by content and available catalog identities. It creates
`development/` and `heldout/` under a **new** destination, with local symlinks
and matching entries from `peer_provenance.json`. It needs symlink support.
The standard evaluator still handles eligibility, relevance and PDF audits.

Use only development peers for revision feedback. Keep any Stage 2 peers
separate across groups as well. Decide the revision budget and stopping rule
before looking at held-out results.

## 2. Select a revision

Keep the study manifest and reports in a private, ignored directory. Use an
opaque ID per manuscript. List the original first and all completed revisions
in order. Paths are relative to the manifest. A minimal `scratch/study.json`
for one manuscript looks like this.

```json
{
  "m01": [
    {"development": "m01/dev-1.json", "heldout": "m01/test-1.json"},
    {"development": "m01/dev-2.json", "heldout": "m01/test-2.json"},
    {"development": "m01/dev-3.json", "heldout": "m01/test-3.json"}
  ]
}
```

Use existing standard `p-accept evaluate` JSON reports. A session summary alone
does not contain the individual peer hashes needed to detect partial overlap.
The [Python interface](validation.py) also accepts report-producing callbacks
via `compare_revisions(revisions, development, heldout)` for in-memory studies.

```bash
python -m experiments.arch_autoresearch.validation compare scratch/study.json --plan
```

Planning reads only development reports. The highest Stage 1 `p_accept` among
**revisions** wins, with ties going to the latest. Iteration 1 is always the
baseline, so a manuscript whose revisions all regressed stays in the study.
Save the plan and freeze the development inputs before testing.

## 3. Compare the frozen pair

Supply held-out reports for iteration 1 and the selected iteration only. Other
`heldout` paths may be omitted. Ensure that each pair of reports refers to
the same manuscript version. Never choose a different revision after seeing
its held-out score.

```bash
python -m experiments.arch_autoresearch.validation compare scratch/study.json
```

For each manuscript, the analyzer checks standard blind and offline receipts,
fixed Stage 1 peers within each group, comparable evaluation settings and
disjoint identities across groups. The overlap check includes scored Stage 2
peers from every development revision. Renamed copies are detected by hash.
Detecting a re-encoded copy depends on the available titles and source identifiers.

Each delta is the selected revision minus the original. A delta of 0.03 means
three percentage points. `p_accept` measures calibrated probability and
`overall` measures blind Stage 1 percentile. Each manuscript contributes one
paired change per metric, regardless of revision count. The summary reports
means, medians, signs and a 95% percentile bootstrap interval for each mean
(2,000 manuscript resamples, seed 42). A single manuscript has no interval.
Small or dependent samples warrant caution. These comparisons alone cannot
establish that the feedback caused the change.

Only case IDs, iteration numbers and numeric summaries are printed. Keep
source files and reports private. Real manuscript evaluations belong to the
separate Phase 3b study.

Run the [offline tests](../../tests/test_arch_validation.py) with
`pytest -q tests/test_arch_validation.py`.
