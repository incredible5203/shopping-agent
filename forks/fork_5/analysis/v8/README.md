# fork_5 v8 · Checkout evidence, questions and unresolved searches · 18 December 2026

[Approved plan](../../update-plan-agent-v8-Codex-2026-12-18.md) · [Built source](../../agent.py) · [Shared builder](gates.json) · [Live comparison](audit.json) · [Verification](verify.py)

The implementation starts from v7 at `183bc0bf73ee13d7aaae581cd7f32befa2720031` and the agreed decision at `fd8ac64c5f704862acd380c338f55e7ad0049a56`. The source and distribution have 848,776 bytes, SHA-256 `a606f7568c9fac7fa21a077067a3531e44aaa109a16533c462b034038acd161e`. The increase is 6,091 bytes, leaving 51,223 usable bytes below the exclusive size ceiling. Keep release on hold.

## Implementation and evidence

- The status check in `CartGate` covers grouped baskets, their direct envelopes, affected lines and positive acknowledgements. `note_cart` checks a single add's identifier, typed resulting quantity, fees, explicit payable totals and nested negative status before trusting its local estimate. A disputed line loses the reservation shortcut. A narrowly proven rejected edit may preserve the previous approval. `read_basket` compares unit-price aliases independently of field order. An ordinary subtotal remains separate.
- `Interview.next_question` preserves live follow-ups and an aligned first label. It can ask a single unresolved named property ahead of unrelated optional labels inside an existing interview. The original owner, message, timing, disclosure, answer and approval rules remain in force.
- `collect_fields` tracks clean, explicitly empty detail dictionaries and clears the marker on replacement. `reconsider_edit` accepts literal duplicates of bound requirements, retains a separate proof obligation for the alternative and can show a bounded set of equal-price choices. The first contradictory proposal can prompt one page notice even with no visible affordable alternative. The buyer still has to read and issue a new edit. The agent performs no automatic substitution.
- Production changes against the feasibility experiment include combining the quantity and cost checks, using one status predicate for explicit empty records and checking page history in reverse. Only a later typed continuation on the same tool and other arguments can discharge an observed marker. A second outstanding marker remains an obstacle. The notice comes before building the alternative list. The [additional cases](additional.json) cover these decisions. No experiment switches, fixed product identifiers or test labels were added to the agent.

[Entrypoint checks](checks.json) cover all nine changed or added functions and reproduce all 57 planned store histories. There were 13 completed orders, 43 refusals and one unresolved payment attempt without retry. Fourteen previously accepted contradictory receipts stopped, six clean orders survived and seven valid orders were added. The same run covers the planned repeated gates, old conversation histories, 13 supplemental receipts, 14 question states, nine continuation checks, 17 notice boundaries and five stores with pending opening results. The [independent additions](extra8.py) cover 25 more stores with ten purchases and 15 refusals and seven page histories.

[Decision checks](panel.json) compare all 8,091 selected records across nine drivers against the [plan ledger](../v8-plan/panel.csv.xz), including actions, cart, questions, costs, approvals, request hashes and terminal outcomes. Each complete schedule has 1,079 supplied proposals for 540 tasks. Full menu, repeated brief, optional question, aligned question and resumed searches each yielded 899 correct orders and 180 appropriate refusals. Choosing the last eligible tie member also recovered all 449 affordable conflicts. A stopped search had 493 correct orders, 180 appropriate refusals and 406 feasible refusals. It sacrificed 91 earlier valid orders, added 31 others and held six previously nonminimum orders. All 91 returned when the buyer continued. A buyer repeating the wrong edit or seeing only the proposed products recovered zero of the 449.

[Preserved behavior](preserved.json) includes the old 79 v7 stores, 23 additional stores, 20 choice checks, 46 boundary paths and four return cases. Earlier checks include the v6 matrix and its projections, 89 v6 stores, 24 additional v6 stores, 184 v5 stores, 39 other v5 controls, 469 earlier records and public client behavior. The old assertions are unchanged. The private candidate structure, agent, mining runtime and active model contract tests passed 144 cases.

## Limits and reproduction

The scripted buyer does not measure autonomous search, willingness to reselect, actual inference latency or real model charges. The contact and time reserves remain in place. Opaque page shapes, missing live evidence, conflicting shopper instructions, stale reservations and ambiguous terminal outcomes can still limit fulfillment. No paid v8 run or submission occurred.

The [public model snapshot](allowlist.json) was retrieved from the [provider list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) during this build. All three configured names are in the 63 entries. The hard cap remains 48,855 microdollars. The standard shared builder passed 84 comparisons. Its original fingerprint function ran concurrently, with each input hash checked again at use. A concurrent fork_2 change required a [repeat of the shared metrics](refresh.json) on its updated distribution and a renewed live inventory. The new fork_4 v23 path has the exact previously checked distribution digest. The live comparison covers 481 paths with 457 distinct peer digests. All 1,124 functions are statically reachable. There are no added normalized function or long paragraph matches beyond inherited content. Against the public parent the structural Jaccard is 0.842462, candidate containment 0.875100, parent containment 0.957606 and prompt Jaccard 0.981473. There are 1,004 identical normalized functions. These metrics do not predict external acceptance.

Run from the private ORO checkout. The live option also checks current peer paths and hashes. A later change in the comparison inventory requires a fresh audit before release.

```sh
python3 -IB forks/fork_5/analysis/v8/verify.py --full
python3 -IB forks/fork_5/analysis/v8/verify.py --source dist/agent.py --live
python3 -IB forks/fork_5/analysis/v8/compare.py
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
