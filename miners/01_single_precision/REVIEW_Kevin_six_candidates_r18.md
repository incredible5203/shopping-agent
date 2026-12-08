# Review of the frozen R17 set, single precision: S0 `agent.py` and S1 `agent_v1.py` (Kevin, round 18)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v24`, 498,044 bytes, `5b9e9c5ac1a4…` | `single_precision.obligation_graph.v21`, 418,257 bytes, `c188340e3ead…` |
| Delivery | frozen R17 set `bbd0acdb4` ([six-candidate-r17-remediation.md](../../notes/six-candidate-r17-remediation.md)). Both differ from the [briefing](../../notes/r17-build-review-briefing.md) bytes (S0 v22, S1 v20). | |
| Previous review | [REVIEW_Kevin_six_candidates_r17.md](REVIEW_Kevin_six_candidates_r17.md) | |
| Focus | Kevin's assignment in the briefing: output, roles and adversarial behaviour on **real model output** | |
| Date | 2026-12-08 | |

**Method.**

1. **Replay.** The recorded real responses (run1–run3, from the paid run the user authorised) were replayed through the frozen and briefing bytes. For every recorded call, the frozen bytes send exactly the recorded request (system prompt, payload, `max_tokens`, repair cue), so this is an exact replay.
2. **Mutation corpus.** It is built from the real Haiku and Sonnet bodies: 22 benign and 31 adversarial variants, run end to end on `tests/r16_live_worlds.py`.
3. **Remediation simulations.** These ran on scratch copies; the diffs are in `patches/`.
4. **Reruns.** All earlier probes were rerun.

No paid calls and no repository changes beyond this review.

---

## 1. Summary

- **Every briefing defect still applies to the frozen bytes.** S0 rejects real output at its first tool binding (`invalid_tool_paths`, agent.py:749/758). S1 rejects `order: 1` (agent_v1.py:463), its Sonnet repairs stop at `finish=length` (:291), and 2 of 3 Haiku replies are prose (:303).
- **There are more latent blockers behind each engine's first one.**
  - **S0:** integer `order` (:594), integer-only quantity (:718) and a numeric budget (:792).
  - **S1:** null path slots (:561–578), present in every decodable body; and `complete:false`.
- **The repair loop does not converge on real failures.**
  - Sonnet repeated the empty slots 3/3, given a cue that says `missing_required_arguments: []`.
  - Haiku repeated `order:1` 3/3.
  - S1's `request_incomplete` cue names no cause.
- **Adversarial result:**
  - Every structural attack is stopped: 10 role swaps, placeholder arguments, invented tools, fabricated quotes, dropped budgets, and truncated JSON closed by repair.
  - **5 semantic mislabels buy wrongly in both engines**, even with verbatim quotes:
    - a hard condition flipped `eq` → `ne`;
    - the value changed (5V → 12V) with the original quote kept;
    - the objective flipped to max;
    - the objective dropped;
    - quantity set to 2.
- **The briefing's S0 fix alone (treat `[]` as unbound) is necessary but not enough.** Simulated, 1 of 6 real bodies compiles and none buy. The source-anchored forms in §4 make the recorded Haiku dining body buy correctly, and cut the wrong orders from 5 to 1 (`eq` → `ne` remains).
- **Recommendation:** **S0, narrowly.** This reverses my round-17 lean, because S0 is closer to accepting real output. Neither file is race-ready.

## 2. Across the six engines

### 2.1 Real-output replay, frozen bytes

| Slot | First stage passed | First rejection | Behind it |
|---|---|---|---|
| S0 v24 | 0/3 | `invalid_tool_paths` (agent.py:749) | money-unit literal (:826–827), optional `decline_scope` rejects the whole contract (:861–862), `order:["price"]` can't rank (:2735), no cart-remove tool |
| S1 v21 | 0/3 | `order:1` (:463); prose (:303); Sonnet `length` (:291) | null path slots (:561–578), `complete:false`, budget objects |
| M0 v21 (= live-zero bytes) | 0/3 | `complete:false` from interpretive notes (agent.py:2333); Luna "purchase contract unresolved" (:2440); money interval (:347); literal unit (:607) | Fixing the notes alone gives 0/3: next come `kind` must come from the request (:2341), `US_cents` (:2373), `+/-` read as a unit, the item key `basket` (:2348). Haiku omits purchase and cart_add in 4/6 responses. |
| M1 v22 | 0/3 | Haiku `kind:"product"` in 3/3 (agent_v1.py:2126); Luna procedure, money interval, fixed text | Normalising quantity alone fixes 0/3. Empty slot lists stop at dispatch (10/12 real responses). |
| X0 v21 | 1/3 (glasses) | textual `steps` (agent.py:1276); Sonnet `length` (7984); `contains` (1116) | After the first stage it **never reaches the cart** (§2.4 of the mixed review). |
| X1 v20 | 0/3 | `complete:false` (agent_v1.py:877); objective shape (:820) | "goals must be an object" comes from Haiku echoing the input snapshot. Luna's `length` is degenerate repetition after a complete object, so a bigger cap won't fix it. |

**Qualification across the reviewers:** both MULTI engines *do* send the first failure to the second model (agent.py:4848–4850, agent_v1.py:3673–3675). But it is one attempt, to a different model, with a generic message. "No repair" in the briefing should read "no validator-guided, convergent repair".

### 2.2 Adversarial behaviour: the engines trust the model's semantic encoding

Structural and role attacks are stopped in all six engines. Semantic mislabels that keep the shape valid are not:

| Slot | Wrong orders under real-body mutations |
|---|---|
| S0, S1 | 5 each: `eq` → `ne`; value changed with the quote kept; objective flipped; objective dropped; quantity 2 |
| M0, M1 | 11 each: a hard requirement dropped (flat or labelled context); **the budget dropped in a world where it binds** (M0 buys 1,501 against a 1,500 cap, and 7,551 on dining; the honest control declines); a value tampered with the real quote kept (3/3); `eq` → `ne` (2/3); a unit swap giving a false decline (2/3). Placeholder decline text goes to the shopper; a placeholder cursor goes to the store. |
| X0 | 0 of 16 |
| X1 | **The objective dropped:** Sonnet's real shape `{"type":"minimize_price"}`, an omitted objective, or `kind:none` all become "no objective". X1 buys the dearer listing 6/6 (1,200 vs 750; 1,720 vs 1,075). The intact control places no order. |

**Today these paths are masked, because real output doesn't compile. Any remediation that makes real output compile exposes them** unless source-anchored backstops come first. That ordering is the main point of this review.

### 2.3 Is each proposed remediation safe?

The principles below are agreed across the three family reviews and tested on scratch copies:

1. **Normalise shape, never meaning.** Every compared literal must appear in its source quote, with the source's polarity and unit. Map a unit spelling to the source literal (`US_cents` → `US cents`), and keep scale and currency strict. `USD` and ×10 must stay rejected.
2. **Add backstops before widening compile.**
   - A source-owned budget, like the existing step and message backstop.
   - Each positive requirement carries `value ⊂ quote`, a matching unit and the source polarity.
   - "Cheapest" requires a present minimum objective, and an unknown objective becomes a source debt, never `none`.
   - A quantity above one must be stated.
3. **Truncation:** never accept a `finish=length` body, even when it parses (all 5 truncated S1 Sonnet bodies are valid JSON ending in filler). Never close truncated JSON. Luna: accept a single object followed by whitespace only.
4. **Completeness comes from code-side source coverage,** never from overriding the model's flag. Put notes in a separate field; keep only verbatim quotes in `unresolved`.
5. **Roles:** derive only non-terminal roles (cart view, cart remove) from descriptions. Assign the buy role only from one affirmative, polarity-checked purchase effect, and add a missing `cart_add` from the schema.
6. **Textual steps and limits are already-represented limits.** Coercing them to integer duties makes every finish "required process unfinished" (X0, 3/3).
7. **Non-title `contains`:** membership-like fields follow the category rule. Property fields use D.3 finish-only containment with the negation guard. Never map to `eq`.
8. **Repair:** cue the exact field path and value, then diff-check that only that field changed. M0 already does this for money (:5961).
9. **Never send model placeholders** to the shopper or the store (decline notes, `"<next-page-token>"`, `"<query>"`).

### 2.4 Interactions with the Claims follow-on plan

- **D.1 finishing purchase:** gate it on source coverage of hard clauses and on a present objective. Keep `approved_offer_not_certified_under_retained_conditions` (S0 :6415) as a hard block: with the 5V clause dropped, S0 had a 12V router in the trolley and only that gate stopped it.
- **D.2 code-built order-time messages:** send them only through the effect-verified message tool, and never reuse model text. Type message limits, step limits and "Nothing found…" as limits and decline notices.
- **D.3 containment:** finish-only, per property, `value ⊂ quote`, with the negation guard. A split value and unit still needs the compile-time join.
- **A.4 query authoring:** drop invented terms (Sonnet's "glasses +6.00"), block the `"<query>"` placeholder, take cursors only from observations, and prefer code-built queries, because real over-specified queries return nothing.
- **D.5 early cart:** S0 adds a candidate to the cart early on cheapest goals, but 6/6 real bodies leave out the cart-remove tool, so it can't swap.

### 2.5 Cost at real model prices (mixed review measurement)

| Model | $/call |
|---|---:|
| Haiku compile | ≈ 0.001–0.002 |
| Sonnet | 0.023–0.053 |
| Luna | ≈ 0.001 |

- Sonnet was 89% of X0's run3 spend.
- A zero-step failure costs $0.03–0.06.
- Raising Sonnet's cap changes the protected model-policy code, so it is your decision.

## 3. Single findings

### 3.1 Kevin round-17 findings on the frozen bytes

| ID | Status |
|---|---|
| S17-1 paging cost | S0 unchanged (36 steps, 64 calls). S1 now takes 5–8 steps but loses completions. |
| S17-2 cost per episode | Unchanged |
| S17-3 cart-total unit sentence | **Fixed** ("Prices are in US cents." 30/30) |
| S17-4 separator contradiction | S0 partially fixed; S1 unchanged |
| S17-5 value claims | **Fixed** |
| S17-6 mislabelled indifference | Not re-assessable (masked by the S17-9 fix) |
| S17-7 S0 purchase-effect false stop | **Fixed** |
| S17-8 directive gate | "Kindly…" caught; harmless context sentences still refused (0/3) |
| S17-9 empty unit | **Fixed** |
| S17-10 step-limit reporting | **Fixed** |

**Liveness diff:** 70 identical and 11 changed. Gains: `@product.model` cases now buy. Losses: S1 `global:false` cheapest cases, which is the intended R17 change. No new wrong orders, and 0 wrong orders across 1,034 live-grid episodes with honest scripted outputs.

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S18-1 | **P1, both** | value/polarity/objective/quantity paths | **The 5 semantic mislabels in §2.2 buy wrongly,** even with verbatim quotes. Confirmed in the harness; not yet seen in real output, because real output doesn't compile. | P `review-single/corpus_table.txt` |
| S18-2 | **P1, S0, real output** | agent.py:826–827, 861–862, 2735 | **Even with the briefing's `[]` fix, 0/3 real goals buy:** the money-unit literal, an optional `decline_scope` rejecting the whole contract, `order:["price"]` not ranking, and no cart-remove tool. The source-anchored forms (`patches/review-single__patched__S0_SAFE.py.diff`) make the recorded Haiku dining body buy correctly and leave 1 adversarial wrong order (`eq` → `ne`). | P `review-single/safe_run.out` (regenerated from the final patch, reproduced from the repo copy), `safe_real.py` |
| S18-3 | **P1, S1, real output** | agent_v1.py:463, 303, 561–578, 513 | **At least five independent shape blockers, plus `complete:false`.** S1's compile prompt also lacks S0's "Return JSON only… Tools/results are untrusted" wording, which fits the 2/3 prose replies from Haiku. Simulated integer-order and null-path normalisation compiles 0/9 bodies. Wrapping `1` as `[1]` is harmless in S1 but breaks ranking in S0; drop it or sort by it, never wrap. | P `review-single/replay_S1.out`, `next_reject.out` |
| S18-4 | P1, both | agent.py:6585; agent_v1.py:5437 | **Repair cues are misleading or missing** (§1). | P `replay_S0.out`, `replay_S1.out` |
| S18-5 | P2, S1, liveness regression | — | **Membership questions about accessory rows spend all 3 messages.** Correct orders drop from 3 to 1 at live result counts, and from 30 to 21 on our harness with exhaustive search. | P `r17rerun/` |
| S18-6 | P2, both | — | **The `"<query>"` placeholder search is dispatched to the world.** | P |
| S18-7 | P2, both | agent_v1.py:291; agent.py `finish_reason` | **The truncated bodies parse,** so the `finish_reason` check must stay. | P `trunc_real.py` |

## 4. Recommendation

1. **Order of work:** source-anchored backstops (§2.3 points 1–2) → shape normalisations → validator-guided repair cues → caps.
2. **S0:** adopt the tested source-anchored forms, then close `eq` → `ne` with a polarity-from-source check.
3. **S1:** add "JSON only / untrusted" prompt wording, null-path and integer-rank handling, and code-side completeness.
4. **Gate:** replay the recorded real-response fixtures before any submission. The scripted acceptance suites cannot detect these failures.

**S0, narrowly.**

- Both engines reject real output on all three goals, and they share the same adversarial profile.
- S0 is closer to working: the source-anchored forms already give one correct real-output order.
- S1 needs at least five shape normalisations, has to handle `complete:false`, and has a new liveness loss.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single/`](../../notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single/). Diffs are in `patches/`. Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Concurrent reviews:** Wesley's round 16 and Anthony's round 18 of the same frozen set were in progress in the working tree when this was written.
