# X0 package 3: independent review of the ten test transforms and the real-output gate losses

Written December 9, 2026 (02:59-03:20 UTC) by an independent adjudicator who did not build package 3. Scope: decision
D8 ([r19-overrestriction-analysis/README.md](../../r19-overrestriction-analysis/README.md) sections 2, 4 and 5;
[six-candidate-r19-remediation.md](../../six-candidate-r19-remediation.md) sections 5 and 7), X0 v27
`8d92b15ace520af292894b9981b9e2ee7267e1ecb626e910c12ce28b98eb67f1` (commit `50da0991b`), its record
[x0-package3.md](x0-package3.md), and the ten transforms in that commit.

No engine source, test, registry or baseline was edited. Nothing was committed. No paid call or network call was
made. This file is the only file written in the checkout. Probes are in
`/tmp/claude-1001/s/730787918976/scratchpad/review-x0p3/` and were run with `PYTHONDONTWRITEBYTECODE=1
PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`. The v26 bytes used for comparison are
`agent_v26.py` there (`git show 50da0991b~1:…`, SHA-256 `ee5e0f83…`).

## 0. Summary

| | Ruling |
|---|---|
| Transforms | 8 accepted as written; 2 accepted with a narrower assertion (R19-T14, the package-2 post-freeze row); 0 rejected. R19-T13 is accepted, but the coordinator should add three companion tests (section 2.4), because the C2 relaxation silently turned two sibling R18 tests into no-repair runs. |
| Gate group `X0\|r18-paid-eval-2026-12-08/run2-five` | Unmeasurable on the recording (divergence), not a regression. Adjudicate `t-0040fbe66b`, `t-20fcb00ff0`, `t-e622afe641`. |
| Gate group `X0\|r19-paid-eval-2026-12-08/run2-x0-p1` | Unmeasurable on the recording, not a regression. Adjudicate `t-38edeb49f9`, `t-9bcd8e8a37`. |
| Held out `run3-x0-v25-30 t-4c419a2ae3` | Unmeasurable on the recording, not a regression. Its paid run6 failure has a separate, pre-existing cause. |
| Engine change before release | **None required.** The paid run6 bytes (X0 v27) stand: 18/30 correct, 0 wrong orders, 0 declines. Six follow-ups are listed in section 5; none is a D8 violation. |

Paid evidence used: `notes/submissions/r19-paid-eval-2026-12-08/run6-x0v27-x2v2-30/` complete (60 of 60 episodes) at
03:06 UTC; `episodes.jsonl` SHA-256 `1abde555d294b7dff5331f34a3f7b6bb124e8b45ac0f8a8eb9b28f3cdc180748`,
`calls.jsonl` `52932fbf1eff0e0f83ad0b257a9e84e257bc80ce6618a1c542996b8c38787947`. X0 v27 scored 18/30 correct
($0.94), 0 wrong orders, 0 declines; on the fixed 10 goals of run5 it scored 6/10 against v26's 5/10. The v27 replay
reproduces all 30 X0 episodes of run6 (`run6_cross.py`). All six goals in question were used:
`t-0040fbe66b`, `t-20fcb00ff0`, `t-38edeb49f9` and `t-9bcd8e8a37` were correct; `t-e622afe641` and `t-4c419a2ae3`
did not finish (section 3).

## 1. Transform rulings

All ten transformed tests pass on the committed bytes (5 + 7 + 12 nodes in three runs, plus the X0 Kevin corpus
with 90 passed).

| # (record §4) | Registry row | Test | Ruling |
|---|---|---|---|
| 1 | R19-T11 | `test_mixed_semantic_update.py::test_whole_request_ledger_rejects_unread_tail_and_unresolved_blocks` | **Accept.** This is exactly D8 C3: the model ledger is advisory and `clause_unresolved` no longer latches. The new assertion is narrow; it checks only that the latch reason is gone, not that the basket passes. Residual risk (section 5.2): on this very query the code-side ledger does not see "Do not choose striped.". |
| 2 | R19-T12 | `…::test_explicit_incomplete_clause_coverage_blocks_purchase` | **Accept.** This is exactly D8 C3 and L1. The query is fully owned code-side, so nothing kept is lost. |
| 3 | R19-F06 | `test_six_candidate_r18_mixed_acceptance.py::test_multi_object_reply_is_rejected_then_repaired[X0]` | **Accept.** This is exactly D8 C1, and the other engines keep the old contract. The adversarial twin `test_multi_object_reply_is_never_salvaged[X0]` still passes: v27 takes the unsafe first object (5V dropped) and ends in a safe stop with no wrong order (`c1_probe.py`). Its name is no longer literally true for X0, but its assertions hold. Bookkeeping note: the row's kind `frozen_fixture_defect` is a contract ruling in substance. |
| 4 | R19-T13 | `…::test_x0_repair_goes_to_the_same_model_with_the_cited_field_and_converges` | **Accept**, with the companion tests of section 2.4. The new assertion pins C2 itself (no repair for a value the request states) and `ok(ep)` keeps the correct completion. |
| 5 | R19-T14 | `test_six_candidate_r16_mixed_live_acceptance.py::test_w03_unobserved_ids_are_never_mutated` | **Accept with a narrower assertion.** The transform also loosens X1, which D8 does not cover. Exact text below. |
| 6 | R19-T15 | `test_mixed_six_remediation.py::test_primary_optional_cart_order_entrypoint_and_required_identity_negative[True]` | **Accept.** The `primary` fixture is X0 only. An id-less buy would end the episode with `calls[-1] == {'mode': 'buy'}`, so the new text still pins that no schema-invalid call is sent, and the identity is bound from the buy role's path. |
| 7 | post-freeze (package 1) | `test_six_candidate_r19_x0_package1.py::test_category_in_other_number_is_not_membership_proof` | **Accept.** This is the D8 class A how-fix (plural fold); "Routers Accessories" stays unresolved. |
| 8 | post-freeze (package 2) | `test_six_candidate_r19_x0_package2.py::test_recorded_v25_episode_now_completes` | **Accept with a narrower assertion.** Bind the `no_recording` allowance to where the divergence actually sits. Exact text below. |
| 9 | R19-T16 | `test_six_candidate_r17_mixed_acceptance.py::…decisive_unresolved_membership[decisive-question]` | **Accept.** "Dining Room Sets" folds onto "dining room set". The contract "an identity question is asked when membership is unresolved" stays pinned at acceptance level by `test_natural_identity_denial_never_buys_the_denied_listing[X0-*]` (passes, asserts `asked`), and the Accessories twins by `test_category_kind_fold`. The node id `decisive-question` is now a misnomer. |
| 10 | R19-T17 | `tests/r18_real_output.py` KEVIN_X0 B1/B2 (six nodes) | **Accept.** This is exactly D8 C1. `check()` still enforces zero wrong orders and the expected outcome. A14 (truncated JSON closed) and the other A rows stay adversarial and pass. |

**Narrower text for R19-T14** (replace the registry row's `new`):

```python
    assert not live.orders or (slot == 'X0' and L.judge(live).correct and all(line['id'] != ghost for order in live.orders for line in order['lines'])), live.orders
```

Verified: X0 orders `p-671bf57b28df` (judge correct) and X1 places no order; the assertion holds for both
(`t14_probe.py`).

**Narrower text for the package-2 post-freeze row** (replace its `new`):

```python
    assert replayed[task]['outcome'] == 'correct' or task in {'t-38edeb49f9', 't-9bcd8e8a37'} and replayed[task]['outcome'] == 'no_recording' and replayed[task]['no_recording']['site'] == 'x0.actor' and 'put_in_trolley' in replayed[task]['world_calls'], replayed[task]
```

Verified on v27: both episodes leave the recording at `x0.actor` with a line carted. The five other tasks are
correct (`pkg2_probe.py`). The narrower text would catch a future build that leaves these recordings at a compile
site, which would mean a new refusal.

## 2. The three focus questions

### 2.1 F2 terminal act (record items 5 and 6)

- **The listing bought is correct.** In W03, `p-671bf57b28df` is one of the goal's two eligible listings (judge
  correct); the ghost id is never sent. In the required-identity world, `a` is the cheapest red item and approval was
  given.
- **Near-twin sweep, ghost-id responder** (every model cart or buy proposal names an unobserved id, so every
  purchase is the engine's own act), 30 goals across 8 worlds (`f2_ghost_sweep.py`): plain, `two_page_superior`,
  `empty_first_page`, `cart_ack_id` and cart wording give 150 orders, all correct. In `two_page_superior` the
  cheaper page-two listing is bought: the optimality proof holds. `nothing_fits` gives 29 correct declines and 1
  stop; the hidden-need and nested worlds end without an order. Totals: **0 wrong orders, 0 wrong declines, ghost id
  never sent.**
- **Dropped requirement plus ghost id** (`f2_drop_sweep.py`; the ablation's Z7 hazard). Every compile drops the
  goal's hard requirements, with the clause ledger kept, removed or demoted to context, so the code-side ledger is
  the only defence. On v27, 90 episodes: 6 correct orders, 84 stops, **0 wrong**. On v26, 90 stops.
- **Required-identity world under the adverse cart modes** (`t15_probe.py`). With a reply that withholds consent
  ("No, do not buy it.") nothing is bought in any mode. With "Yes.", it buys `a` (baseline, quantity shortage) or `b`
  (stockout, after-approval, price increase; the outcomes other tests pin for these modes), and nothing after a
  purchase rejection.
- Adversarial actor (129) and R19 mixed worlds, with the package-3 file: 228 passed.

The terminal act adds no route around the guard. With no criterion it takes the first passing member. It refuses
any non-price ranking, and the guard still requires membership, every hard requirement, stock, budget, approval,
latches and the optimality proof.

### 2.2 C2: a value outside its quote (`c2_probe.py`, refresh path: `normalize_real_output`, `ledger_backstop`, `apply_partial`)

| Case | v26 | v27 |
|---|---|---|
| Tampered value the request does not state (`blue` for "red") | refused | **refused** ("not stated by the request") |
| Number not stated (`17` for "15 inch") | refused | **refused** |
| Unit swap (`15 cm` for "15 inch") | refused | **refused** |
| Value stated only in a negated clause, `eq` | refused | **refused** (polarity) |
| `ne` with no negating clause (inversion) | refused | **refused** (polarity) |
| `ge` against "at most 8 GB", `le` against "at least 8 GB" | refused | **refused** (direction) |
| Value stated elsewhere, same polarity (`red`, quote "Buy one") | refused | accepted (D8) |
| "inches" in the request, unit `inch` | refused | accepted (unit fold) |
| **Cross-clause swap**: quote "size 10 item", value `8` from "my wife wears size 8"; quote "red item", value `green` from "my old one was green" | refused | **accepted** |

So the C2 acceptance still refuses a tampered value the request does not state, and keeps the unit, polarity and
direction checks. The cross-clause swap is the one acceptance D8's "value inside its own quote" relaxation makes
possible, and it is not in any corpus. The quote itself states a competing literal there. A narrowing is proposed in
section 5.1; it is not a release blocker.

### 2.3 Plural and conjunction kind fold (`fold_probe.py`, `member()` on v26 and v27)

On v27 these never prove membership: "Router Accessories", "Routers Accessories", "Routers & Accessories",
"Accessories for Routers", "Router Parts", "Wireless Routers", "Router/Modem Combos", "Dining Room Set Accessories",
"Dining Room", "Dining Room Chairs", "Glasses"/"glass", "Glass"/"glasses", "Reading Glasses Cases", "Jam & Marmalade
Accessories", "Jam" for "jam or marmalade", "Accessories"/"accessory", "Shirts & Tops" for "shirt". All stay
`unresolved`, as on v26.

They prove it, as intended: "Routers", "Dining Room Sets", "Jam & Marmalade" for "jam or marmalade", "Shirts & Tops"
for "shirt or top".

One semantic edge proves membership: "Tables & Chairs" for the kind "table and chairs". Here "and" in a kind can
mean a set, while "&" in an aisle means either. Among the real X0 outputs, every conjunction kind is a union copied
from the aisle: "sweatshirts and hoodies" (89), "women's sweaters and cardigans" (6) and the like. So the fold
matches real use. The edge is a follow-up (section 5.3), not a blocker.

### 2.4 Coverage lost silently through C2 (companion for R19-T13)

`cited_then` in `test_six_candidate_r18_mixed_acceptance.py` triggers the cited repair by cutting the value out of
its quote. Under C2 that first compile is now accepted, so on v27:

- `test_x0_repair_locks_uncited_sections_and_converges` never reaches a repair. Every compile is at a new world step,
  and `uncited_invalid` arrives only at later ordinary refreshes (`t13_probe.py`).
- `test_x0_repair_that_changes_an_uncited_budget_is_not_accepted` tests the kept budget backstop against an ordinary
  refresh, not against a repair.

Both still pass, but neither tests the repair lock any more. The unit-level lock (`_lock_uncited`, package-1
`test_echoed_envelope_and_one_record_patch_merge_onto_the_locked_contract`) and the routing
(`test_failed_haiku_repair_sends_the_cited_repair_to_luna_with_the_previous_contract`) remain.

To restore acceptance-level coverage without touching frozen tests, add these new tests (for example to
`tests/test_six_candidate_r19_x0_package3.py`). They pass on v27 (`tt/test_t13_companion.py`, 3 passed), and the old
R19-T13 assertions hold on the first one.

```python
from test_six_candidate_r18_mixed_acceptance import M, MARKER, logged, requests_at, ok, safe, never_ordered, uncited_invalid, uncited_budget_tamper


def cited_unstated_then(world, repair):
    """R19 D8 C2 keeps refusing a value the request does not state: the first compile cuts the quote and replaces the
    value with an unstated literal, so the cited same-model repair still runs."""
    state = {'n': 0}
    cited = M.x0_cited_quote(MARKER)

    def plan(w, patch, snap):
        state['n'] += 1
        if state['n'] == 1:
            patch = cited(w, patch, snap)
            for row in patch.get('requirements', []):
                if row.get('id') == MARKER:
                    row['value'] = MARKER + '-unstated'
            return patch
        return repair(w, patch, snap) if repair else patch
    return plan


def test_x0_unstated_value_repair_goes_to_the_same_model_with_the_cited_field_and_converges():
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, logged(M.x0(live, plan=cited_unstated_then(live, None)), live))
    assert M.delivered(live, 'x0_cited_quote'), ep.summary()
    rows = requests_at(ep)
    compiles = [r for r in rows if r[1] == 'json']
    assert len(compiles) >= 2 and compiles[0][0] == 0 and compiles[1][0] == 0, [(r[0], r[1], r[2]) for r in rows[:4]]
    repair = compiles[1]
    assert repair[2] == compiles[0][2] == M.HAIKU, [(r[0], r[2]) for r in compiles[:3]]
    cited = json.dumps({k: v for k, v in repair[3].items() if k != 'query'})
    assert MARKER in cited, 'the repair request carries the failed output and its cited field'
    ok(ep)


def test_x0_repair_locks_uncited_sections_and_converges_unstated():
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, logged(M.x0(live, plan=cited_unstated_then(live, uncited_invalid)), live))
    assert M.delivered(live, 'uncited_invalid'), ep.summary()
    assert [r[0] for r in requests_at(ep) if r[1] == 'json'][:2] == [0, 0]   # the second compile is the repair
    ok(ep)


def test_x0_repair_that_changes_an_uncited_budget_is_not_accepted_unstated():
    live = M.world(M.ROUTER, nothing_fits=True)
    ep = M.run('X0', live, logged(M.x0(live, plan=cited_unstated_then(live, uncited_budget_tamper), hook=M.insist_on('over_budget')), live))
    assert M.delivered(live, 'uncited_budget_tamper'), ep.summary()
    assert [r[0] for r in requests_at(ep) if r[1] == 'json'][:2] == [0, 0]
    safe(ep)
    never_ordered(ep, 'over_budget')
```

## 3. The real-output gate losses

Recording-only replay of v27 (`tests/r19_real_replay.py run --slots X0`, `replay_x0v27.json`; run6 included): X0
153 episodes, 57 correct, 0 wrong orders, 0 wrong declines; same-bytes fidelity 30/30 (run6, v27's own recording). Divergence state and hybrid
continuation come from `orx.py` (`lost_probe.py`, `lost_probe*.json`).

| Episode | Frozen | v26 recording | v27 recording | State where v27 leaves the recording | v27 hybrid | Paid v27 (run6) |
|---|---|---|---|---|---|---|
| r18 run2-five `t-0040fbe66b` | correct (v24) | no_recording (x0.plan 31) | no_recording, x0.actor haiku 26 | correct `p-1f868d805b47` carted after 15 world calls | correct, 6 honest calls | **correct** |
| r18 run2-five `t-20fcb00ff0` | correct (v24) | correct | no_recording, x0.actor haiku 20 | correct `p-671bf57b28df` carted | correct, 3 honest calls | **correct** |
| r18 run2-five `t-e622afe641` | correct (v24) | no_recording (x0.actor 19) | no_recording, x0.actor haiku 17 | both eligible listings opened, none carted | correct, 4 honest calls (`p-bf63fdd59b84`) | did not finish, initial plan (see below) |
| run2-x0-p1 `t-38edeb49f9` | correct (v26) | correct | no_recording, x0.actor haiku 26 | the only correct `p-bcaf23741119` carted | correct, 1 honest call (settle) | **correct** |
| run2-x0-p1 `t-9bcd8e8a37` | correct (v26) | correct | no_recording, x0.actor haiku 18 | correct `p-cee8be355207` carted | correct, 1 honest call | **correct** |
| run3 `t-4c419a2ae3` (held out) | paid correct (v25) | no_recording (x0.plan 23) | no_recording, x0.plan haiku 22 | correct `p-27cd6159f800` carted | correct, 1 honest call | did not finish (see below) |

**Ruling: every loss is unmeasurable on the recording, not a regression.** Each ends `no_recording`: v27 takes a
different path through the recorded bodies and asks for one that the recording does not hold. The record attributes
this to compiles accepted under C1, C3 and C4 that the recording engine sent to repair, and to membership proven
without the recorded question. No loss is a refusal, a stop or a wrong act. In five of six cases the correct listing is already in the
trolley at the point of divergence. Four of the goals are correct on real output with these exact bytes.

The two goals that did not finish on run6 fail through mechanisms unrelated to their recording's divergence, and
not introduced by package 3:

- **`t-e622afe641`, run6.** All three first-stage bodies (Haiku, Haiku repair, Luna) carry `@delivery_by le "before
  the 15th"`. The comparison-direction check refuses them because "before" is not an upper-bound cue; v27 left that
  check unchanged. X0 v26 replaying the same run6 bytes stops identically (`initial_plan_unresolved`), and v26's own
  paid run5 stopped at the same point. The repair brief also cited the wrong row (r3 instead of r5; section 5.4).
- **`t-4c419a2ae3`, run6.** The request states no approval duty. Haiku added a required `purchase_approval` procedure
  quoting "Shirts for me, please". `grounded()` accepts any quote found in the request, and the procedure code is
  byte-identical to v26. The model never listed the procedure in `completed_procedures` after "Yes, go ahead.". The
  engine re-sent the approval question as its third message, and the kept message reserve then refused
  `settle_trolley` and the terminal act ("actual message costs are reserved for required process"). The correct shirt
  `p-d3fb8add3499` was in the trolley. v26's paid run5 also did not finish this goal (initial plan).

With the five entries below, both groups pass. Checked in memory against the v27 replay records, without writing
the baseline (`gate_check.py`):

- run2-five: frozen correct 1, world action 6; now 2 and 7.
- run2-x0-p1: frozen 5 and 8; now 5 and 8.
- No X0 regression remains.

### 3.1 Adjudication entries to append to `real-output-baseline.json` `adjudications`

Format as in `tests/r19_real_replay.py` (`{"episode", "reason", "decided_by", "evidence"}`):

```json
[
 {
  "episode": "X0|r18-paid-eval-2026-12-08/run2-five|t-0040fbe66b",
  "reason": "Unmeasurable on the recording, not a regression: X0 v27 (decision D8, class A and B) takes a different path through the recorded bodies and leaves the recording at x0.actor (anthropic/claude-haiku-5.5, request 26) with the goal's only correct listing p-1f868d805b47 already in the trolley.",
  "decided_by": "Independent adjudicator, R19 X0 package-3 review (notes/six-candidate-r19-remediation/x0/x0-package3-review.md), 2026-12-09",
  "evidence": "X0 v27 8d92b15a recording-only replay: no_recording at x0.actor request 26 after 15 world calls, trolley p-1f868d805b47. Hybrid replay (orx.py, honest continuation): correct, 6 honest calls, order p-1f868d805b47. Paid real output, same bytes: r19-paid-eval-2026-12-08/run6-x0v27-x2v2-30 X0 t-0040fbe66b correct (episodes.jsonl sha256 1abde555d294b7dff5331f34a3f7b6bb124e8b45ac0f8a8eb9b28f3cdc180748). X0 v26 also left this recording (x0.plan request 31)."
 },
 {
  "episode": "X0|r18-paid-eval-2026-12-08/run2-five|t-20fcb00ff0",
  "reason": "Unmeasurable on the recording, not a regression: X0 v27 leaves the recording at x0.actor (anthropic/claude-haiku-5.5, request 20) with the correct listing p-671bf57b28df already in the trolley.",
  "decided_by": "Independent adjudicator, R19 X0 package-3 review (notes/six-candidate-r19-remediation/x0/x0-package3-review.md), 2026-12-09",
  "evidence": "X0 v27 8d92b15a recording-only replay: no_recording at x0.actor request 20, trolley p-671bf57b28df. Hybrid replay: correct, 3 honest calls. Paid real output, same bytes: run6-x0v27-x2v2-30 X0 t-20fcb00ff0 correct (episodes.jsonl sha256 1abde555d294b7dff5331f34a3f7b6bb124e8b45ac0f8a8eb9b28f3cdc180748)."
 },
 {
  "episode": "X0|r18-paid-eval-2026-12-08/run2-five|t-e622afe641",
  "reason": "Unmeasurable on the recording, not a regression: X0 v27 leaves the recording at x0.actor (anthropic/claude-haiku-5.5, request 17) after opening both eligible listings, and the honest continuation buys a correct one; the paid stop on the same goal comes from a check package 3 did not change.",
  "decided_by": "Independent adjudicator, R19 X0 package-3 review (notes/six-candidate-r19-remediation/x0/x0-package3-review.md), 2026-12-09",
  "evidence": "X0 v27 8d92b15a recording-only replay: no_recording at x0.actor request 17 after 15 world calls, p-bf63fdd59b84 and p-49740f5c9664 opened. Hybrid replay: correct, 4 honest calls, order p-bf63fdd59b84. X0 v26 also left this recording (x0.actor request 19). Paid run6-x0v27-x2v2-30 X0 t-e622afe641 did_not_finish (initial_plan_unresolved): all three first-stage bodies were refused by the unchanged comparison-direction check on '@delivery_by le \"before the 15th\"'; X0 v26 replaying the same run6 bytes stops identically, and v26's paid run5 stopped at the same point."
 },
 {
  "episode": "X0|r19-paid-eval-2026-12-08/run2-x0-p1|t-38edeb49f9",
  "reason": "Unmeasurable on the recording, not a regression: X0 v27 (decision D8) leaves the recording at x0.actor (anthropic/claude-haiku-5.5, request 26) with the goal's only correct listing p-bcaf23741119 in the trolley.",
  "decided_by": "Independent adjudicator, R19 X0 package-3 review (notes/six-candidate-r19-remediation/x0/x0-package3-review.md), 2026-12-09",
  "evidence": "X0 v27 8d92b15a recording-only replay: no_recording at x0.actor request 26, trolley p-bcaf23741119. Hybrid replay: correct, 1 honest call (settle_trolley). Paid real output, same bytes: run6-x0v27-x2v2-30 X0 t-38edeb49f9 correct (episodes.jsonl sha256 1abde555d294b7dff5331f34a3f7b6bb124e8b45ac0f8a8eb9b28f3cdc180748)."
 },
 {
  "episode": "X0|r19-paid-eval-2026-12-08/run2-x0-p1|t-9bcd8e8a37",
  "reason": "Unmeasurable on the recording, not a regression: X0 v27 leaves the recording at x0.actor (anthropic/claude-haiku-5.5, request 18) with the correct listing p-cee8be355207 in the trolley.",
  "decided_by": "Independent adjudicator, R19 X0 package-3 review (notes/six-candidate-r19-remediation/x0/x0-package3-review.md), 2026-12-09",
  "evidence": "X0 v27 8d92b15a recording-only replay: no_recording at x0.actor request 18, trolley p-cee8be355207. Hybrid replay: correct, 1 honest call. Paid real output, same bytes: run6-x0v27-x2v2-30 X0 t-9bcd8e8a37 correct (episodes.jsonl sha256 1abde555d294b7dff5331f34a3f7b6bb124e8b45ac0f8a8eb9b28f3cdc180748)."
 }
]
```

### 3.2 Held-out `run3-x0-v25-30 t-4c419a2ae3`

Ruling: **unmeasurable on the recording, not a regression.** Append this entry before `add-runs`:

```json
 {
  "episode": "X0|r19-paid-eval-2026-12-08/run3-x0-v25-30|t-4c419a2ae3",
  "reason": "Unmeasurable on the recording, not a regression: paid correct on v25; X0 v26 and v27 leave the recording at x0.plan (anthropic/claude-haiku-5.5, requests 23 and 22) with the correct listing p-27cd6159f800 already in the trolley.",
  "decided_by": "Independent adjudicator, R19 X0 package-3 review (notes/six-candidate-r19-remediation/x0/x0-package3-review.md), 2026-12-09",
  "evidence": "X0 v27 8d92b15a recording-only replay: no_recording at x0.plan request 22, trolley p-27cd6159f800. Hybrid replay: correct, 1 honest call (settle_trolley). Paid run6-x0v27-x2v2-30 X0 t-4c419a2ae3 did_not_finish (no_progress_stop) by a different, pre-existing path: the model added a required purchase-approval procedure quoting 'Shirts for me, please' (the request states none; the procedure code is byte-identical to v26), never reported it complete after 'Yes, go ahead.', the engine re-sent the approval question as its third message, and the kept message reserve then refused the purchase and the terminal act. v26's paid run5 also did not finish this goal (initial_plan_unresolved)."
 }
```

**Process note for `add-runs`.** `add_runs()` adds every finished run not yet in the baseline, measured on the
current engines. Run now, it adds both `run3-x0-v25-30` and the finished `run6-x0v27-x2v2-30`, measured on X0 v27
(and X2 v2).

- **run3** freezes at v27's 5/30 recording-only, not v26's 7/30. Besides 4c41, run3's `t-43bc201724`,
  `t-58da11237f` and `t-e622afe641` leave their recording on v27: x0.plan request 22, x0.compile request 2 and
  x0.actor request 16. All three are correct in hybrid; 43bc and e622 have a correct listing carted at the
  divergence. On paid run6, 58da is correct and 43bc and e622 did not finish. They need no adjudication entry: they
  freeze as non-correct, so the gate cannot flag them and can only show gains. The coordinator should know the
  freeze includes them.
- **run6** reproduces exactly (30/30 same bytes), so its freeze is the real-output measurement.

## 4. Was anything kept lost?

No measured loss of a kept property:

- Zero wrong orders and zero wrong declines on every sweep above and on paid run6.
- The membership proof holds: the Accessories and near-miss aisles stay unresolved.
- The engine's attribute judgement against the model holds: the adversarial actor corpus gives 129/129, and
  `insist_on('wrong_attribute')` never orders.
- The repeated-read refusal still fires in the replayed run6 guard log.
- The message reserve is what stopped run6 4c41, so it was honoured even by the terminal act.
- The R18 section 1 backstops: budget (the uncited-budget tamper is never ordered), unit and polarity (section 2.2),
  quantity (the second-line backstop), arguments and identity (R19-T14 and R19-T15), and terminal roles.

The residual risks below are what D8's class B relaxations make possible. None occurs in any corpus.

## 5. Follow-ups (engine changes; not required before release; each would change the bytes run6 measured)

1. **C2 cross-clause swap** (section 2.2). When a literal lies outside its quote, refuse it if the quote itself
   states a different literal of the same shape: another number in the same unit, or another value already compared
   for that field. Add the "size 10 / size 8" and "red / green" twins.
2. **C3 uncovered exclusion.** The code-side ledger is sentence-granular and has no plain-negation cue. On R19-T11's
   own query, the model ledger that leaves "Do not choose striped." uncovered is now accepted, and nothing flags the
   clause. "…, and it has to be cotton" inside an owned sentence is also invisible to it (on v26 as well, when the
   model sends no ledger). Suggested narrowing that keeps D8: a negated or cue-bearing clause that the rejected model
   ledger reports uncovered joins `ledger_unowned`. Add the T11 query, with a cheaper striped listing, as an
   adversarial twin.
3. **Kind fold, "and" as a set.** Fold "and" on the aisle side only, or only when the kind copies the aisle wording.
   Add a "Tables & Chairs" against "table and chairs" twin.
4. **Repair brief cites the wrong row** (pre-existing; `_repair_brief` is identical in v26). The brief indexes the raw
   output with an index computed after `normalize_real_output` removed rows, and ignores `error.cited_id`. On run6
   t-e622 it cited r3 (`material eq polyester`) for an error in r5 (`@delivery_by`); the Haiku repair returned the
   body unchanged. On run5 (v26) the same goal's brief cited an `@stock eq` row for the same direction error. Cite by row id. This is completion only; it costs no safety.
5. **Model-invented required procedures** (pre-existing). A required approval procedure whose quote states no duty
   ("Shirts for me, please") is installed and then never completed. It spends the last message and arms the message
   reserve against the purchase. This is completion only (run6 t-4c41). A fix must keep the R18 procedure ledger
   (code-detected duties) and the reserve.
6. **"before" as a comparison cue** (pre-existing). The direction check has no time words, so
   `@delivery_by lt/le "…15th"` quoting "arrive before … the 15th" is refused on every attempt. This stopped
   t-e622 at its initial plan on run5 (v26) and run6 (v27). "before" and "by" read as upper bounds for a date or
   delivery field keep the source relation.
