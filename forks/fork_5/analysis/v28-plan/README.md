# Evidence for the fork_5 v28 decision · 19 December 2026

[Decision and release gates](../../update-plan-agent-v28-Codex-2026-12-19.md) · [Frozen control](../../agent_v27.json) · [Protocol](protocol.md) · [Outcome and file hashes](summary.json)

The study uses v27's source, distribution and freeze record together. Each alternative is a disposable in-memory source. No provider, practice world or archived competitor runs in these fixtures. The agents see the store's observations and the outputs of a scripted reviewer. The full inventory, billing contract and reference basket belong to the test harness.

## Reproduction

From the private repository at the decision commit, run Python 3.12 with assertions enabled. These commands check existing files. The recording option is reserved for a new experiment.

```sh
Q=forks/fork_5/analysis/v28-plan
python3 -IBu "$Q/trial28.py" v27 scoped
python3 -IBu "$Q/trial28.py" ABRTFGCDL
python3 -IBu "$Q/evidence28.py"
python3 -IBu "$Q/units28.py"
python3 -IBu "$Q/margin28.py"
python3 -IBu "$Q/verify28.py"
```

| Evidence | Interpretation |
| --- | --- |
| [Control and layout](core28.py) · [Alternatives](variants28.py) · [Runner](trial28.py) | Compare parsed trees and compiled units before changing behavior. Each full candidate runs all prior 124 groups, five additional panels, a repeated-module schedule and a path check. Verify the previous results against both sets of physical v27 replays. |
| [Approvals, sorting and adjacent limits](cases28.py) | Each group contains 15 conditions × two product pairs × two assignment orders × one or two lines. Reversing assignment can leave a one-line case unchanged. Some conditions purposely repeat a visible contract. Correctness is tested against actual purchased IDs and quantities. A negative answer is useful only after review of the appropriate total. The separate completeness field records missing evidence even when the purchased item is correct by coincidence. |
| [Manual page requests](fee28.py) | The driver can propose an outstanding cursor twice. Compare offers with no fee, approved exact billing, neutral trailing notes, conflicting descriptions, an actual extra charge, different currency, absent evidence or refusal. The store performs its own billing. Inspect fee amounts, paid reads, requests and final orders independently. A blocked request incurs no simulated store fee. The quoted operator case can complete through a manual call. |
| [Stockout currency and labels](money28.py) | Rug and headphone categories with both suggestion orders. Distinguish explicit display requirements, defaults, exceptions, statements quoted as examples, revised requirements, nonfinancial labels and price-bearing notes. The scripted reviewer intentionally inverts selected quotes. Actual insertions, removal, new payable amount, final price and purchase are observable. |
| [All paired cases](coverage.csv) · [New cases](decisions.csv) · [Earlier six panels](previous.csv) · [Alternative comparisons](arms.csv) | The first changed model request is one-based. Zero means no changed request. All subsequent replies are derived from the state of the particular arm. Deduplication counts identical paired evidence once, including goals, observed contract, actions and both sequences of requests. The resulting records still share logic and are not independent samples. |
| [Method table](methods.csv) · [Static graph](dependencies.json.xz) · [Paths](data/ABRTFGCDL/paths28.json.xz) · [Module reuse](data/ABRTFGCDL/order28.json.xz) | Distinguish static dependencies, shared state and observed call stacks. Tracing must preserve the uninstrumented result. Sixteen isolated launches are compared with 73 launches on a reused module in grouped, reversed, interleaved and uneven orders. |
| [Buyer answers](answers.csv) · [Item discovery](discovery.csv) · [Assertions](verify28.py) | Preserve the prior ability to identify, select and retain eligible products, preserve pending commitments, prevent new wrong payments and validate new contacts against the requested approval. Check every retained discrepancy against its historical predicate. |

## Independent follow-ups

[Decision traces](evidence.json.xz) from [the instrumented run](evidence28.py) reproduce 20 complete episodes per arm. The before/after fields give the step, remaining steps, ending reserve, messages used, short-search marker, outstanding cursor strings, paid amount and cart-touch flag. The events distinguish a listed tool, dispatch, a withheld proposal and an accepted replacement. A nested call can appear inside an earlier event.

[Unit test](units28.py) · [Paired records](units.json.xz). The CAD shelf inherits a scripted GBP budget interpretation. Repeating all twelve CAD paths with the same shopper, inventory, offers, selected IDs and insertion sequence but a CAD budget distinguishes an item filter from a later veto. [Window test](margin28.py) · [Paired records](margin.json.xz). Repeat nine price-ordered cases with one and two lines at three adjacent step allowances. Both studies are sensitivity checks outside the 608 primary rows.

## Reading the results

`correct` denotes a reference-compliant order, `held` a justified nonpayment, `wrong` an incorrect order and `miss` a lost opportunity or an incomplete process. `charged` takes precedence in the manual fee panel when the debit violates the fixture's permission. A miss can be an appropriate conservative response to insufficient visible evidence. It does not earn credit. A correct basket can also come from an incomplete search. The secondary indicators and the per-case ledger expose this ambiguity.

All time and costs are simulated. The measured resources include model requests, contacts, actions and store debits. They cannot establish production latency, inference cost, availability, shopper intent beyond the given examples or the next race distribution.
