# fork_5 · Investigation of frozen v13 · 18 December 2026

[Decision and rollback](../../update-plan-agent-v14-Codex-2026-12-18.md) · [Initial protocol](protocol.md) · [Paired histories](effects.csv) · [Totals and source hashes](summary.json) · [Verifier](verify14.py)

[core14.py](core14.py) checks build `b72915e8882952d0207e3f675082a6d06b11347c` and freeze `3d0df0a5b4a90a9ac919166f17bbe628b198923a`. It checks all three source images against each other and the historical Git objects and binds the prior paid evidence to its hash. The [static map](dependencies.json.xz) covers 1,126 functions and 518 state names with incoming calls, outgoing calls and reads, writes and mutations. Static name matching can overcount dispatch targets and miss indirect calls. Use the paired observations and executed returns to establish behavior.

## Experiments

Every `.xz` file contains UTF-8 JSON. The throwaway sources exist in memory only. The 29 configurations include v13, differing subsets of the experiments and rejected alternatives. `PSQIDEGK` is the selected development experiment. The older intermediate variable names `FINAL` and `CANDIDATE` in the drivers denote the two earlier comparisons, `PSQIDEAJ` and `PSQIDEG`. They are retained to reproduce failed decisions. The selection in [summary.json](summary.json) is authoritative for this plan.

| Switches | What changes | Source |
|---|---|---|
| P, S | Price suggestion on a matching addition, then positive coverage of raw clauses and requirements | [First experiments](variants14.py) |
| W, V, T | Price page notice, last-minute veto, or unconditional validation of later terms | [First experiments](variants14.py) |
| A, L, J | Single-line count and name, loose description, or additional title restrictions | [First experiments](variants14.py) and [refinements](refine14.py) |
| Q, I, D, E | Check comparable offers, tolerate a same-edit pending echo only for advice, permit a bare sibling, skip stores with a recognized live reader | [Refinements](refine14.py) |
| N, B | One price notice across shelves or suggestions only for an apparent budget overrun | [Refinements](refine14.py) |
| G, K | Require a recognized offer shape, then account for nested quantities, spaced monetary expressions and cheaper unresolved alternatives | [Offer shape](settle14.py) and [last boundaries](close14.py) |

- [Price driver](price14.py) uses the preserved [store and decision driver](../v9-plan/panel9.py). It initializes a controlled state, supplies the proposed item and scripts whether to follow advice. It invokes actual cart edits, reads, gates and terminal actions with the store grader. The calls counted here exclude generating the initial proposal. [Pilot](price.json.xz), [refinement](refined.json.xz), [expanded](paired.json.xz), [narrow](stress.json.xz) and [selected](closed-stress.json.xz) record every row. [Individual scope options](closed-margins.json.xz) isolate the two enabling guards.
- [ledger14.py](ledger14.py) joins the eight schedules by task and proposal. They contain 540 full-price decisions, 168 each for ignoring, stopping on a prefix or resuming only after a notice, 163 each for normal, stale-but-intact and missing first lines, and 1,079 historical decisions. The same task can occur in several schedules. `wire` indicates a changed store history, `requests` indicates a changed sequence of recorded model requests and all deltas are selected minus v13. `paid` is simulated microdollars. [Reasons](reasons.json.xz), [first restriction](blocks.json.xz) and [last restriction](returns.json.xz) document the mutually exclusive attribution in the price group. Return lines in each trace refer to its own generated source.
- [Store cases](stores14.py) and [reader variants](entered14.py) enter through the full miner with fresh scripted replies at each decision. Compare [initial stores](stores.json.xz) with [aligned and changed titles](entered.json.xz). The opening listing remains the same across each pair. The live reader is removed in the `fixed` group. This group makes no guarantee about later prices. The driver deliberately allows an expensive purchase in the control. A payment alone cannot establish compliance with a minimum objective.
- [Joint cases](joint14.py) combine selection changes with count, name, amount, shopper reply and extra commercial terms. Compare the [first combination](joint.json.xz), [narrower store checks](probes.json.xz), [new counterexamples](margins.json.xz) and [last probes](closed-probes.json.xz). The last 12 third-offer and text controls permit advice only on the ordinary cheaper, sold-out and higher third-offer cases. Abstention leaves the original proposal in place. The independent seller example in [reasons14.py](reasons14.py) injects state to isolate the downstream guard.
- [Twins](twins14.py) replay 81 two-line cases without an interview or approval duty. In [each pair](twins.json.xz) the actual observation sequence is identical until the terminal decision. A separate copy applies one additive edit. Neither original store receives a retry. The [title reconstruction](inspect14.py) joins the exact pre-contact cart to [historical wording](titles.json). [Projection](project14.py) stops before the contact. [First](projection.json) and [restricted](checked.json) projections retain both reconstructed duty labels.
- [Historical driver](regress14.py) reruns the frozen control's 32 groups against the [combined](regress.json.xz), [narrow](comparison.json.xz) and [selected](closed-comparison.json.xz) programs. Only the source binding is replaced. The 74 exclusions use the original case runner directly because the build wrapper requires the historical source hash. The verifier compares outcomes before accepting source-dependent digest changes and disregards shifted line numbers in otherwise identical traces. The rejected combined program changes six historical classifications and one older projection predicate. The selected price experiment retains the original 14 classifications and all 64 predicate differences. All three expose the strict price-history failure. The selected program first changes `t-ab4b7d1c62/dearer` from above minimum to a correct order. The full ledger continues past it.

## Reproduction

Run from the private repository root. The default verifier checks version pins, dependency extraction, source generation, data digests, the paired ledger and comparator differences. Full mode also replays the experiments in memory, including the comparison to the peer hashes from the v13 audit. It needs the archived inputs and can take several minutes. No winning agent is executed for comparison.

```sh
python3 -IB forks/fork_5/analysis/v13/verify.py --source dist/agent.py
python3 -IB forks/fork_5/analysis/v14-plan/verify14.py
python3 -IB forks/fork_5/analysis/v14-plan/verify14.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

The four private test modules passed 144 tests. Actual proposer behavior, costs, timing, scores and generalization to held-out interfaces remain unmeasured. There was no v14 build, freeze, paid evaluation or submission.
