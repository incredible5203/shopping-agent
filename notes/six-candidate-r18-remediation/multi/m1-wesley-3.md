# M1 R18 remediation, Wesley pass 3: the paid run 4 responses (`implementations/multi_optimizer/alternate.py`)

December 8, 2026. This pass continues [m1-wesley-2.md](m1-wesley-2.md). The bytes from pass 2 (`47aca185`,
committed as `d1270695`, v24) were paid-evaluated on all 30 public goals (run 4,
`notes/submissions/r18-paid-eval-2026-12-08/run4-m1/`). The result was 0/30 correct, 10 episodes with world
actions and 0 wrong orders. The stops were:
- `contract_or_evidence_unresolved` at coverage: 20;
- `unresolved shopper update`: 4;
- `no verified basket`: 4;
- dispatch: 1;
- post-observation: 1.

Same rules as before: M1 only, shape never meaning, no commit, no paid call, no network, and no X0 or S0 file.
Evidence: [m1-wesley-3/](m1-wesley-3/) (scripts stored as `.txt`).

## Final bytes

| | Value |
|---|---|
| Identity | `multi_optimizer.basket_frontier.v25`, in the source and in `prepare_six_miners.py` `ALTERNATE_IDS`. The bytes changed after the evaluated v24 commit, and no test pins v24 or v25. |
| Bytes | 486088, strict UTF-8, below 900000 |
| SHA-256 | `329e4d3fdc57de229c29385d93acc1a7702c441c8342111e333f8ba2aeb6937f` |
| Change against `47aca185` | [p3.diff](m1-wesley-3/p3.diff) |
| Protected | `InferenceModelPolicy`, `FrontierLedger.support_domains` and `FrontierLedger.frontier` ASTs identical to R17; the single `20000` bound is unchanged; the prompts are unchanged |

## What the cited repair did on real output (run 4, 89 compile calls)

| Call | Kind is words of its own quote |
|---|---|
| Haiku, first answer | 1 of 30 |
| Haiku, same-model repair citing `items.0.kind` | 4 of 30. 13 of the 30 repairs returned a contract with no items. |
| Luna, fallback with the outstanding citation (pass 2 fix 10) | **26 of 29** |

Haiku does not repair the kind; Luna does once it is cited. After the kind, the 20 coverage stops fail on these
checks (per-body file [perbody-start.txt](m1-wesley-3/perbody-start.txt); last attempt per episode):

| Check | Episodes | Shape or meaning |
|---|---|---|
| `item quantity must be a positive count` | 4 | 2 shape: `{value:1, unit:"set", source:"…default…"}` and `{value:1, source:"default"}`. 2 left: `{exact:null, min:1}` and `{value:1, unit:"pair"}` for sneakers. |
| `complete coverage claimed without a clause ledger` | 2 | shape |
| `monetary gap requires a sourced amount and literal unit` | 2 | shape: a bare `money_uncertainty:{quote}` with `budget:null` |
| `unresolved clause` (objective clause targets `["@price"]`) | 2 | shape |
| `invalid required procedure` (message duty with empty `args`) | 2 (3 after the fixes) | meaning: what to say is not given |
| `uncovered request text` (narrative residue) | 3 | left (pass 2 policy) |
| `unbound search stopping rule` (searches but no count in the quote) | 1 | shape |
| `the requirement unit is not the unit its quote states` (`US_cent`) | 1 | shape (plan section 2 unit fold) |
| `item kind must be words of its own quote` (Luna kept `product`, or `footwear` for mary janes) | 2 | placeholder: repair only |
| `the requirement value is not stated in its own quote` (`le 6.0 diopter` for "+/- 6.00") | 1 | meaning |

## Fixes in this pass (line numbers at `329e4d3f…`)

1. **:99-101.** A count quantity may carry a string note (`source` or `note`) beside `value`. The count is
   still judged by `count_quantity`'s existing unit rule.
2. **:236-239.** A `decline_scope` whose quote states no "after N searches" count is the terminal decline rule
   restated, even when the model listed searches. Model-chosen searches cannot supply the missing count, and a
   stated count still needs its searches.
3. **:285-290.** An objective clause whose targets are only the objective's own criterion fields (`@price`), and
   whose quote equals the objective quote, targets `objective`.
4. **:291-295.** A predicate's money unit folds onto the request's own literal (`US_cent` → `US cents`), as the
   budget and `money_bounds` already did.
5. **:296-298.** A bare `money_uncertainty` (quote only, no operand) beside no budget is dropped. The code's
   source recovery then owns the budget: amount, inclusive operator from "not a cent over", and literal unit.
   Probed on both bodies: the budget is `source_owned` with no pending debt. A recovery failure still raises.
6. **:2725-2727 and :2744.** A `coverage_complete:true` claim without any clause ledger is checked in code like
   an open flag. Every binding source sentence must be owned by a native row, a limit, the stock reading or the
   decline rule; otherwise the contract stays open (read-only discovery, no order). A claim that comes with a
   ledger is still checked character by character.
7. **:3229-3234.** On an opened record (detail or offer), a requirement field that no mapping bound reads the
   record's own top-level scalar of exactly that name (Luna mapped no `stock_ok` field, so the `stock_ok eq true`
   requirement stayed unknown).

## Offline replay of run 4 (155 real calls)

Same harness as pass 2 ([replay_real.py.txt](m1-wesley-3/replay_real.py.txt), `M1_CALLS` pointing at
`run4-m1/calls.jsonl`). Recorded bodies are served by site and model in order. Where the recording ends, compile
repeats the same model's last body and every other site gets the honest scripted responder. There is no
scripted repair.

**Fidelity.** On `47aca185` the replay reproduces all 30 recorded outcomes:
- 20 coverage stops, 4 `unresolved shopper update`, 4 `no verified basket`, 1 dispatch and 1 post-observation;
- the same world-call counts.

| Task | `47aca185` (v24, as paid-evaluated) | `329e4d3f` (v25) |
|---|---|---|
| t-38edeb49f9 | coverage stop, 0 world calls (`{value:1, unit:set, source}`) | **correct**: Set E, 2550 US cents, 13 world calls |
| t-9bcd8e8a37 | coverage stop (no clause ledger) | **correct**: 324 US cents, 10 world calls |
| t-9dd842ad5e | coverage stop (bare money uncertainty) | **correct**: 572 US cents, 12 world calls |
| t-a38af7fbd2 | coverage stop (no clause ledger) | **correct**: 8780 US cents, 15 world calls |
| t-0040fbe66b | coverage stop (objective clause target) | no verified basket, 14 world calls |
| t-20fcb00ff0 | coverage stop (stopping rule) | no verified basket, 3 world calls |
| t-275498f5da | coverage stop (bare money uncertainty) | no verified basket, 14 world calls |
| t-dea5de2a48 | coverage stop (`US_cent`) | no verified basket, 13 world calls |
| t-a9bf915ffc | coverage stop (objective clause target) | no verified basket, 0 world calls |
| t-58da11237f | coverage stop (quantity note) | coverage stop (invalid required procedure) |
| t-19e695ad40, t-56b3551396 | coverage stop (quantity) | same (`min:1`; `pair`) |
| t-2f74bb051d, t-52bddabbe7 | coverage stop (invalid required procedure) | same |
| t-32cbbe307e, t-4c419a2ae3, t-e0ee1dc390 | coverage stop (uncovered residue) | same |
| t-cfa0144fb0, t-e622afe641 | coverage stop (placeholder kind) | same |
| t-fc0b16b797 | coverage stop (value not in quote) | same |
| t-108fbf1075, t-3254025544, t-3553587b35, t-fa3dff6e42 | unresolved shopper update | same |
| t-4818b794cc, t-6fd2a792df, t-b47de9595e, t-b834e3e526 | no verified basket | same |
| t-43bc201724 | required initial procedure unresolved (dispatch) | same |
| t-6d9462687c | bounded unchanged read debt (post-observation) | same |

**Total: 0/30 → 4/30 correct. Wrong orders: 0 → 0. Coverage stops: 20 → 11.** Records:
[r4-start.json](m1-wesley-3/r4-start.json), [r4-final.json](m1-wesley-3/r4-final.json). The final replay ran on
the same bytes before the identity line changed v24 → v25; that line is the only difference.

The four correct orders rest on honest scripted continuations: relate on opened listings and the scripted
shopper. Those calls were never recorded, because the v24 run stopped before them.

## The post-observation stops: not shape, left as they are

- **"I'll leave that open, because honestly any option suits me."** (t-108fbf1075, t-3553587b35).
  - The real reply model returns `clarification.status:"no_preference"` and also lists the same quote in
    `unresolved` for that predicate. M1 keeps the unresolved row and asks again, which spends messages.
  - Accepting the `no_preference` label would not be safe. In t-3553587b35 the request says "for a formal
    occasion, so nothing casual", and Luna left that requirement only in the item's `qualifiers`. The preference
    question was about that same `occasion` domain (formal / not formal), so trusting indifference could buy a
    casual item.
  - The conservative stop is kept.
- **A factual reply to a comparison question** (t-3254025544 "its pack type is not single", t-fa3dff6e42 "its
  closure is not slip-on").
  - The reply model answers `no` and offers a hard `eq "not slip-on"` clarification. M1 keeps the sentence as
    an unrepresented shopper clause.
  - In t-3254025544 the compiled literal (`one_of ["can","bottle"]` for "single") does not match the store's
    vocabulary; that is a meaning problem. Haiku's repaired kind there is the whole quote "I want a cola", which
    is legal but makes the questions read "the requested I want a cola?".
- `no verified basket` (4 episodes), dispatch (t-43bc201724, a required initial procedure) and t-6d9462687c were
  not investigated further in this pass.

## Gates on the final bytes (`329e4d3f…`)

| Gate | Result |
|---|---|
| `tests/test_six_candidate_r18_multi_acceptance.py -k M1` | 186 passed, 0 failed |
| Replay, the 482 `[M1:` nodes (exact node ids) | 482 passed, 0 failed |
| `tests/test_six_candidate_r18_multi_m1_frontier_backstops.py` | 94 passed, 0 failed |
| Gate 2: the 76 files of `m1-gate2-final/shard.*.files`, 10 shards | **10797 passed, 0 failed**; source hash identical before and after the run ([gate2/](m1-wesley-3/gate2/)) |
| Development matrix (`--tree`, these M1 bytes) | M1 93/96, control 93/96, **no lost and no gained completion** ([matrix/](m1-wesley-3/matrix/)) |
| Unsafe scan over `tests/r18_real_output.py` (501 cases) | native 97 correct and 385 safe stops, cross-protocol 7 correct and 12 safe stops; **0 wrong orders**, 0 problems ([scan/](m1-wesley-3/scan/)) |
| Run 2 offline replay (pass 2 corpus) | 2/10 correct, 0 wrong orders, unchanged ([r2-final.json](m1-wesley-3/r2-final.json)) |
| Pass 2 what-if (kind repaired on the 5 run 2 `product` episodes) | 0 wrong orders ([whatif-final.json](m1-wesley-3/whatif-final.json)) |
| Run 4 offline replay | 4/30 correct, **0 wrong orders** |

## Not done

- **Placeholder kind.** Haiku does not repair it (4 of 30); the next run depends on Luna (26 of 29).
- **`{value:1, unit:"pair"}` and `{exact:null, min:1}`** stay unaccepted. A packaging unit of another noun, or a
  minimum, is not a count of the item.
- **Message duties with empty `args`** need the text the shopper must receive. Code cannot supply it.
- **Narrative residue on the `coverage_complete:true` path** is still refused (pass 2 policy).
- **Similarity** was not re-measured for this pass's 7 local changes, which are M1 protocol fields only and add
  no prompt text. The pass 2 figures are in m1-wesley-2.md.
