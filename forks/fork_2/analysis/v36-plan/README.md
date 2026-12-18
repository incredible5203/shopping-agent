# v36 planning evidence

December 18, 2026 in Berlin · [Decision and implementation order](../../update-plan-agent-v36-Codex-2026-12-18.md) · [Protocol](protocol-Codex.md) · [Audit output](audit-Codex.json)

The study compares committed v35 with disposable changes. The five-component source is eligible for development only. No freeze, submission or live inference took place. The amount intervention is an additional diagnosis outside that source.

## Evidence map

| Question | Evidence |
|---|---|
| Which definitions and state transitions changed? | [Git control and spacing](baseline-Codex.py), [layout sites](baseline-Codex.json), [trial generator](sources-Codex.py), [all hashes](sources-Codex.json), [callers, line numbers and readers](structure-Codex.json) |
| Why does a shop message lift a ceiling, or a valid restart fail? | [Q and R](authority-results-Codex.md), [independent ledger trial](ledger-Codex.json), [restart interventions](restart-Codex.json) |
| Why can permission for one item lead to a different charge? | [Stock and quote history](stock-results-Codex.md), [combined shop observations](stock-check-Codex.json) |
| Why can a correct choice erase payment authority? | [Product ownership](choice-results-Codex.md), [state substitutions](choice-cause-Codex.json) |
| Why can a compound preference or a shared tool change the basket? | [Reply and dispatch study](entry-results-Codex.md), [counterexamples](entry-challenge-Codex.json) |
| What if the price and payment instructions are already lost at entry? | [Amount and question study](sequence-results-Codex.md), [state and receipt records](sequence-Codex.json) |
| What happens when components are combined or removed? | [Earlier witnesses](joint-Codex.json), [targeted interactions](interaction-Codex.json), [isolated builder](build-Codex.json), [gate results](gates-Codex.json) |

Reports that store differences use the original rows plus the named trial's overrides. The record dictionaries map references to complete observations. [The audit](audit-Codex.py) reconstructs both interaction tables, verifies their signatures and compares each originally clean public observation. The sequence report also records changes in internal state. A change to a trace counts even when the final outcome is still correct.

## Remaining legacy failures

The [unchanged matrix](matrix-Codex.json) reports differences relative to [the v35 comparison](../v35-plan/matrix-Codex.json). Recover group names and individual misses from [the earlier records](../v34-plan/matrix-Codex.json) by overlaying `arms.dcis.changes` on `groups`. The v35 and selected v36 deltas are both empty. The 49 groups include multiple observations of related actions. A failed parser, unsupported operation or missed purchase is not necessarily a charge. Only the four amount groups below were individually recounted as paid failures in the [sequence study](sequence-results-Codex.md).

| Group prefix | Groups | Correct / total | Remaining | Boundary to investigate |
|---|---:|---:|---:|---|
| amount | 4 | 252/516 | 264 | Initial constraints, question purpose and effective payable total |
| prior | 11 | 468/698 | 230 | Earlier answers, refusals, evidence exposure and their interactions |
| edit | 6 | 106/209 | 103 | Absolute quantity versus delta, boundary types and operation dispatch |
| extended | 9 | 872/970 | 98 | Original restrictions, revisions and later answers |
| scope | 2 | 64/152 | 88 | Scope of a prior ban after preference and repeated questions |
| reply | 4 | 128/188 | 60 | Compound cancellation, order hold and product answers |
| price | 1 | 82/132 | 50 | Explicit checkout language and preservation of amount |
| Other named groups without a prefix | 12 | 1,205/1,291 | 86 | Late dialogue, initial intake and related controls |
| Total | 49 | 3,177/4,156 | 979 | No change on the selected five components |

Retain the detailed [earlier authority review](../../review-agent-v28-authority-Codex-2026-12-17.md) and [residual review](../../review-agent-v28-residual-Codex-2026-12-17.md) when working on unmodified paths. Distinguish item quantity, cart authority, dispatch intent, approval, final proof and retry availability. Do not treat all 979 as one grammar defect.

## Preservation and playback

* [Preservation](preserve-Codex.json) retained identical signatures across 1,318 cases. [Checkout and ending controls](endpoints-Codex.json) stayed at 245/372. [Reserve controls](reserve-Codex.json) retained 50 orders in 192 cases. [Paired records](paired-Codex.json) retained 396 identical comparisons for each of two fixtures. These totals overlap.
* The same 49 current checks passed. The recovery tests kept all 156 orders in 672 cases with zero invalid or unfinished paths. The 67 duties and 56 holds were unchanged. Prior historical weaknesses remain, including 38/42 on v21, 1/4 on interview, 3/4 on approval proof, 15/25 on the older review and 5/7 on purchase validation.
* [v29 playback](grid-Codex.json) completed 74/74 with 51 recorded wins. [v24–v27 playback](past-Codex.json) completed 288/296 with 201 recorded wins. The same eight histories stopped at a request mismatch. Their partial records do not establish an outcome. The row digests and exception lists match previous evidence. This replay cannot estimate a new live score.

## Reproduction

Run in Bash from `private/oro` with CPython 3.12 and assertions enabled. The first command needs Git history, the stored results and unchanged frozen v34 files. It rebuilds temporary sources and checks the recorded comparisons without requiring the original paid archives. Add `--working` to require the installed v35 pair. The release check deliberately exits with status 1.

```bash
H=forks/fork_2/analysis/v36-plan
set -eo pipefail
python3 -IB "$H/audit-Codex.py" | cmp - "$H/audit-Codex.json"
```

For the [full offline rerun](reproduce-Codex.sh), use the study revision with the v35 pair installed, the same builder comparison set and the five existing local archives in `../../local-runs` or an equivalent `ARCHIVES` directory. The script prints the temporary output location, compares report bytes, and expects the release block. It does not fetch files or call a model. Individual shop instructions are also in the stock and choice reports.

```bash
bash forks/fork_2/analysis/v36-plan/reproduce-Codex.sh
```
