# Reproducing the v10 review and v11 decision

[Decision and rollback](../../update-plan-agent-v11-Codex-2026-12-18.md) · [Investigation protocol](protocol.md) · [Frozen source](../../agent_v10.py) · [Paid records](../v10-paid/README.md) · [Results](summary.json) · [Paired cases](effects.csv)

All commands run offline from the private checkout. The [control loader](base11.py) reads pinned Git objects. The [trial generator](trial11.py) changes source strings only in memory. All proposed decisions use the local simulated shop or an isolated alternate store. There is no candidate file, model connection or paid replay under changed prompts.

```sh
python3 -IB forks/fork_5/analysis/v10-paid/verify.py
python3 -IB forks/fork_5/analysis/v10/verify.py --full --workers 4
python3 -IB forks/fork_5/analysis/v11-plan/verify11.py
python3 -IB forks/fork_5/analysis/v11-plan/verify11.py --full --workers 5
```

The regular [check](verify11.py) compares the original source, distribution, frozen source, manifest, verification objects and paid records to Git. It re-derives the [static inventory](dependencies.json), an earlier changed approval predicate and all [summary](summary.json) and [pair](effects.csv) fields. Full mode also replays the paid verifier, regenerates all new ledgers and runs the historical comparison and all eleven prior suites on both the intermediate and selected experiments. Preserve the audit cache or the 462 pinned input digests for a historical comparison. Build-time comparisons must use live inputs.

## Reading the evidence

| Files | Quantity and interpretation |
|---|---|
| [Paid events](events.csv) · [Groups](events.json) · [Messages](contacts.csv) · [Driver](ledger11.py) | One row per task and one per dispatched contact. Counts of initial visibility, disclosure, first minimum-cost basket, first gradeable basket, changes, contacts, errors, calls and charges come from the original history. Zero in a step column denotes no occurrence. `left` is measured after the ending. `merchandise` waives only question and approval obligations. `hypothetical` keeps both. Neither changes the paid result. `first_visible_optimum` uses the local grader to identify an opened cheapest matching detail per line. |
| [State](state.csv) · [Approval predicates](questions.csv) · [Driver](probe11.py) | Independent projections on observed inputs. `repeat` counts visits to a prior nonempty basket. `again` counts repeated additions of inspected nonmatches. `lost` lists steps leaving a fit. `issue` comes from a hypothetical visible brief with actual observed details, answers, counts and the latest active read if available. Missing internal evidence, buyer judgements, holds and actual contact origin cannot be reconstructed. `guide` measures the eligibility predicate on 137 original questions under a literal duty and otherwise clean gate state. It cannot predict how a fresh model would respond. |
| [Store histories](stores.json.xz) · [Driver](stores11.py) | 25 variants × 80 independent `agent_main` runs. The alternate storefront uses notebooks, GBP and different tool schemas. The model issues new calls for the active prompt, cites the current duty or supplies the specified adverse response. `methods` captures returns along the live path. `late` advances the clock beyond the deadline. `pending-order` deliberately leaves the payment unresolved. Neither receives credit. |
| [Decision histories](panel.json.xz) · [Driver](panel11.py) | Reuses the [earlier isolated driver](../v9-plan/panel9.py) with checked substitutions. External code supplies the product proposals, some deliberately unsuitable. Live shop observations determine edits, messages, basket reads and outcomes. Only the literal control and selection include all 540 assignments in this driver. Other approval contrasts use the same 180 tasks. A separately generated response follows or ignores guidance as specified. These are decision experiments with scripted choices. |
| [Additional contrasts](edges.json.xz) · [Driver](edges11.py) | The prompt set pairs 21 situations with a responsive and an unresponsive proposer. It includes a named-item success, mandatory supplementary information, a second question, a withdrawal and previously unsafe generic proposals. The receipt probes vary one part of a revision at a time. The seller probe adds an instruction outside the original grader and independently checks the lack of seller evidence. |
| [Pair derivation](report11.py) · [Regression runner](preserve11.py) · [Preliminary](preserved.json) · [Selection](preserved-guide.json) | Rows show the first changed model request and action, actual outcomes, shopper contacts, calls, steps, synthetic charges and cart data where present. Zero means no difference. For the panel the action comparison uses tool sequence, edited IDs and dispatched text. `wire` hashes the complete history. Store comparisons use full actions. First-request differences use an ordered fingerprint sequence with the established normalization of the two concurrent initial store requests. Subsequent outputs are generated independently. |

## Experiment key

The selected combination is `BISRNQWG`. These letters identify disposable trials only. They are never supplied to an agent, stored in the frozen code or used to select behavior by task.

| Trial | Intervention |
|---|---|
| `v10` | Exact frozen bytes. |
| `A` / `B` | Recognize the direct shopper duty or a bounded family of synonymous direct duty labels. Both still require the shopper's own instruction. |
| `I` / `C` / `S` | Additional purchase-question openings, then early context exclusions, then full monetary-question matching against the current basket. `S` includes `C`. `C` and `S` default to the direct duty when `B` is absent. |
| `R` / `N` / `Q` | Reserve a live check for each line when required, preserve existing generic duty handling while recognizing a direct “with a total” phrase, and avoid treating quoted product fields as instructions. The earlier `BIS` experiment changed a prior generic predicate. The original expectations remain intact. |
| `W` | Further limit simplification to familiar shopping clauses, separately recognized field questions and an unambiguous single request. Unknown clauses retain original behavior. A vocabulary filter alone cannot prove semantic completeness. |
| `H` / `G` | Test a general prompt hint against guidance restricted to the same order context. `WG` tests restricted guidance without the new proposal rewrite. `BISRNQW` tests the rewrite without the hint. `BISRNQ` is the intermediate rewrite before the additional-clause probes. |
| `D` / `X` / `L` | Deliberately weak comparators accepting an approval keyword, an unrelated affirmative, or a receipt without valid cited evidence. None is selected. |
| `E` / `T` | Ignore uncovered optional receipts for proposal advice, or include told-only constraints even when the summary has no requirements. Test both separately and together. Advice is consumed by a fresh scripted choice. |

The `literal` and `short` drivers vary the approval label. `standard` keeps the existing generic label. `guided` and `ignore-guide` supply a verbose question unless the model is scripted to heed an active hint. `empty` asks about delivery. `misleading` asks about size while mentioning order placement. The latter can produce a false positive from the local shopper. `history` includes a hidden field reply. `silent` includes an optional message and omits the fresh cart read. `readback` repeats it with that read. `told` injects an extra seller requirement into the first item's spoken needs with an empty summary. `both` combines this with optional contact. The two seller contrasts measure missing proof independently of the unmodified grader.

Reported paid cost is in USD. Offline charges are fixed or deliberately manipulated microdollars used by the test transport. Equal model-call counts do not guarantee equal real cost or elapsed time. The hint adds input text and the selected checkout can require a further environment read.
