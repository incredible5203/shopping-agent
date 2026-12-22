# kite v3 · Race 62 qualification on December 22, 2026

**Qualification missed.** The server recorded kite v3 on ridge/hot2 at 18:46:55 UTC with version ID `06b2ac59-f6c3-72b4-8000-a8501b021996`. The [status snapshot](status.json) shows `ELIGIBLE`, two completed evaluations, a closed score of **0.1000** and `is_active_qualifier=false`. The Race 62 threshold was **0.5500**. At 18:53:35 UTC none of the 124 qualifiers listed in the [race snapshot summary](qualification.json) used this hotkey. Both runs were included and backend verified. There is no indication of a submission or similarity rejection.

The operator reported submitting the previously requested [v109 archive](../../../forks/fork_4/agent_v109.py). Its local size is 894,862 bytes and SHA-256 is `bbb8f7e02119815527ae42d9dd67b5cb6de0fb73f15249f8c632a045c9643437`. [Build record](../../../forks/fork_4/agent_v109.json) · freeze `560d4235c37f71de4eaeb85690ae2f1eea24e9f4`. The public status identifies the account and version. The code was hidden and no remote source digest was available to verify the upload independently.

## Comparison with [kite v2](../fork4-v83-ridge-hot2-2026-12-21/README.md)

| Qualification | Runs | Passed | Orders sent | Orders passed | Declines | Declines passed | Server score |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v83 · kite v2 | 23/30 and 24/30 | 47/60 | 48 | 43 | 12 | 4 | 0.7834 |
| v109 · kite v3 | 3/30 and 3/30 | 6/60 | 0 | 0 | 60 | 6 | 0.1000 |

The 30 distinct task IDs and exact goal strings agree in all four runs. Each uses suite 160, ORO-Bench catalog `w-2385fe7c5e6d`, contract 8 and runtime 4.0.0. Eighteen tasks went from two passes to zero, seven from one to zero, one from zero to two, two stayed at two and two stayed at zero. These are separate evaluations. Model decisions, user replies and validators can vary. The two v3 runs recorded 5/386 and 0/377 inference failures respectively. Both scored 0.1000.

All 54 v3 failures were `request_not_met`. Of 53 writes, 52 episodes ended with `put_quantity → trolley_contents → decline`. In all 52, the added article and quantity matched the acknowledgement and the only viewed line. Line price times quantity equaled the returned grand total using decimal arithmetic. **50 of these 52 failed and two passed.** Of the 50 failures, 48 concerned tasks where v2 placed a successful order at least once. This comparison does not establish that the specific v3 selections satisfied the customer. Four further failures had a different ending, including three without a cart write.

[Episode table](episodes.csv) contains one row per public result, including tool order and the matching tests for that three-call ending. Blank match fields mean the ending was absent. `v83_order_passes` counts successful v2 orders on the same task across two runs. The table excludes customer text and product contents. The same compact acknowledgement and view field sets occurred on both versions. The evidence supports a change in the agent's handling of these fields.

## Reproduced checkout failure

1. [CartLines.edit_plan](../../../forks/fork_4/agent_v109.py#L10407) projects changes from the row ID key, `sku` or `item_id` and `qty`, `quantity` or `delta`. With an empty cart and `article/count_needed/verb_type=plus`, the tested line is skipped. The projection is empty.
2. [Runtime.act](../../../forks/fork_4/agent_v109.py#L2085) sets `edit_pending` before the write. A compact `{id,qty}` reply carries neither an explicit success flag nor a recognized basket. The review remains open, `unclear` becomes true, payable and consent are cleared.
3. [CartLines.confirmed_view and basket_effect](../../../forks/fork_4/agent_v109.py#L10512) require a nonempty projection and a strict complete view with explicit success, currency, total and a recognized collection with SKU rows. The returned `grand_total_cost/lines_lines` with `id/name/price/qty` cannot satisfy this check. While review is open the normal basket parser is bypassed.
4. [Loom.turns](../../../forks/fork_4/agent_v109.py#L13047) can make one immediate view call and then breaks if review persists. [Runtime.act](../../../forks/fork_4/agent_v109.py#L1992) blocks a direct order attempt with `cart outcome unresolved`. [Ending.finish](../../../forks/fork_4/agent_v109.py#L12498) declines when review is still open.

[Offline check](replay.md) · [56 results](probe.json). An isolated one-item cart with mock transport and the observed field shapes sent a checkout in v83 and v102. In v103 and v104 the view supplied a line and total but the pending flag blocked checkout. In v105, v109 and the disposable [v110 JNLP trial](../../../forks/fork_4/analysis/v110-plan/README.md) the projection was empty, review remained open and the finish path declined. These tests exercise the local cart control path. They do not reconstruct remote internal state, verify customer fit or measure a future score.

With the compact acknowledgement held constant, v109 recovered only when **both** the write projection and the view used recognized fields. Normalizing either one alone failed. A synthetic explicit success on the acknowledgement also changed the result. It is a diagnostic control only. A pending view and a changed quantity still blocked checkout.

## Decision after qualification

**Reopen v110 before implementing JNLP unchanged.** Give the following checks release priority over additional selection or prompt tuning.

- Bind edit arguments from tool schema, operation semantics and the selected catalog row. Distinguish absolute counts, additions and removals. Preserve the pre-edit cart and expected post-edit quantities for every line. Reject conflicting bindings.
- Treat a compact response as evidence for one operation. Reconcile against a fresh view from the same attempt. Check identity, quantities, options, unit prices, currency evidence, total and completeness. Keep uncertain, stale, replayed and disputed outcomes blocked. Never synthesize success or resubmit an ambiguous edit.
- After reconciliation, check customer authorization, current offer, budget and constraints independently. A matching cart alone cannot permit payment. Retain the two passing post-edit declines as negative controls. Test multiple store schemas, changed keys, extra lines, missing fields, cancellations and valid one- and multi-item orders through the full turn loop.
- Inspect the other four failures separately. Measure correct purchases and correct refusals independently on fresh tasks. The 52 matching carts do not determine the number of recoverable purchases.

## Public evidence

[Version status](https://api.oroagents.com/v1/public/agent-versions/06b2ac59-f6c3-72b4-8000-a8501b021996/status) · [v3 runs](https://api.oroagents.com/v1/public/agent-versions/06b2ac59-f6c3-72b4-8000-a8501b021996/runs) · [v3 problems](https://api.oroagents.com/v1/public/agent-versions/06b2ac59-f6c3-72b4-8000-a8501b021996/problems?phase=QUALIFYING) · [v2 problems](https://api.oroagents.com/v1/public/agent-versions/06b296a7-bc62-7945-8000-11cf566ad291/problems?phase=QUALIFYING) · [Example episode](https://api.oroagents.com/v1/public/episode-results/c97f4d84-0df8-4954-894d-a91ee31e1f76/feedback)

Join qualifying runs by `eval_run_id`, then retrieve each `episode_result_id` from the feedback endpoint above. Compare item IDs, steps and rewards with the run records. Flatten calls in interaction order. The [summary](qualification.json) records the race snapshot, each included run and task-level pairs. Its goal digest hashes the UTF-8 bytes of the ID-to-goal mapping serialized with Python `json.dumps(goals,sort_keys=True,separators=(',',':'))`.
