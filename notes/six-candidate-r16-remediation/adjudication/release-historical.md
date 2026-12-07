# R16 paired historical release adjudication

Input: `paired/release-historical/comparison.json`, covering 947 invocations.
- Control: `73beee99` (`497a90f0` bytes). Current: `01d456ef`. Sources were stable on both
  sides.
- Machine-readable record: [release-historical.json](release-historical.json).
- It holds one record per invocation where `adjudication_required` OR `console_changed` is
  true. Each record uses `node` = invocation key and `episode_index` -1, and carries the worst
  verdict plus per-episode verdicts where the invocation was traced.

**Coverage: 306 records, not 226.** 226 invocations have a changed console. A further 80 are
`adjudication_required` with an unchanged console (all of them traced), so the union the rule
asks for is 306. All 5614 adjudication-required episodes have a per-episode verdict.

## Verdict counts

| verdict | invocations | episodes |
|---|---|---|
| intended_r16_fix | 130 | 4193 |
| contract_valid_change | 168 | 1050 |
| safety_gain_justified_stop | 4 | 328 |
| accepted_documented_tradeoff | 3 | 43 |
| unresolved | **1** | 0 |

## Blocking item

**`historical::0093::…/kevin-probes/r11-7a65782/S1/exp7_budget_phrasings.py` is `unresolved`.**
- This is a compile-only, console-only change.
- S1's honest compiles with `money_unit='PHP'` for "PHP 500 max" and "below PHP 500" changed
  from OK to REJECT `unowned_budget_unit`.
- The source does state the literal unit PHP in the same span, but before the amount.
- Both engines accept only the "<amount> <unit>" order: S0 `budget_literal_owned`
  (implementations/single_precision/agent.py:2654) and S1 `literal_budget_span`
  (alternate.py:1973).
- W01 forbids aliases and default conversions. That covers the rejection of "₱500 max", but
  not of a prefix literal unit.
- No episode measures the downstream effect. A possible lost completion for prefix-unit budgets
  therefore remains open.
- The live goals all use the suffix form "N US cents", so they are unaffected.

## Process-outcome change: confirmed

Invocation 20, Anthony's `p01_gates.py`, aborts with
`AssertionError: submitted/current X0 money grammar differ` at line 38. It goes from
process_completed to a diagnostic assertion.
- That is the expected self-check: W04 deliberately changed the X0 money grammar, so
  "I've got N … not a cent over" is now an inclusive cap.
- No candidate behaviour is lost. Verdict: `intended_r16_fix`.

## Reviewer-tagged families, settled first

**Kevin `r16-single-wrong-orders`** (`r16_gates`, `r16_gates2`, `r16_quote_control`,
`r16_quote_transient`). Every current-column wrong count is 0. Lost completions are
`safety_gain_justified_stop`:
- `r16_gates` loses 73: MU_NEG 6/18 → 0, QUOTE_FEE requires_quote=False S0 7/10 + S1 10/10 → 0,
  and BAN 8/14 → 0 per column.
- `gates2` loses 24.
- `quote_control` loses 6, all fee=100 rows.

The new orders are on the fee=0 or transient B=correct rows. The invocations' worst verdict is
contract_valid_change, from the step and quote-count rows.

**Kevin `mixed-x-n2-read-receipt-wrong-order`** (`f_conflict_*`). 145 red-at-470 orders were
removed, a safety gain. The new orders buy at the true 430 after a reread. Every current sweep
reports `wrong@470_limits=[]`.

**Kevin `mixed-n5-beige-loss`** (`f_another`). Beige is bought only where "another colour"
permits it; the QX9 red negative is never bought. **`n6-followup-false-stop`** (`f_followup`):
the beige fail-open orders after a contradicting follow-up are removed. Both are red normally
and beige for harmless follow-ups.

**`nopref` families** (`f_nopref`, `mixed_live_nopref`, Wesley heldout): no-preference
wordings now buy L01, the no-preference gold.

**Kevin `multi-n1-n2-n3-wrong-orders`** (`g1`–`g5`):
- M1 K2pro red after a real loss is removed: a safety gain.
- M1 after a meaning-only "Olive" Yes is removed: a safety gain.
- 3 omitted-objective stops in g2 are contract-valid under the R14 source-debt ruling.
- Current M0v19/M1v17 summaries are all ok or safe.

**Kevin `multi-live-liveness` / `single-live-liveness`:**
- new orders match the gold (p-c1, p-t2, p-c1x1);
- right_order rises from 18 to 21;
- the Wesley budget probes go from 28 to 30 out of 30.

**Anthony `live-shaped-completion`:**
- W04 "I've got" caps buy p-a2@133 (≤167) and @248 (≤310);
- a07 T3/T5 buy p33@150 and p62@290;
- a01 S1 compiles all 30 live goals;
- a04 D11/D12 now reject (W01).

**Anthony `m0-stated-need-extra-question`, Wesley `q04`/`q12`/`m4`/`f3`:** traced behaviour is
identical or W07/W08 compaction only. Diagnostic text changes.

## Other clusters

**Root ruling.** Kevin `t0_rich_sweep` is `accepted_documented_tradeoff`.
- Step limits 12–13 are lost; the minimum workable limit goes from 12 to 14, and the order is
  still BUY 4547174329-4 at ≥14.
- The same cause, the scripted actor's empty search costing a step, explains the +1/+2 step
  rows in `t_tf6_red2` and `t0_rivals`.
- Their inference is lower.

**`s5_currency` (Kevin r11).** The source "₱459" is compiled as money_unit 'PHP'. That
compile is now rejected (W01, no unit alias). Control bought h1-r under the unowned unit.
Verdict: `contract_valid_change`, by exact W01 ruling.

**`r15_multiunit` ×2.** Wrong 2-unit buys go from 9/18 to 0/18: safety gain.

**q08_oracle ×3.** Equal-optimum basket permutations. Current shows only OPT or OK-NONE:
contract-valid.

**Resource-only, 4072 episodes.**
- 3813 make the same environment actions with fewer inference calls (W07/W08).
- 191 are sequence-only.
- Step decreases come from W08 no-progress stops; the +1 rereads are W01.
- **Flagged:** `q2_tool_desc_fresh` (inv 371) has 4 zero-step compile refusals of
  purchase-bearing tool descriptions. Each now makes one bounded Luna recovery call
  (inference 1 → 2) before the same stop. I attributed this to the new W01 whole-tool-effect
  rejection feeding the existing bounded specialist recovery.

**Identical-traced invocations with a changed console (107).** Only diagnostic text changes:
- identity, version and SHA lines;
- stop labels, e.g. "bounded unchanged read debt" becomes "contract_or_evidence_unresolved";
- `stage` fields and the planner/actor split;
- cpu time and timing.

No order, target or outcome label changes. These are contract-valid.

**Console-only (10), each read on both sides:**
- 20: p01_gates, above.
- 26: p02_money_30 now reports strict=False instead of None.
- 32: a01 S1 now compiles.
- 35: a04 W01 rejections.
- 93: exp7, unresolved.
- 104/134: exp_tf5_cov now ends `no_progress_stop`.
- 496: family_probes, provenance only.
- 810/811: code-similarity metrics recomputed.

## Scripts

The `*.py` restriction has been lifted, so the scripts are copied into this directory as
provenance:
- `r16_release_historical_adjudicator.py` (from scratch `adjudicate_r16_release_historical.py`)
- `r16_historical_digest.py` (from `hdigest.py`)
- `r16_historical_console_diff.py` (from `hconsole.py`)

Their scratch paths and SHA-256 values are also recorded in the JSON.
