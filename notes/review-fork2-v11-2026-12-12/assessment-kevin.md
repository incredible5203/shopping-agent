# Assessment of the race-51 and v11 reviews (Kevin's builder session)

**What was assessed.** Four documents, all written after `train` v2 (fork_2 v8) was eliminated in race 51 and the
source `sasu_v8` was ranked first:
- [Codex's race-51 and v11 review](race51-and-v11-review_KevinClaude.md) (`7958d9f6c`, expanded in `5703fe8d3`);
- [Codex's deferred-findings evidence](../review-fork2-v10-2026-12-11/deferred-findings-evidence_KevinC.md)
  (`5703fe8d3`);
- [Wesley's Claude review](review_KevinClaude.md) (`86e26c9b3`);
- [Kevin's Claude-session root-cause review](root-cause-train-v2-and-v11_KevinClaude.md) (`ed9540d08`).

The originals are left unchanged.

**How.**
- **Code facts** were checked on the files; the source was read as text and never run.
- **Codex's scripts** were rerun on v10 and v11 (`approval_and_unit_cap.py`, `deferred_cart_probes.py`). Their
  outputs matched his.
- **The statistical analyses** of the race harvests (the race-50 ledger, reply determinism, cohort cuts) were not
  recomputed. They are accepted as reported where they rest on data, and marked so.

**The verdict, shared by all three reviewers and by this assessment.** v11 should not be submitted as it is.

## 1. The root cause of the race gap

The three reviews converge. The cause is in how the line was built and judged.

| Claim | Assessment | Evidence |
|---|---|---|
| **The source left the baseline after run11.** Runs 12-63 compare fork versions only. | **Confirmed** | `control` / `sasu` slots appear in run01-run11 only (plan.json of every run). The v9-v11 smokes read against v0, v6, v8 and v10. |
| **The instrument measures the qualifying world, not the race's several-item shape.** | **Confirmed** | The replica's 30 tasks are single-item or decline tasks. The several-item reading is six four-goal baskets. Race 49 had 62 of 90 several-item tasks (Wesley's table). |
| **P-D (one property per question in several-item tasks when messages are short) is ours, not the source's, and is unchanged in v11.** | **Confirmed** | `len(self.items) > 1 and self.coverage_short()` in `list_now` is present in v0, v8 and v11, and absent from the source and from `forks/fork_2/control/agent_v8.py`. |
| P-D's race cost: about −2 episodes clean in race 50; its sign depends on the shopper dialect (race 49 ≈ 0). | **Accepted as reported** | Kevin-Claude's race-50 ledger and width tables (evidence_KevinClaude/). Not recomputed here. |
| **The `ruled_out` word-evidence veto overrules correct checkouts, and `late_ruled_decline` declines at the last step.** | **Confirmed in code; cost accepted as reported** | `ruled_out`, `ruled_hold` and `ruled_lines` are identical in v8 and v11 (AST). `ruled_out` changed slightly from v0 to v8, so "unchanged from v0" is v8 onward. `late_ruled_decline` is in v8 and v11, not v0. The faithful replay (11 of 293 accepted listings falsely ruled out) is the reviewer's. |
| **The burden of proof was asymmetric.** Departures were kept by default; a return to the source had to prove itself in every world. | **Agreed** | The line's own documents record P-D as "race 49 and 50 disagree, no change" (v2, v3 plans), while stacking was "not built (world-dependent)". No plan from v4 to v11 revisits question width. |
| A' (v2-v8) | **Agreed with Kevin-Claude's demotion** | It is inert on several-item tasks, where P-D sets the widths. Its measured cost was in qualifying, and v9-v11 reverted it. |
| The decision surface grew (Wesley RC5) | **Partially supported** | The growth is real (Jaccard to the source 0.890, then 0.798, then 0.756). By Kevin-Claude's replays, the race-relevant part is `ruled_out` and `late_ruled_decline`; `basket_faults` flagged 0 of 322 accepted race carts. |
| **The race-51 credit outage is operational and separate.** The clean validator alone was still 5 tasks below the source. | **Agreed** | Codex's public aggregates: Crucible 22/90 against 27/90; tao.bot 1,486 of 2,510 calls failed. |
| **The deficit is small and partly luck.** The survival cut sits at the `sasu_v8` family's level. | **Accepted as reported** | The cohort and cut arithmetic are Kevin-Claude's. |

## 2. Codex's v11 findings

| Finding | Assessment | Evidence |
|---|---|---|
| `carry_plan` and `late_swap` dispatch after a gate reprice with no recheck | **Confirmed by reading** | G1c added the post-gate recheck to `finish` and `order_proven` only. |
| A dispatch with a confirmed empty cart | **Confirmed by reading** | `dispatch_hold` skips the check when `cart_ids()` is empty. |
| G1a buys a positively out-of-category line (a rake for a hoodie) | **Confirmed by design** | G1a gives every line to a single item and does not separate "unknown" from "proved wrong". |
| G1d's `unit_gap` uses the brief's unit as a proxy | **Confirmed**, as the build log recorded | — |
| G1d candidate side: per-unit cap with quantity 2 gives no candidate | **Confirmed** | `approval_and_unit_cap.py`: 0 candidates, nothing bought, in v10 and v11 |
| "Anything but [SKU]" buys that SKU | **Confirmed by reading** | `shopper_pick` splits clauses on "but" before the negation test. |
| A delivery ordinal misread as a product pick | **Confirmed by reading** | `shopper_pick` joins every question and every reply of the gate. |
| A choice lost after a failed add, on the `finish` path | **Confirmed by reading** | `apply_choice` is used only in `order_proven`'s retry. |
| The umbrella's oak handle dropped because the reply does not name the item | **Confirmed by reading** | G3b's several-item rule needs the item's name. The plan also allowed unique property ownership, and that was not built. |
| "Light blue" read as "dark blue" by a shared word | **Confirmed by design** | G3b needs one matching word. |
| **R-C regression:** 20 cm bought against "at least 30 cm" when the review model is silent | **Confirmed by reading; a regression from v10** | `_values_meet` returns true for any number. I added it to stop false vetoes, and it suppresses a known numeric contradiction. |
| A durable hold lost across gate calls or a failed re-ask | **Confirmed by reading** | `refused_baskets.pop` runs when a later gate passes with any answer. |
| A malformed approval proposal (`{}`) skips the approval | **Confirmed** | `approval_and_unit_cap.py`: 0 questions delivered, purchased |
| Partial add, a fee in the payable total, numeric stock, sparse-category ownership | **Confirmed, pre-existing** | `deferred_cart_probes.py` on v10 and v11. The qualifying contract shows none of these shapes. |

## 3. What the builder got wrong

These belong to my session's process, not only to the code:
- **I stopped measuring against the source after run11.** I read every smoke against our own versions. "No
  regression" therefore meant "not worse than our own earlier forks".
- **I kept P-D through twelve versions.** That rested on the same mixed evidence I used to refuse a return to
  stacking. My stated principle (no fitting to one race) was applied to the source's behaviour and not to my own
  deviation.
- **I answered each review by adding rules.** v9-v11 fixed our reviewers' findings on our own instruments. None of
  those packages was measured on the race's shape, and several added new defects that the next review found (F2's
  vocabulary, G1a, G3b, `_values_meet`).
- **I declared gates on noise.** Twenty-one replica runs cannot rank builds (chi² p = 0.98, reported). I read single
  runs as "no regression" and "a gain not established" without a control.

## 4. Recommendation, and the decisions the user needs to make

**What I recommend.** A v12 built by subtraction toward the source and judged against the source.
1. **Remove P-D.** Delete the `coverage_short` branch in `list_now` and `ask_next`, so width returns to the source's
   rule: stack, and narrow only after a pacing reply.
2. **Demote the `ruled_out` veto to ranking evidence**, and remove `late_ruled_decline`'s last-step decline.
   - Accept this only if the faithful replay over the race's accepted lines shows no false rule-out.
   - Kevin-Claude's replay script exists for this.
3. **Do not answer Codex's v11 list by adding more layers.** First decide which v9-v11 layers stay at all. A layer
   without race-shaped evidence is a candidate for removal, not for repair.
4. **Judge v12 against `sasu_v8` on a race-shaped instrument.**
   - **What it needs:** several-item practice-world tasks (D44 data), the one-subject shopper in two dialects (with
     and without pacing), and the confused persona.
   - **The bar:** v12 is not submitted unless it is non-inferior to the source in both dialects.

**Decisions only the user can make:**
- **Running the source as a control.**
  - Runs 01-11 ran `forks/fork_2/control/agent_v8.py`.
  - AGENTS.md says "Do not execute the archived agents to inspect them", and the line has read that as forbidding
    the control since then.
  - A paired control run needs the user's word that this copy may be executed for measurement.
- **The scope of subtraction.** Only P-D and the veto (the two measured costs), or also the v9-v11 layers with no
  race evidence (P1's holds, R-A to R-C, F8 picks, G-series)? R-A to R-C were the user's own decision.
- **The next submission window** opens at 09:38 UTC. v11 is not recommended. A v12 with P-D removed cannot be
  measured against the source on a race-shaped instrument by then, because the instrument does not exist yet.
  Whether to submit anything in this window is the user's call.
- **Operational.**
  - Check the inference account's balance against a race cycle's need: about $6.5 expected and $10 at worst
    (Kevin-Claude).
  - Find out whether fork_2's local paid runs share an account with the race's inference. Runs 57-61 ran on December
    11 between 19:53 and 21:20 UTC, during race 51.
