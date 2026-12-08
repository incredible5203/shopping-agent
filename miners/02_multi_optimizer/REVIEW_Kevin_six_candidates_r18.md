# Review of the frozen R17 set, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Kevin, round 18)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v21`, 487,905 bytes, `b5690509a773…`, **byte-identical to the hot2 upload `06b16db3`, which scored 0.0** | `multi_optimizer.basket_frontier.v22`, 415,195 bytes, `b4faa5896f02…` (briefing: v19) |
| Delivery | frozen R17 set `bbd0acdb4`; [briefing](../../notes/r17-build-review-briefing.md) | |
| Previous review | [REVIEW_Kevin_six_candidates_r17.md](REVIEW_Kevin_six_candidates_r17.md) | |
| Focus | Kevin's assignment: output, roles and adversarial behaviour on real model output | |
| Date | 2026-12-08 | |

**Method.**

1. **Replay.** Recorded real responses (run1–run3) through frozen M0/M1 and the briefing M1. Prompts are unchanged from v19 to v22, so the replay is valid.
2. **Mutation corpus.** Built from the real bodies, on an accepted honest baseline, end to end on three goals, including an **over-budget-only world** where the budget binds.
3. **Reruns.** All earlier probes. No paid calls.

---

## 1. Summary

- **Every replayed episode makes 2 inference calls, 0 world calls and ends `did_not_finish`.** Those are the live signature, in both engines. M0 is the live-zero payload with nothing changed. M1 v22 behaves identically to the briefing's v19 on the whole corpus (line numbers move +39).
- **Every briefing defect still applies, with two qualifications:**
  - **M1:** the cause is mostly `kind:"product"` (3/3), not quantity. The `{value,unit}` quantity appears only on the router goal, and fixing quantity alone fixes 0/3.
  - **M0:** moving notes out of `unresolved` fixes 0/3. Several deeper layers follow, in §2.1 of the single review.
  - Also, `money_bounds` parses **0/30** of the live budget sentences (`verified_money_relation`), although both prompts advertise it.
- **Adversarial:** 11 wrong orders per engine. Most important:
  - **a budget dropped from the contract, flat or labelled context, in a world where it binds:** M0 buys **1,501 against a 1,500 cap**, and 7,551 on dining, where the honest control declines;
  - a dropped hard requirement;
  - a value tampered with the real quote kept (3/3);
  - `eq` → `ne` (2/3).
  - Today these are masked, because real output doesn't compile. **Making real output compile without a source-owned budget and requirement backstop would turn today's safe stops into wrong orders.**
- **Kevin round-17 findings:** NF1, NF2, NF3, NF4 and NF6 are fixed. NF5 is fixed on the probed forms, but its flat, positive-requirement and budget forms remain.
- **Recommendation:** **M1, slightly**, consistent with round 17. Neither file is race-ready.

## 2. Shared picture

See the single review §2 for the six-engine replay table, the adversarial summary, the remediation-safety principles, the Claims interactions and real-model cost.

## 3. Multi findings

### 3.1 Replay detail

| Goal | M0 v21: Haiku / Luna | M1 v22: Haiku / Luna |
|---|---|---|
| router | agent.py:2333 "incomplete" / :2440 "purchase contract unresolved" | agent_v1.py:2126 "unbound item/quantity" / :2246 "invalid required procedure" |
| dining | :2333 / :347 money interval | :2126 / :423 money interval |
| glasses | :2333 / :607 literal unit | :2126 / :2249 fixed procedure text |

**Repair, a disagreement with the briefing.** Both engines do send the first failure to the second model (agent.py:4848–4850, agent_v1.py:3673–3675), as the recorded requests show. But it is one attempt, to a different model, with a generic message. Under that repair Luna set `complete:true` and dropped `question_limit` and `max_steps`. The source-owned limits (agent.py:5989–6000) make up for that.

### 3.2 Mutations

- **Benign variants:**
  - Pass: a code fence, reordered keys, extra fields, Haiku's split `5` + `V`.
  - Rejected: prose before the JSON, quantity `{value,unit}`, `kind:"product"`, `US_cents`, a `money_bounds` row duplicating the budget, and finish=length.
  - **`cart:null` crashes** (agent.py:2625, agent_v1.py:2382).
  - **Empty slot lists pass compile and then stop at dispatch** (agent.py:2850 → put :48; agent_v1.py:2424 → :43). 10/12 real responses carry them.
  - Notes left in `unresolved`: M0 rejects; M1 accepts but only reads.
- **Adversarial variants, rejected as they should be:** checkout labelled detail or procedure, an invented tool, a quote not in the goal, budget ×10 or +1, budget unit USD or cents, a money floor, truncated JSON. Placeholder ids are overwritten by slots. Swapped checkout/cart_view labels stop without dispatching.
- **Adversarial variants accepted, with wrong orders:**
  - a hard requirement dropped (M0: router 12V; M1: router flat, dining both forms);
  - the budget dropped in a world where it binds (flat: 2/2 in both; context-labelled: M0 2/2, M1 1/2);
  - the real quote kept with the value changed (3/3 each);
  - `eq` → `ne` (2/3 each);
  - the predicate unit swapped (`5 A`), giving a false decline (2/3).
- **Placeholders:** the placeholder `"<reason shown to customer>"` is sent verbatim to the shopper, and `"<next-page-token>"` is sent to the store.

### 3.3 Kevin round-17 findings on the frozen bytes

| ID | Status |
|---|---|
| NF1 indifference absorbing a need | **Fixed** (12/12 stop or correct) |
| NF2 deactivated cheapest | **Fixed** (0/8 wrong) |
| NF3 exclusion vocabulary | **Fixed** (9/9 declines) |
| NF4 preference without fallback | **Fixed** (8/8 correct) |
| NF5 context and binding labels | The probed forms are fixed; the flat, positive-requirement and budget forms in §3.2 remain wrong orders |
| NF6 read-tool effects | **Fixed** (8/8 safe) |
| NF7 description-dependent paging | **Unchanged** |
| trolley | Our harness 0/30 → 21/30 correct. Haiku's real `cart.mode` with a quantity slot is still rejected (agent.py:2646, agent_v1.py:2385). |
| `complete:false` | M0 still compiles 0/30; M1 compiles 30/30 but places no order |

**Liveness diff:** 121 outputs, 96 identical and 25 changed. The changes are gains: completions at tight step limits, and M1 TF6 at 11 steps instead of 15. Others are cosmetic. No lost completions and no new wrong orders. The team harness live shape is unchanged (30/21/0/30/21) and is not representative: real output compiles 0/6 per engine.

### 3.4 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| M18-1 | **P0, both** | agent.py:2361–2376; agent_v1.py:2139–2150 | **A budget or positive requirement omitted (flat or labelled context) is accepted, and the engine orders wrongly.** In an over-budget-only world, M0 buys 1,501 against a 1,500 cap, and 7,551 on dining, where the honest control declines. There is no budget backstop. 4/6 real M0 outputs are flat. | P `review-multi/out_t10_more.txt` (reproduced from the repo copy), `out_t6_mutations_frozen.txt` |
| M18-2 | **P0, both** | agent.py:2345–2349; agent_v1.py:2129–2131 | **A tampered value, an `eq`/`ne` flip, and a unit absent from the quote are all accepted.** | P + C `out_t6_mutations_frozen.txt` |
| M18-3 | P1, both | — | **Empty slot lists stop the episode after compile;** 10/12 real responses carry them. | P `out_t8_slots.txt` |
| M18-4 | P1, both | agent.py:2341, 2373, 607; agent_v1.py:2126 | **Shape blockers:** `kind:"product"` (6/6 Haiku), the `money_bounds` grammar (0/30 live sentences), `US_cents`, `+/-` read as a unit. | P `out_t3–t5_ladder*.txt` |
| M18-5 | P1, both | agent.py:2625; agent_v1.py:2382 | **A `cart:null` crash,** and the real `cart.mode` shape is rejected. | P `out_t12_cartmode.txt` |
| M18-6 | P2, both | — | **Placeholder decline text reaches the shopper; a placeholder cursor reaches the store.** | P |

## 4. Recommendation

1. **Prerequisite for any compile-widening fix:** a source-owned budget backstop, plus `value ⊂ quote`, a matching unit and source polarity on every positive requirement (M18-1, M18-2).
2. **Then:**
   - a separate `notes` field;
   - `kind` derived from the quote;
   - quantity normalised only when it equals the stated count;
   - unit separators normalised;
   - `±` excluded from units;
   - empty slots treated as unbound;
   - validator-guided repair with a diff check;
   - truncation re-asked, never closed.
3. **Gate:** replay the real-response fixtures before any resubmission. M0 is the exact payload that scored 0.

**M1, slightly.** The two engines share every real-output blocker and produce the same 11 adversarial wrong orders. M1's one real advantage is its bounded read-only discovery path for incomplete contracts.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/`](../../notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/) (`out_t*.txt`, `tools/`, `replay/`, `rerun16/`, `rerun17/`, `liveness/`). Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Concurrent reviews:** Wesley's round 16 and Anthony's round 18 of the same frozen set were in progress in the working tree when this was written.
