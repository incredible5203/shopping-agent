# Evidence for the fork_2 v49 development decision

December 18, 2026 in Berlin · [Frozen v48 review](review-agent-v48-Codex.md) · [Decision and rollback](../../update-plan-agent-v49-Codex-2026-12-18.md) · [Criteria set before selection](protocol-Codex.md) · [Audit](audit-Codex.json)

These tests use local stores, deterministic replies and saved observations. They support a limited development change. The submitted [agent](../../agent_v48.py) and the existing registration stay in place. There was no live inference, purchase, paid evaluation or new submission.

## Read the comparison

Each row counts histories satisfying every expectation. A history can require an order, a prepared basket with no payment or no action at all. The store panels check the call history, cart, payment attempts, receipts and terminal state. The entry tests also invoke the public function with a scripted model. The parser examples only test initial scope. The suites overlap and have different purposes. Keep their denominators separate.

| Panel | Frozen v48 | C only | Y only | P only | All three | Residual failures in the combined trial |
|---|---:|---:|---:|---:|---:|---|
| [Independent, 924](dispatch-Codex.json) | 804 | 876 | 828 | 804 | 900 | 24 missed restarts |
| [Additional store, 1,104](dispatch-Codex.json) | 660 | 888 | 768 | 708 | 1,044 | 24 charges after a literal instruction, 12 edits after cancellation, 24 missed restarts |
| [Follow-up, 552](challenge-Codex.json) | 328 | 456 | 344 | 344 | 488 | 16 charges with a repeated first reply, 16 above the price limit, 32 missed restarts |
| [Crossed price and approval, 368](limits-Codex.json) | 184 | 184 | 200 | 224 | 240 | 112 charges above the limit, 16 missed restarts |
| [Delay, 96](dispatch-Codex.json) | 64 | 96 | 64 | 64 | 96 | None in these controls |
| [Original entry, 33](dispatch-Codex.json) | 27 | 33 | 27 | 27 | 33 | None in these controls |
| [New entry, 24](dispatch-Codex.json) | 15 | 24 | 15 | 15 | 24 | None in these controls |
| [Opening, 14](dispatch-Codex.json) | 8 | 8 | 8 | 9 | 9 | Five requests mixing a restriction and text to copy |

* `u48` is the submitted source and `room` its equivalent layout. `base` is an older control retained by existing tools. In the 4,156-case matrix, 354 gains are relative to that older control. The v48 and combined rows each preserve 3,531 passes.
* C combines the contingent stop and later direct decisions. Y handles a bounded, attributed primary refusal. P interprets a limited set of opening clauses. The [manifest](sources-Codex.json) identifies the exact bytes for each subset. Each comparison tests the effect of adding each change to all four possible combinations of the other two. The [generator](trials-Codex.py) reconstructs the trial and layout in scratch space.
* The [comparator](compare-Codex.py) retains all errors by history and uses `refs` to point to a pair of rows in `records` whenever the result changes. The keys are the first 20 hexadecimal digits of SHA-256 over JSON with sorted keys. A collision with different content fails the run. Unchanged rows contribute to the full group digest. See [the new cases](cases-Codex.py), [the follow-up](challenge-Codex.py), [the call and state index](links-Codex.json) and [99 traced pairs](trace-Codex.json). The 33 entry histories use 333 → 285 scripted model calls. The additional 24 use 312 → 240. The numbers represent simulated work.
* The [pilot](pilot-Codex.json) and [pilot matrix](pilot-matrix-Codex.json) retain the failed alternatives from [the first manifest](study-Codex.json). The [wider opening rule](expanded-Codex.json) passed the [broad matrix](expanded-matrix-Codex.json) and failed four [wording controls](expanded-prior-Codex.json). The [final historical run](prior-Codex.json) restores those four. The [price](amounts-Codex.json), [combined limit and approval](limits-Codex.json), [cart restriction](editing-Codex.json) and [preference](separate-Codex.json) tests diagnose separate causes. None of their extra changes is included.
* Check the [prior store](previous-Codex.json), [newer controls](fresh-Codex.json), [historical cases](rechecked-Codex.json), [choice state](preference-Codex.json), [product and checkout](transfer-Codex.json), [matrix](matrix-Codex.json) and [preservation](preserve-Codex.json) separately. Other checks cover [contact reserves](reserve-Codex.json), [termination](endpoints-Codex.json), [grants](grants-Codex.json), [new combinations](unseen-Codex.json) and [interacting decisions](interaction-Codex.json). The [v29](grid-Codex.json) and [earlier](past-Codex.json) archived requests stop at the first discrepancy. The candidate changes no replay relative to the control. Against the original transcripts, five v24 paths stop on a model request and one on a store action or observation. Two v25 paths stop on a store action or observation. These eight incomplete histories receive no completion credit. The other 362 reproduce fully, including 252 recorded wins.
* The [current and historical checks](gates-Codex.json) pass all 49 current checks. The public comparison covers 354 sources. The team check found no additional shared functions or paragraphs after excluding public material. The older checks still score 38/42 on v21 cases, 1/4 on interview, 3/4 on approval proof, 15/25 on the v10 review and 5/7 on purchase validation. All five agree with the frozen control. The [isolated build](build-Codex.json) reports byte size, entry point, identity, security and comparison results. Its comparison inventory grew from 65 at the v48 freeze to 67 in the final trial. The highest unpublished structural and prompt similarities are 0.318170 and 0.755738. This inventory is distinct from the 354 public sources in the separate team check. Neither isolated build success nor local matching can predict online acceptance.

## Reproduce

Run from `private/oro` with the repository Python 3.12 environment. The first command checks the stored evidence, reconstructs the candidate hash and validates the decision. Add `--working` to require the current working and distribution files to equal v48. The deliberate `--release` test must fail with the safety hold.

```sh
python3 -IB forks/fork_2/analysis/v49-plan/audit-Codex.py
bash forks/fork_2/analysis/v49-plan/reproduce-Codex.sh
```

The second command regenerates the comparisons. Supply an empty scratch directory as the optional first argument or let the script create one. It requires the Git control objects, local team and public inventories, and the saved `fork2-v{24,25,26,27,29}-2026-12-17/paid` directories under `../../local-runs` or `ARCHIVES`. No credentials are needed. The [archive runner](archives-Codex.sh) only reads existing observations. Public and team inventories can change over time. Review a changed inventory before accepting any new comparison. The script compares the generated evidence with the stored files and leaves scratch output for inspection.
