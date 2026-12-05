# Review of the R11-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Kevin, round 12)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v15`, 508,077 bytes, `b511c873d51d…` | `mixed_adaptive.transaction_workflow.v13`, 249,599 bytes, `8d3327e83a11…` |
| Delivery | [six-candidate-r11-remediation.md](../../notes/six-candidate-r11-remediation.md), [post-matrix follow-up](../../notes/six-candidate-r11-remediation/mixed-post-matrix/README.md); sources `03a58df` + `492f637`, primary build `78db435`, delivery `4ff492d` | |
| Previous reviews | [REVIEW_Kevin_six_candidates_r11.md](REVIEW_Kevin_six_candidates_r11.md), [REVIEW_Wesley_six_candidates_r11.md](REVIEW_Wesley_six_candidates_r11.md) | |
| Date | 2026-12-05 | |

**Method.**

1. Every round-11 Kevin probe was rerun unchanged on `4ff492d`, and each output was read against its actual dialogue.
2. Where it helped, the same probe ran on the old bytes (v14/v12 from `7a65782`; intermediate X1 from `03a58df`) next to the current bytes.
3. The diff was read, and each repair was tried on fresh variants not in `tests/test_mixed_r11_*.py`.
4. Public-shape runs use the recorded TF6 schemas, with search returning only `{action, results}`.

- P = run, C = code reading.
- No network, paid inference or practice run.

---

## 1. Summary

- **Fixed:**
  - **X0-K4:** the `null`-field crash is gone; 184 mutations, 0 escapes.
  - **X1-K1 (wrong purchase), mostly.** Five fresh freshness variants that ordered wrongly on v12 are safe on v13, and so is an integer quantity shortage. So are a change between approval and purchase, unfamiliar event fields, an event with no target, an event on `remove_from_cart` for another SKU, and a change seen only in later cart reads.
  - **X1-K6:** the `re.error` crash.
- **Residual wrong order in X1:** a stock or price change reported only in `added`, with no cart rows, still orders stale. v12 did the same, and the shape is unrecorded.
- **New regressions:**
  - **Both files:** a precise answer to an "around N" money question at a different amount ("at most 32 credits" for "around 30") no longer buys; v14/v12 bought.
  - **X1:** an over-strict finishing reserve stops ordinary purchases at 7–8 steps, and late re-search after a stockout at 11–12 steps; v12 completed both.
- **Fitted repairs in X0:** the add-tool description regex now lists Kevin's four phrasings (7 of 7 fresh rewordings still block); envelopes; nulls beyond nine keys.
- **Neither file finishes the recorded TF6 stockout** or handles a gated shopper (§2.3).
- **Recommendation:** keep **X0**, marginally.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ v14) | Alternative | SHA-256 | Bytes (Δ v12) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v15` | `8e612a51408a…` | 349,256 (+19,490) | `obligation_graph.v13` | `b478e004f85a…` | 281,098 (+21,757) |
  | Multi | `constraint_table.v15` | `3b9a9b6fd945…` | 330,048 (+18,830) | `basket_frontier.v13` | `6f366fc8835d…` | 244,797 (+17,736) |
  | Mixed | `orchestrator.v15` | `b511c873d51d…` | 508,077 (+7,148) | `transaction_workflow.v13` | `8d3327e83a11…` | 249,599 (+21,249) |

- The frozen matrix again shows zero gained or lost completions.
- The team deliberately gave up fourteen old MIXED appraisal completions ([conflict record](../../notes/six-candidate-r11-remediation/mixed/conflict.md)).

### 2.2 The round-11 rerun

- **The rerun.** All 96 Kevin r11 scripts ran on `4ff492d`. Changed or unchanged outputs were ruled on their dialogues.
- **`s4b_cpu` now exits nonzero** only because it opens `s4_prompt_size.py` relative to the working directory. Run from its own folder it passes, at 25 → 36 ms per step.

### 2.3 Public search shape: the team's decision, and the TF6 case it doesn't cover

**The team's decision.** The team rejected "finish with the best observed candidate under top-k" as a general rule, and its new test requires no order for an unprovable global optimum. I accept that for global optimum and global no-fit.

**The TF6 stockout is a different case, and it fails in all six files:**

| Slot | (a) Plain red purchase, recorded shape | (b) Recorded stockout, recorded shape |
|---|---|---|
| S0 | buys in 9 steps | stops at step 19 |
| S1 | buys in 14 steps; fails at every limit ≤ 13 | stops at step 16 |
| M0 | buys (14 steps) | stops after swapping beige into the cart |
| M1 | buys (15 steps) | stops ("preferred tiers lack complete coverage") |
| X0 | buys in 9 steps, after 3 membership questions | adds beige, then refuses to buy: unfinished at 12/30 ("earlier fallback inventory: 1", agent.py:2989) |
| X1 | buys in 7 steps | with faithful fallback tiers, stops at 9/30: `feasible(beige)=None` because `inventory_complete` is false (agent_v1.py:942). It buys only with the "plain" encoding, which hardens BL22B and contradicts "before changing models". |

**The gated shopper.** With the recorded gated shopper (empty reply), or an acknowledgement-only `{"sent":true}`, neither X0 nor X1 buys even the plain red item: X0 is unfinished at 10 steps, X1 stops at step 5.

**Why coverage isn't needed for the stockout.**

- The request's trigger is "If that exact color/model disappears". The recorded `market_event` (`kind: stockout`, target the red SKU, `in_stock_after: false`) proves it directly.
- "Try another color of the same model before changing models" is an ordering instruction.
- **Suggestion.** Allow a lower tier once the higher tier's own trigger is directly observed, without changing the global-optimum policy.

**A caveat.**

- The recorded verdict's gold keys are two of the five remaining in-stock BL22B SKUs (`-6`, `-1`).
- The recorded same-model pick `-3` was graded not in gold.
- So the choice among colours matters, plausibly through a preference the shopper would disclose if asked.

### 2.4 Shared patterns from round 11, now

| Pattern | Status |
|---|---|
| All-or-nothing first plan / goals | Unchanged. X0 still rejects 14 of 17 plausible single slips. |
| Message envelopes | Partially fixed. Only `{sent, questions_remaining, from:shopper}` count as metadata (MIXED-N4). |
| Pending interpretation debt | X1 partially fixed: reads are bounded at 5 calls, but one malformed unrelated read still blocks the purchase. |
| Finishing reserve | **X1 over-corrected into a regression** (X1-N3). |
| Served-model echo | Unchanged (X1-K8). |
| Description-wording gates | X0 partially fixed by enumeration (X0-N6). |

### 2.5 Wrong purchases found this round

- **X1:** X1-N1, a residual from v12 with an unrecorded shape.
- **M0 and M1:** lower-bound negations ("Nothing under 500 PHP", "no cheaper than…") are certified as upper caps, and the 300 PHP item is bought instead of the 600 PHP one (multi review).
- **S0, S1, X0:** none found.

### 2.6 New cross-family cost: questions written for the runtime, not the shopper

- **X1** asks `Do you withdraw exactly these unresolved arguments ["Yup"] from your reply "Yup."?` (agent_v1.py:1112), triggered by "Yup.", "Of course." and "Correct.". A literal "No, I meant yes" keeps the debt. So the fourteen deliberately lost completions in conflict.md now reach one-word affirmatives.
- **X0's** withdrawal and membership questions dump raw attribute JSON (agent.py:3402, 1822).
- **The money question** asks for a "JSON-quoted complete relation".
- **M0/M1's** withdrawal question is 476–1,091 characters of embedded JSON and breaks a 300-character `maxLength` (multi review).
- **The shopper** is an LLM simulator. These questions cost messages and steps, and invite misreading.

### 2.7 Fitting

X0's repairs enumerate the probed shapes: the add-tool description regex, the message envelopes, and nullable keys (only 9 object keys are normalized). Published Kevin r11 texts are now development regressions, so fresh variants are the only meaningful check.

---

## 3. Mixed findings

### 3.1 Round-11 findings, now

| ID | Ruling | Evidence | Reason |
|---|---|---|---|
| X0-K1 / §2.2 | **Intended policy**; TF6 disputed (§2.3) | rerun `X0/exp_tf6`; `review-mixed/x0probes/p_public_x0.out` | Still stops at 12/30. |
| X0-K2 per-listing membership | **Partially fixed**, no effect on the public shape | rerun `X0/exp_nomsg`; `p_public_x0.out` | New route "category equals kind" (agent.py:2030), but recorded TF5/TF6 views have no category field. No message tool: still 4 steps. Acknowledgement-only: unfinished. |
| X0-K3 reply shapes, error as shopper | **Partially fixed** | reruns `X0/exp_msgmeta`, `exp_msgerr*`; `x0probes/e_env_x0.out` | The 3 probed envelopes and dict errors now work. `error:null`, `status`, `role` or `questions_used` siblings still fail and leak JSON. A string error still becomes a shopper condition. |
| X0-K4 `null` crash | **Fixed** | rerun `X0/exp_crash`; `x0probes/n_nullable_v15.out` | Normalization at 4458, try at 6480. 184 mutations, 0 escapes. |
| X0-K5 add-tool wording | **Partially fixed, fitted** | `x0probes/d_desc_fresh.out` | X0-N6. |
| X0-K6 all-or-nothing plan | **Unchanged**; roles replacement now documented policy | reruns `X0/exp_strict`, `exp_roles` | 14/17 rejections. |
| X0-K7, K8 time / exits | **Unchanged** | rerun `X0/exp_time` | Output identical to r11. |
| X0-K9 wasted questions | **Unchanged** | `p_public_x0.out` | Asks "requirement for model?" although the request names BL22B. |
| X0-K10 prompt contradictions | **Partially fixed** | C | `contains` added and offsets reworded, but another precedence appendix was added. |
| X0-K11 fence / `tool_choice` | **Partially fixed** | C | A fence after leading whitespace is now stripped; `tool_choice:"auto"` unchanged. |
| X1-K1 stale price/stock | **Mostly fixed**; residual X1-N1 | reruns `X1/s6`, `s6b`; `x1new/f_fresh.out`, `q_quantity.out` | v12 bought wrongly in 5 fresh variants; v13 is safe in all 5. |
| X1-K2 objective/fallback/decline | **Intended policy** | reruns `X1/s1`, `s1b`, `s2`; `x1new/p_public_x1.out` | |
| X1-K3 membership Yes | **Partially fixed** | reruns `X1/s3*`; `x1new/m_member.out` | With "Yes." follow-ups v13 buys 14/14 under honest labels and 9/14 under ideal ones, against 4/14 for v12. Most need 3 messages per candidate. No message tool or `questions_limit` 0: unchanged. |
| X1-K4 abandon after refused rounds | **Unchanged** | C | Still `if errors>=3:break` (agent_v1.py:2967). |
| X1-K5 "around N" | Vague tolerance still blocked (intended); **precise answers regressed** (MIXED-N2) | rerun `X1/s9`; `both/money_around.out` | |
| X1-K6 crashes | **Fixed** (`re.error`); setup refusal intended | reruns `X1/s8`, `s7` | |
| X1-K7 interpretation debt | **Partially fixed** | rerun `X1/s11` | §2.4. |
| X1-K8 model echo | **Unchanged** | C | Pending live evidence. |
| X1-K9 finish reserve | **Over-corrected into a regression** (X1-N3) | `x1new/r_reserve.out` | |
| X1-K10 cost | **Slightly worse** | rerun `X1/s4`; `x1probes/s4b.out` | INSTRUCTIONS grew from 10.5 to 11.9 KB; the 30-step request total from 1.95 to 2.01 MB; plus the extra membership messages. |
| X1-K11 maintainability | **Unchanged or worse** | C | A ninth appended paragraph and another grammar branch. |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X1-N1 | **P0 class, wrong order**, conditional on an unrecorded shape | agent_v1.py:2299 | **Post-cart freshness floors cover only lines already in `actual_cart`, and `added` is never read.** If `add_to_cart` returns only `{"added":{…in_stock:false}}` (or a price of 499), and `inspect_cart` then returns rows carrying only `price_at_add`, v13 orders `h1-r` out of stock, or at 499 PHP against a 459 cap. v12 does the same. Fix: also floor the action's own lines. | P `x1new/f_fresh2.out` (reproduced from the repo copy) |
| MIXED-N2 | **P1, regression**, both | agent.py:2660; agent_v1.py:2607, 2560 | **For an "around 30 credits" debt (the TF5 phrasing), a precise cap at a different amount is now rejected.** "at most 32 credits", "up to 35 credits" and "no more than 31 credits" all bought the 30-credit item on v14/v12, and none buys on v15/v13. The question text itself asks for "explicit lower/upper bound(s)". On X1's TF6 world, "At most 470 PHP." bought on v12 and does not on v13. | P `both/money_around.out` (reproduced), `x1new/s_around.out` |
| X1-N3 | **P1, regression** | agent_v1.py:1204–1226 | **Any non-optional read that has no bound duty is refused inside the reserve,** which is about 5–6 steps for a one-item cart. Normal purchase at `max_steps` 7–8: v12 buys in 7 steps, v13 stops at 2–3. Late re-search after a stockout at 11–12: v12 recovers, v13 stops at 7. Commit 492f637 only rescues approved direct-buy reads; I found no crash or wrong order in it. | P `x1new/r_reserve.out` (stubborn scripted model) |
| MIXED-N4 | P1, both | X0 `_message_payload` (agent.py:14); X1 `reply_envelope` (agent_v1.py:376) | Only `{sent, questions_remaining, from:shopper}` are accepted as metadata. `{"reply":"Yes.","error":null,"sent":true}` gives no purchase, and X0 then sends the shopper "Do you withdraw this unresolved condition: {"error": null}; {"sent": true}?". | P `x1new/e_env.out`, `x0probes/e_env_x0.out` |
| X0-N5 | P1, already in v14 | agent.py:4458 | **Setting an empty optional list to `null` rejects the whole first plan:** fallbacks, criteria, procedures, choice_groups, relations, evidence_questions, membership_evidence, changes, drops and others. If the model repeats the null, the episode ends after 1 step. Only 9 object keys are normalized. | P `x0probes/n_nullable_v15.out` (v14 beside it) |
| X0-N6 | P1 | agent.py:5779 | The add-tool description regex now enumerates Kevin's four phrasings; 7 of 7 fresh rewordings still block every add. | P `x0probes/d_desc_fresh.out` |
| X1-N7 | P2 | agent_v1.py:2367 | **Unbounded re-asking.** The membership re-ask signature includes the per-source id, and meaning re-asks are also per source. A shopper repeating "Sure, that works." gets 26 messages over all 30 steps; v12 stopped after 2. Both end unfinished. | P `x1new/m_member.out` |
| MIXED-N8 | P2, both | agent_v1.py:1112; agent.py:3402, 1822 | Shopper-facing jargon and state leaks (§2.6). | P `x1new/a_approval.out`, `x0probes/m_member_x0.out` |

## 4. Status

| ID | X0 | X1 |
|---|---|---|
| Crash on `null` / uncompilable pattern | fixed | fixed |
| Stale price/stock after a cart change | not observed | mostly fixed; `added`-only residual (wrong order) |
| "around N" answered precisely | **regressed** | **regressed** |
| Finishing reserve | — | **regressed** at 7–8 and 11–12 steps |
| Membership / natural Yes | partial | 9–14/14, about 3 messages per candidate |
| Envelope with any extra key | blocks, leaks JSON | blocks |
| Recorded TF6 stockout / gated shopper | no finish | no finish |

## 5. Recommendation

1. **X1:**
   - floor the action's own lines after any cart mutation, reading `added` as well as cart rows (X1-N1);
   - make the reserve gate only optional work (X1-N3);
   - bound re-asks by question, not by source id (X1-N7).
2. **Both:**
   - accept a precise same-unit relation as an answer to an "around N" question (MIXED-N2);
   - locate the shopper text in any envelope, and treat `error:null` as no error (MIXED-N4);
   - write runtime questions for the shopper (§2.6).
3. **X0:**
   - normalize `null` for every optional collection (X0-N5);
   - recognise add tools generally, not by an enumerated list (X0-N6).
4. **Both, and the project rules:** the TF6 tier trigger (§2.3), plus a policy for named kinds when the message tool only acknowledges.

**Keep X0 as the family's candidate, marginally.** X1 now has fewer wrong-order paths, but more new loss paths (X1-N3, MIXED-N2, X1-N7). Fix X1-N1, X1-N3, MIXED-N2 and MIXED-N4 before either goes to a race.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/`](../../notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/) (`x1new/`, `x0probes/`, `x1probes/`, `both/`); round-11 reruns under `rerun/X0`, `rerun/X1`. Run `restore_old_agents.sh` first for the v14/v12 and `03a58df` comparisons. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `both/money_around.py`, `x1new/f_fresh2.py`.
- **Concurrent review:** [REVIEW_Wesley_six_candidates_r12.md](REVIEW_Wesley_six_candidates_r12.md) reviewed the same delivery independently and was committed while this file was being written.
  - Where we agree: all preposed values are fixed in mixed; appraisal openers now need a withdrawal answer and lose some completions, which matches §2.6 and X1's "Yup" question; keep X0.
  - What it adds: natural money answers work on fresh phrases here (3/3). That does not conflict with MIXED-N2, which concerns a precise answer at a *different* amount to an "around N" question.
  - What it does not examine: the TF6 tier trigger and gated shopper (§2.3), X1's `added`-only residual (X1-N1), its reserve regression (X1-N3) or the envelope leaks (MIXED-N4).
