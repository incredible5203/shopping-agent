# Review of the repaired six-candidate delivery, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley, round 2)

| | M0 primary | M1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/multi_optimizer/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/multi_optimizer/alternate.py` |
| Identity | `multi_optimizer.constraint_table.v4`, 211,001 bytes, SHA-256 `7c7a08ad53f7…` | `multi_optimizer.basket_frontier.v2`, 128,487 bytes, `4182afe18b3f…` |
| Delivery | [six-candidate-remediation.md](../../notes/six-candidate-remediation.md) and [its multi record](../../notes/six-candidate-remediation/multi.md); sources `85eba17`, build `5447b8e`, manifest `miners/six-candidates.json`. [six-agent-delivery.md](../../notes/six-agent-delivery.md) itself is unchanged this round. | |
| Previous review | [REVIEW_Wesley_six_candidates.md](REVIEW_Wesley_six_candidates.md) (M0 v3, M1 v1), assessed in [wesley-six-candidate-assessment.md](../../notes/wesley-six-candidate-assessment.md) | |
| Date | 2026-12-04 | |

**Method.** Each probe drives the real `agent_main` with an ideal scripted model and a scripted shopper on real tool contracts. The round-7 probes (`q01`–`q13`) ran on the current files. The ones that test the repair also ran on the reviewed files (read from git at `8b3d444`, the same bytes as `f85f1bc`), giving the `pre_*.out` outputs. I also re-ran all 33 round-6 probes on the current files and compared the outcomes. I re-ran the key probe of every Critical, High and wrong-purchase finding, and each reproduced. **P** = probe, **C** = code reading.

**One round-6 probe is no longer valid.** P31.A appears to show a new wrong purchase, but it doesn't. Its scripted shopper looks for the old question wording (`eq plastic` / `ne plastic`). The new questions read "…the same as plastic?" and "…different from plastic?", so that shopper answers "Yes." to everything. The round-7 probe `q03` answers the new wording truthfully, and both files buy correctly with literal replies.

---

## 1. Summary

- **The repair fixed most of the round-6 list:**
  - M0's stale consent entry: "No, keep it under 50 credits." buys `b`;
  - Pareto selection in M1;
  - M1's enumeration (4 items × top-10 now finishes);
  - M1's before-cart busy loop;
  - the before-cart bypass in both files;
  - qualified consent with an unmet condition: "Yes, provided it is blue." with an unknown colour no longer buys.
  - A 400-seed randomised optimum oracle found every finished basket optimal in both files (348 optimal, 52 correct objective-free results).
- **It also adds the cross-family regression (§2.3).** Ordinary replies become blocking conditions:
  - "Yes, that's exactly what I need.", "Yes please, if it's still in stock." and "Yes, as long as it's under 40 credits." (for a 30-credit item) no longer buy in either file;
  - on a suite-160-shaped task, the natural reply "No preference on that, as long as it's halal." stops both;
  - a refusal that reveals a hidden need ("No - it needs to be stainless steel.") no longer leads to the right item. Round 6 bought it.
- **The cue-word backstop is also under-inclusive.** "Yes, just make sure it's blue.", "Yes, assuming it's blue." and "…it should be blue though." still buy the red item when the model omits the condition. A regex can't be the safety net in either direction.
- **Older defects remain in both files:**
  - "under 50" isn't strict, so **both buy an item priced exactly 50** (wrong purchase);
  - a lowest-final-total objective with cart-only shipping never finishes, because every cart change clears the measured quotes;
  - the hidden "sugar-free" need is never asked about, so both buy the wrong cola. Kevin's correction stands: this is a question-ranking miss, not a dropped condition.
- **Recommendation:**
  - keep **M0** as the family's candidate;
  - fix §2.3 first, then the strict bound and the cart-cost loop;
  - M1 is now a credible alternative: it finishes cases M0 doesn't (4-item enumeration, 40 s per call). But it shares every §2.3 failure.

---

## 2. Shared evidence and the cross-family regression

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** All six files match `miners/six-candidates.json` and their sources (`implementations/<family>/agent.py`, `alternate.py`), built from `85eba17` and delivered in `5447b8e`.
- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` → **2,669 passed**, matching the remediation record.
- **Working tree.** Clean before and after. Every probe ran with `PYTHONDONTWRITEBYTECODE=1`.
- **Integrity.** Each file has one `agent_main`, imports only `src.agent.proxy_client` beyond the standard library, and contains no banned imports, no `exec`/`eval`, no obfuscated identifiers and no lookup tables.

### 2.2 Independence (ORO structural rule)

I reproduced the delivery's own figures: structural Jaccard S0/S1 **0.028**, M0/M1 **0.035**, X0/X1 **0.010**; prompt 7-word-shingle Jaccard 0.030, 0.041 and 0.002. All other pairs are lower. M0/M1 shares seven small normalised functions (`valid_action`, `normalized`, `remember`, `aggregate_lines`, `quoted`, `tier_dominates`, `put`) and its schema field vocabulary, as already disclosed. Against 333 archived winner sources, no candidate exceeds **4.4%** containment. This is evidence, not clearance.

### 2.3 The cross-family regression: harmless replies became blocking "conditions"

**Critical · introduced in `85eba17` · probe-verified in all six agents**

The repair made qualified consent ("Yes, **as long as** it arrives this week") a separate, persistent obligation. Kevin's repair notes state the goal: actual source wording such as "as long as", "only when" or "on condition that" can't disappear. That goal is right. But each family's implementation fires on **ordinary wording**, and clears the entry only through an explicit, often verbatim, withdrawal:

- single: `residual_conditions`/`omitted_conditions`;
- multi: `retain_source_conditions`/`retain_instruction`;
- mixed: `_conditional_statement` and X1's residual-source ledger.

Each row below was re-run, compared with the reviewed (pre-repair) version:

| Agent | Reply | Before the repair | Now |
|---|---|---|---|
| S0, S1 | Approval "Yes, please." with a 3-message limit | Buys | **No finish.** It asks "Do you withdraw the additional condition in 'please'…?" |
| S0, S1 | Suite-160-shaped task with a chatty shopper | Buys the correct router | **No finish** (S0 after 14 steps and 29 model calls) |
| M0, M1 | "Yes, that's exactly what I need." | M0 buys | **No finish** in both |
| M0, M1 | Suite-160-shaped task, natural shopper ("No preference on that, as long as it's halal.") | — | **No finish** in both. M0 asks "I still cannot establish unrepresented consent condition from "it's halal"…". The terse shopper still gets the correct item. |
| X0 | Hidden-need answer "It must be LED.", then "No, I still want that." | Buys L02 in 8 steps | **No purchase.** It asks "Do you withdraw the additional condition from reply 5: It must be LED.?" |
| X1 | "LED. I'd also prefer a USB power source." | Buys L02 | **No purchase** unless the shopper "withdraws" |

The simulated shopper is an LLM (Mistral Small). Its answers to property questions and approvals routinely contain "please", explanations, "need"/"must" restatements and "as long as it's…" remarks. The offline suite's scripted shoppers mostly answer tersely, which is why 2,669 tests pass. **This is likely the largest score risk in the current delivery.**

**Proposed scoping. It keeps the safety goal and should be implemented separately in each architecture:**

1. **Only consent or revision replies create condition obligations.** Preference and fact answers produce requirements or no-preference results, as before.
2. **Only explicit condition cues create one:** "if", "unless", "as long as", "provided", "only if", "only when", "on condition that".
3. **No obligation when the clause is already satisfied by current evidence.** "if it's still in stock" is answered by the fresh stock check; "as long as it's under 40" is satisfied by a payable total of 30.
4. **No obligation when the clause restates an active requirement.** "It must be LED" after the bulb question is the answer itself.
5. **Politeness, thanks and explanation are neutral.**
6. **Several ways to clear an obligation:** a typed requirement that represents it, a fresh approval that states it is acceptable, or an explicit withdrawal. Never only a verbatim withdrawal, and never ask the same question twice.
7. **Add a natural-reply corpus to the acceptance suite for all six:** chatty, polite and explanatory variants of every scripted reply. Without it this class will recur.

### 2.4 Corrections from Kevin's assessment that I accept

- **M0 "sugar" case.** The wrong cola there was a hidden need the agent never asked about, not a dropped sourced condition.
- **M1 "one 503".** It stops when the bounded attempts for one listing are exhausted, not after a single 503.
- **X1 "Luna unreachable".** That was too broad. A served-model mismatch did reach Luna; the ordinary 400/429/503 paths did not.
- **Unprompted shopper messages.** Declared nested shopper statements are already handled, so this isn't a blanket gap.
- **Probe reproducibility.** My round-6 scripts weren't committed. This round's probes are portable (`ORO_PRIVATE_ROOT` plus sibling imports) and can be committed with this review (see the appendix).

---
## 3. M0 (`agent.py`): status of previous findings and new issues

| ID | Status | Evidence |
|---|---|---|
| H1 qualified approvals | **Changed: now over-blocks** | P `q01`, P30 rerun: "as long as under 25" with a 30-credit item still doesn't buy, and "provided it is blue" with an unknown colour no longer buys (both correct). But satisfied or harmless conditions now block, which is new (§2.3). |
| H2 repeats and liveness | Partly fixed | P30 rerun: "harmless but" with a natural clarification now buys. A "No - …" or "No it has to be…" refusal still stops with "identical … proposal already asked" (`q02`). |
| H3 negation | Fixed, with a gap | P `q03`: literal, positive and "is not" wordings buy `b`. Contracted "isn't" stops (M0-N5). |
| H4 field order | **Open, wrong purchase** | P41 rerun: the hidden "sugar" need → buys `c1` (by Kevin's correction, a question-ranking miss). |
| H6 contracts | Fixed | P `q12`: the recorded TF6 tools buy `h1-r`; a stockout on insertion recovers to `h2-b`. |
| H7 compile | Mostly fixed | P42 rerun: kind casing and punctuation-only gaps now buy. A duty quote whose first letter differs in case still gives 0 steps. |
| H8 text stock | Fixed | P `q06` c: a stock flip after a revealed need re-reads, giving `c2`, or `c3` when `c2` is out of stock. |
| M4 search bound | Open | P35 rerun: 3 items × top-10 finish within 40 steps but not 30; 4 items don't finish. M1 finishes all three. |
| Stale consent (round-6 regression) | **Fixed** | P47, P47b: all four phrasings buy `b`. |
| Before-cart bypass | **Fixed** | P `q04`: no add without permission (`violations: []`). But see M0-N3 for liveness. |

**New and remaining findings in M0, ranked:**

1. **M0-N1. The residual-condition regression (§2.3).**
   **Critical · P `q01`, `q02`, `q12`, P21/P30 reruns · C `agent.py:1689`**
   - **Cause.** `retain_source_conditions` scans every message reply for condition wording and adds a `detail_only` pending row. It also clears `approved` (`:1698`). The only text it ignores is a short list of "if you please"-style idioms.
   - **Over-blocking, in both files** (`q01`, against `pre_q01`):
     - "Yes, that's exactly what I need." and "Yes! I really need a new widget." (pre-repair M0 bought both);
     - "Yes, go ahead. I have to say it looks great.", "Sure, buy it if you can.", "Yes, if that's the best option you found.";
     - "Yes please, if it's still in stock.", and "Yes, as long as it's under 40 credits." for a 30-credit item.
   - **The suite-160 shape** (`q12`): the natural shopper's preference answer "No preference on that, as long as it's halal." leads to "I still cannot establish unrepresented consent condition from "it's halal"…". There's no finish with text or boolean stock. The terse shopper gets `c2`.
   - **A refusal that reveals the need** (P21 rerun, `q02`): "No - it needs to be stainless steel." and "No it has to be steel." don't finish, while "No, it needs to be stainless steel." (with a comma) does. Round 6 bought `b` in P21.
   - **Under-inclusive too:** "Yes, just make sure it's blue.", "Yes, assuming it's blue." and "Yes, go ahead; it should be blue though." **buy the red `a`** when the model omits the condition. Pre-repair M0 did the same.
   - **Fix:** apply §2.3. In M0 terms:
     - run the backstop only on approval replies, and only on explicit cues;
     - settle a cue automatically when the table already proves it (stock, or a payable at or under the stated amount);
     - let the model's typed `conditions: []`, cross-checked against a short list of condition verbs ("make sure", "assuming", "should", "must", "need"), decide the rest;
     - ask once in plain words, never in the internal phrasing.
2. **M0-N2. "under N" isn't strict.**
   **High, wrong purchase · P `q05`, `q06` · C `agent.py:1475`**
   - "Buy … under 50 credits" with `a` at exactly 50 and `b` at 45: **M0 buys `a`**. With only a 50-credit item, both files buy it; the correct outcome is no purchase.
   - `strict` is set only on revision paths (`:1702`, `:2299`), never from the compiled request.
   - **Fix:** compile "under/below/less than" as a strict bound, and "up to/within/at most/no more than" as inclusive. Test both at the boundary.
3. **M0-N3. Lowest final total with cart-only shipping never finishes.**
   **High · P `q04`, `q04c` · C `agent.py:1023` and the other `quotes.clear()` sites**
   - Shipping is visible only in the cart. M0 adds `a`, reads the total, removes `a`, and loses the quote, because every cart mutation clears `quotes`.
   - It then adds `a` again, for 36 steps. It never measures `b`, the correct choice at a total of 40.
   - This happens with and without a before-cart duty, and with a prefilled cart.
   - **Fix:** key the measured payable by the exact basket and keep it after removal. Invalidate it on a price or stock change, or when `valid_through_step` passes, not on any cart mutation.
4. **M0-N4. A compound message result sends a stream of messages.**
   **High · P22.B rerun**
   - When `message` returns `{reply, turn}`, M0 sends 25 messages in 28 steps and doesn't finish. Pre-repair it stopped at step 4.
   - `{sent: true, reply: "Yes."}` stops at step 5.
   - **Fix:** read `reply` from a declared or obvious envelope, and never send the same question twice without a new reply.
5. **M0-N5. Medium items.**
   - Contracted negatives: a fact answer such as "Yes, steel isn't plastic." stops both files (`q03`).
   - One unresolved fact answer ends the search. A reply that uses the short name or a pronoun ("No, it isn't.") instead of the value leaves the fact unresolved, and M0 ends with "identical … proposal already asked". M1 buys with the short name, but not with a pronoun (`q03`).
   - Pareto with a partly unknown competitor: `m5`, worse on size and price than every option, blocks the purchase of `m1` even though it can't dominate `m1` (`q07` b). Only an unknown vector that could dominate the candidate should block.
   - The Sonnet pin allows only 2 model calls, then stops with "consent unresolved" (`q10` b, both files).
6. **M0-N6. Low-severity items.**
   - An approval whose decoded quote isn't in the reply ("Absolutely, buy it." for "Yes.") is accepted (`q11`).
   - At 40 s per model call, M0 stops after 2 time-outs while M1 buys (`q10` a).

## 4. M1 (`agent_v1.py`): status and findings

**Status of round-6 findings:**

| ID | Status | Evidence |
|---|---|---|
| M1-1 compile prompt vocabulary | Partly verified | C: the compile prompt now names `line_slots`. P51 rerun: a contract that omits it still can't buy ("purchase representation or unchanged rejection"). |
| M1-2 before-cart busy loop | **Fixed** | P52 rerun: `before_cart` and `before_buy` both complete. |
| M1-3 Pareto | **Fixed** | P32.1: buys `m3` from three non-dominated options. |
| M1-4 enumeration | **Fixed** | P35: 3 and 4 items × top-10 finish. The isolated frontier visits 361–4,610 nodes, against up to 20,000 before. |
| M1-5 one failed interpretation | **Fixed** | P `q10` c: an unpriced 503 on the first call recovers. |
| M1-6 literal yes/no only | Fixed | P31.B rerun: "Yes, 20000mAh is plenty." buys. |
| M1-7 stale consent | Fixed | P47 |
| M1-8 null containers; role swap | Partly re-checked | P43 rerun buys `c2`. Null containers weren't re-checked this round. |
| M1-9 lows | Partly fixed | P38: an unapproved pin stops at 0 steps, and `q13` records an event. |

**New and remaining findings in M1, ranked:**

1. **M1-N1. The residual-condition regression (§2.3).**
   **Critical · P `q01`, `q02`, `q12` · C `agent_v1.py:873`**
   - `retain_instruction` mirrors M0, clears `consent` and adds `detail_only` rows.
   - Every over-blocking and under-inclusive case in M0-N1 gives the same outcome here. The stop reason is "unresolved shopper update".
   - **Fix:** as for M0, in M1's own terms.
2. **M1-N2. "under N" isn't strict.**
   **High, wrong purchase · P `q06` a**
   - It buys an item priced exactly at the "under 50" bound. `q05`.1 is correct only because `b` is cheaper.
   - **Fix:** as for M0-N2.
3. **M1-N3. Cart-cost acquisition stalls in a read loop.**
   **High · P `q04`, `q04c`**
   - M1 asks permission for `a` and then for `b`, removes `a`, and calls `read_cart` 28 times in a row until step 38.
   - The no-progress guard counts model calls but not steps spent on repeated reads.
   - **Fix:**
     - keep each exact basket's measured payable;
     - treat a read that returns the same cart as no progress;
     - after a measurement, add the next candidate or decide.
4. **M1-N4. A malformed interpretation ends the episode.**
   **Medium · P `q11`**
   - A reply interpretation that is a bare string, or has `revisions` as a dict or as `[None]`, stops at step 4 with "malformed reply interpretation", even when only the first call is malformed. M0 retries and buys.
   - `relate` returning `meanings: null`, or `values` as a string, ends at step 2 with the Python error text as the stop reason.
   - **Fix:** one bounded re-ask per malformed output, as M0 does.
5. **M1-N5. Medium and Low items.**
   - Contracted negatives, as in M0-N5.
   - Pareto with a partly unknown competitor, as in M0-N5 (`q07` b and c).
   - The Sonnet pin allows only 2 calls (`q10` b).
   - Approvals whose decoded quote is missing or not in the reply are accepted (`q11`).
   - The worst-case last inference ends at 269 s (`q10b`), against 262 s for M0.

## 5. M0 vs M1 on the same scenarios

| Scenario | M0 | M1 |
|---|---|---|
| "Yes, that's exactly what I need." / "Yes please, if it's still in stock." | **no finish** (pre-repair: buys) | **no finish** |
| Suite-160 shape, natural shopper | **no finish** | **no finish** |
| Suite-160 shape, terse shopper | `c2` | `c6` |
| "No - it needs to be stainless steel." | **no finish** (round 6: `b`) | **no finish** (round 6: `b`) |
| "Yes, just make sure it's blue." with a model that drops it | **buys red `a`** | **buys red `a`** |
| "under 50", an item at exactly 50 | **buys it** | **buys it** |
| Lowest final total, shipping only in the cart | **36-step add/remove loop** | **28 repeated `read_cart`** |
| Hidden "sugar-free" need | **buys `c1`** | **buys `c1`** |
| Pareto, three non-dominated, exhaustive | `m1` | `m3` |
| Pareto with a partly unknown competitor | no finish | no finish |
| 4 items × top-10 | no finish | buys |
| Recorded TF6 tools, normal / stockout on add | `h1-r` / `h2-b` | `h1-r` / `h3-r`. The probe's contract gives "same model first" as an unordered soft preference, so this isn't a defect. With the order encoded as fallback tiers (`q12b`), both stop (by decision). |
| 400-seed optimum oracle; 120 larger seeds | all optimal; 1 stops at the proof budget | all optimal; none unfinished |
| 40 s per call | no finish | buys |
| Compound `{reply, turn}` message result | **25 messages, no finish** | — |

## 6. Recommendation and fix order

1. **Both files: §2.3 (M0-N1, M1-N1).** Include the under-inclusive cases in the acceptance suite as well as the over-blocking ones.
2. **Both files: the strict "under" bound (M0-N2, M1-N2).** It's a wrong purchase on a common request wording.
3. **Both files: keep the measured cart totals (M0-N3, M1-N3).**
4. **M0:** the compound message result (M0-N4); contracted negatives and the end of the search after one unresolved answer; the partly unknown Pareto competitor.
5. **H4 ranking in both files**, so the hidden need that separates the remaining candidates gets asked.

**Keep M0 as the family's candidate.** M1 is closer than in round 6 and is the better solver at scale, so it's worth keeping as the alternative. Neither file should go forward until §2.3 is fixed.

---

## Appendix: method and evidence

- **Targets.** The two files listed in the header, checked byte-identical to their sources and to `miners/six-candidates.json`. The pre-repair outputs (`pre_*.out`) come from `git show 8b3d444:implementations/multi_optimizer/{agent,alternate}.py`, run with `PROBE_AGENT`.
- **Probes.** They are in `notes/review-evidence/wesley-probes/round7-5447b8e/multi/`:
  - harness: `h7.py`;
  - probes `q01`–`q13`, with saved `qNN.out` files (shortened names) and `.rerun` files from my independent re-runs.
  - The round-6 probes (P20–P52) were run from the session scratchpad and aren't included. Their round-7 outcome differences are quoted above where they matter.
- **Key probes:**
  - `q01_condition_backstop`: over- and under-blocking;
  - `q02_refusal_need`;
  - `q04_before_cart` and `q04c`: the cart-cost loop;
  - `q05`/`q06`: the strict bound;
  - `q07_pareto`;
  - `q08_oracle`: 400 + 120 randomised seeds;
  - `q11_decoding`;
  - `q12_end_to_end`: the suite-160, TF5 and TF6 shapes.
- **Independence.** See §2.2.
- **Limits.**
  - All model and shopper replies are scripted. The "natural" shopper is my approximation of Mistral Small, not a recording.
  - Nothing here measures real extraction accuracy, latency, cost, live score or server acceptance. The live frequency of each failure is unknown.
