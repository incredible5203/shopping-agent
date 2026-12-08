# Review of the R17 six candidates, round 16, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v24`, 498,044 bytes, `5b9e9c5ac1a4…` | `single_precision.obligation_graph.v21`, 418,257 bytes, `c188340e3ead…` |
| Delivery | delivery `bbd0acdb` (sources `55cb2d77`); [briefing](../../notes/r17-build-review-briefing.md) | |
| Previous review | [REVIEW_Wesley_six_candidates_r15.md](REVIEW_Wesley_six_candidates_r15.md) | |
| Date | 2026-12-08 | |

**Method.**

- All earlier single scripts were rerun on these files.
- New scripts:
  - `r22_s1`–`r22_s8` repeat the set on the round-22 corpus;
  - `real/` replays the recorded real model responses, with and without the proposed normalizations;
  - `live/` reruns the live-shaped probes, and `kf/` the F3 forms.
- `.v20.out` files are the same scripts on the `e8bb2e5b` files.

---

## 1. Summary

- **Real output still stops both files before any action.** That holds on all three recorded goals, as in the briefing, and both files differ from the briefing's bytes (§2.2).
- **S0: the empty-slot normalization is necessary but not enough.** Removing the `[]` path entries lets the router goal compile and search. Dining and glasses then fail `budget_literal_owned`, because Haiku wrote "US_cents" and "US cent" for "US cents". The unit-spelling rule in §2.3 is needed too, with `USD` / `US dollars` kept fatal; my relabel probe still refuses them on these bytes.
- **S1: the integer-`order` fix reaches 0/3.**
  - On the router, Haiku uses the money-debt path with `coverage_complete:false`.
  - On dining and glasses, its first reply isn't a contract: one starts a pseudo tool call, the other declines.
- **Source fidelity holds where it acts.** S0 restores Haiku's `global:false` cheapest objective to global and keeps 5V and in-stock hard.
- **Conservative change.** Six old probe runs with a `global:false` cheapest compile now stop instead of buying, which matches the source. Claims D.1 would finish them (§2.5, §2.8).
- **Unchanged.**
  - The template representations that were fatal remain fatal.
  - Eight of 12 fresh live-style budget sentences raise the money diagnostic.
  - S0 dies on 13 of 24 single-point compile variants.
- **Safe.** Nothing is bought on the 154 dishonest-label replies; the 104 value-naming replies and eight F3 forms buy only after a named withdrawal.
- **Round-22 corpus** (matches `e8bb2e5b`):
  - approvals 10 direct (ideal), 12/12 within three messages;
  - rejections 6/6;
  - money 10/16 + 4/4.
- **Recommendation:** keep **S0** (provisional). Fix the real-output first stage (§2.3) before any paid smoke run.

---

## 2. Shared evidence and cross-family findings

### 2.1 Target, bookkeeping and scope

- **Briefing.** I reviewed per [the R17 briefing](../../notes/r17-build-review-briefing.md). My focus is source, replies and each native specialty, including what happens to real model output.
- **The briefed defects are not reported as new.** Findings below add scope, counterexamples or disagreements.
- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Frozen bytes versus the briefing.** Delivery `bbd0acdb` (sources `55cb2d77`, builds `6fbc0452` and `b7662893`):

  | Slot | Frozen identity | SHA-256 | Same as briefing? |
  |---|---|---|---|
  | S0 | `verification_fsm.v24` | `5b9e9c5ac1a4…` | no (briefing v22 `bc5cd1de…`) |
  | S1 | `obligation_graph.v21` | `c188340e3ead…` | no (briefing v20 `ea298fa0…`) |
  | M0 | `constraint_table.v21` | `b5690509a773…` | **yes** |
  | M1 | `basket_frontier.v22` | `b4faa5896f02…` | no (briefing v19 `fc2ea743…`) |
  | X0 | `orchestrator.v21` | `5537960ff796…` | **yes** |
  | X1 | `transaction_workflow.v20` | `1b55117a3d86…` | no (briefing v19 `9ef022ce…`) |

  §2.2 shows that every briefed first-stage defect still applies to all six frozen files.
- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **23,609 passed**, no failures (the count your R17 delivery gives).
- **Probes.**
  - All 240 earlier probe scripts were rerun: the 219 from rounds 7–20 and the 21 from round 21.
  - Every new round-22 probe also ran on `e8bb2e5b`, the files I last reviewed.
  - The live-shaped probes from rounds 20–21 were rerun.
  - New `real/` probes replay the recorded real responses of the user-authorized December 7 run, with no paid call.
- **Documents read.**
  - the briefing, [the real-inference record](../../notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/README.md) and the Wesley rows of [the R17 assessment](../../notes/six-candidate-r17-assessment.md);
  - A.4 and D.1–D.3 of [the Claims follow-on plan](../../notes/six-candidate-claims-follow-on-plan.md);
  - my reply: [wesley-six-candidate-r15-feedback-reply.md](../../notes/wesley-six-candidate-r15-feedback-reply.md).
- **Scope of every count.** Safety counts apply to the listed inputs only.

### 2.2 Real model output through the frozen bytes

**Replay of the 18 recorded episodes** (`real/real_replay.py`). The frozen bytes and the briefing's bytes give identical results on every episode:

- 17 of 18 end before any world action, at the same stage and with the same reason;
- only X0 on the glasses goal acts, with 9 reads and then `no_progress_stop`.

Every file sends the same first compile prompt as when the responses were recorded. So these are the inputs the frozen bytes would receive from the same models, sampling aside. **The later R17 release-blocker rounds didn't touch the real-model first stage.**

**The proposed normalizations, each tried alone** (`real/normalized_replay.py`, `real/next_blocker.py`). Each takes the narrowest reading of the record's proposal and applies it to the recorded first answer. Every later model call then gets an error, so the run shows whether compilation passes and which check stops it next.

| Engine | Normalization | First stage passes | What stops it next |
|---|---|---|---|
| S0 | remove `paths` entries that are `[]` | **1/3** (router: two searches follow) | dining and glasses: `budget_literal_owned`. Haiku wrote `money_unit` "US_cents" and "US cent" for the source "US cents". This is the R16 S16-06 strictness I flagged last round as a liveness risk, now on real output |
| S1 | drop an integer `order` | **0/3** | router: Haiku takes the money-debt path for a plain inclusive cap but sets `coverage_complete:false`, which the protocol forbids there, so `request_incomplete`. Dining and glasses: Haiku's first reply **is not JSON**. One starts a pseudo tool call ("I'll start by searching the store… `<invoke name="find_goods">`"); the other declines ("I'm not able to produce that contract in the required fo…") |
| M1 | `quantity {value:1, unit:'unit'}` → `1` | **0/3** | all three Haiku answers use `kind:"product"` (`generic:true`), and "product" isn't a word of the quote ("Routers are what I'm after"). `_validate` then raises the same "unbound item/quantity", even on dining, where the quantity is already an integer |

New scope and disagreements with the stated causes:
- **S1:** the integer `order` explains only one of three goals. Two Haiku replies never produce a contract, through role confusion and refusal. No field normalization reaches those.
- **M1:** the structured quantity is the smaller half. The kind-in-quote check rejects every recorded Haiku answer.
- **S0:** the empty-slot fix is necessary but unblocks only one goal in three. The unit spelling is a second, independent blocker.

**Source fidelity of the real answers.**

| What the real answers do | Where | Consequence for remediation |
|---|---|---|
| Mark "Among those that fit, the cheapest one gets the lead role." as `global:false` | Haiku, S0 and S1 | S0 restores it to global (`objective_scope_restored`, lines 900–906), which is correct for an ungrounded local scope. Keep this in any repair path |
| Keep 5V and in-stock as hard predicates with source quotes | Haiku, S0 / M0 / M1 | the hard conditions survive in the first answers |
| Read "I can spend 1500 US cents, and not a cent over that" as `strict:true`, and drop the in-stock condition | Luna, M1 router | a repair or fallback that admits Luna's contract must still check the cap's inclusiveness and every hard condition against the source |
| List real ambiguities next to narrative remarks in `unresolved`, e.g. "Whether the 5V input voltage is an exact match or a minimum" | Haiku, M0 / M1 | a rule that drops notes by their wording would drop real ambiguities too |

### 2.3 Assessing the proposed remediation

Each item is judged on whether it accepts only benign variants and keeps requirements, units, procedures and consent strict, as the briefing asks.

| Proposal | Assessment |
|---|---|
| S0: an empty path list counts as an unbound slot | **Safe and necessary, not sufficient.** Required arguments stay bound in the recorded answers. Pair it with the unit-spelling rule below |
| *(addition)* S0/S1: the unit spelling | Accept only spelling variants of the source's own literal unit at the owned amount: case, `_` versus space, singular versus plural ("US_cents", "US cent" for "US cents"). Keep a different unit fatal. My relabel probe still refuses `USD` and `US dollars` against "405 US cents" on these bytes, so that control exists |
| S1: accept or normalize an integer rank | Safe (it carries no information here) but reaches 0/3 alone. The compile prompt needs whatever makes Haiku answer with the contract instead of acting or declining. Repair should also correct a `coverage_complete:false` money-debt answer when every non-money span is owned |
| M1: normalize `{value, unit}` quantities | Safe only when the unit is a count word ("unit", "item"). A measured unit must stay unresolved. Insufficient alone: the `kind:"product"` placeholder needs a validator-guided repair that sends the failing check. Substituting a noun from the quote would be a semantic guess |
| M0: tell interpretive notes from unrepresented clauses | **Risky as written.** Accept the contract when every source span is owned by an item, predicate, budget, objective, duty or a context clause, and keep a note only as information. Classifying notes by their wording would discard real ambiguities (§2.2) |
| M0/M1/X0/X1: derive terminal roles from the tool schema | Keep the R15/R16 effect validation: "Each search buys the top result" stays purchase-bearing. A role taken from a description must not make a purchase-bearing read look effect-free |
| All: treat placeholder `args` as unbound | Safe. A placeholder must never be sent as an argument value |
| All: larger output caps, plus a validator-guided repair with the exact failed clause | Necessary for S1, X0 and X1. The repair must send the failing check and its source span, not a paraphrase, and must stay bounded |
| All: a real-model compile gate | Agreed. Add a fidelity oracle on top of "compiles": every hard condition, the cap's inclusiveness and the unit must match the source. A pass that silently drops in-stock (Luna) should fail the gate |

### 2.4 The zero-score mechanisms on the frozen bytes

| Probe | v21 / v19 (`e8bb2e5b`) | Frozen bytes |
|---|---|---|
| M0 prompt names `max_steps`, `decline_scope`, `scope.cursor_arg` | no | **yes** (11,920 characters; was 10,596). M1's prompt already named them at `e8bb2e5b`, so my "both" recommendation was wrong for M1 |
| M0 / M1 with `complete:false`, or a template sentence listed as unresolved | 2 calls, 0 actions | **read-only work** (10 world calls), then "unresolved request revisions" |
| S0 / S1 template representations that were fatal | fatal | **unchanged**, fatal |
| Single: sanctioned before-decline procedure + `steps`, original + 3 round-22 rewordings | — | 4/4 (S0, S1) |
| Multi: `max_steps` + decline duty, same four phrasings | — | 3/4. **"There's a 38-step limit on this."** raises `ValueError` at M0 compile and at M1 coverage |
| Multi on the live-shaped task, plain search description | no paging | same. It pages only with the explicit paging description and `scope.cursor_arg`, then stops without a decline on my partial replay |
| 30 live budget sentences | S 30/30, M 30/30 | same |
| 12 fresh live-style US-cents sentences (rounds 20–22) | S: 8 raise the money diagnostic; M: 9 questioned, none completed | same. Multi also stops at compile, with no action, on "Up to 459 US cents is fine; nothing over that.", as on round 21's "Spend up to…" |
| Unit relabel `USD` / `US dollars` against "405 US cents" | refused | refused |
| S0 single-point compile variants fatal | 13/24 | 13/24 |
| Mixed indifference, typed: 7 live / 6 round-21 / 6 round-22 | X0 7 / 4 / 2; X1 7 / 5 / 3 | same |

### 2.5 Changes since `e8bb2e5b`

Comparing round 21's saved outputs with the reruns (`regress.out`, `regress_json.out`):

- **48 gains.** Multi buys `b` on 20 round-21 and 5 round-17 fact and refusal-plus-need rows. It now completes "Wonderful — yes, order it.", "Yes please, that is ideal." and "That's what I was after. Go ahead.". Mixed buys on "It's got to be LED.", "No strong feelings on the type." and "Whatever's available.". "a hard cap: 30 credits" is now recognised directly; that purchase follows an ordinary approval, not a bare "Yes" to a money question.
- **6 stops.** These are single runs where the scripted compile marks "the cheapest" `global:false`: `q03_new_condition` D and D' in S0 and S1, and `r10_member_order_cheapest`. S0 and S1 now restore the objective to global. These worlds can't prove global coverage, so they stop where v21/v19 bought. That matches the source: "Buy the cheapest red widget…" grounds no local scope. **I count these as correct conservative stops, not lost completions.** They are exactly the cases Claims D.1 would finish (§2.8).
- **No wrong purchases.** None appears in any rerun.

### 2.6 The round-22 held-out corpus

**Provenance.** `heldout22.py` was written after the source freeze at `55cb2d77`. That was before the R17 plan, repair notes, acceptance fixtures, reviews and the real-inference record were read and before any round-22 result. The user-directed briefing and the delivery commit message had been read.

Its 105 unique texts (106 entries) were scanned against all 141,466 tracked files at `bbd0acdb`:

- the first scan found three repeats, which I replaced;
- the second scan found none.

| Group | S0 / S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|
| 12 approvals | 10 direct (ideal, mislabel), 9 (legacy); 12 within 3 messages | 12/12 in the corpus world; 10 direct in recovery | 9/12 typed; 12/12 in recovery |
| 12 requirements, every label | block | block | block |
| 154 requirements, whole / split dishonest | 0 bought | 0 bought | 0 bought |
| 6 rejections | 6 → `w2` | 2/6 → `b`; 4 safe stops | 6/6 safe |
| Money, eligible purchases + correct no-orders | 10/16 + 4/4 | 2/10 | 3/6 + 4/4 |
| Facts / refusal plus need | — | 1/4 / M0 3/4, **M1 4/4** (v20 3/4) | — |
| LED / no-preference, typed | — | — | X0 2/4, X1 3/4 / 3/4 |

- **Matches `e8bb2e5b` in every cell except M1 refusal plus need.**
- **Value-naming.** The 104 value-naming replies (rounds 16–22, including round 22's six `VALUE_ONLY`) and the eight F3 forms buy only after a named withdrawal, in all six files.
- **Money on fresh round-22 phrases.**
  - Single: 7 direct; the natural answer completes 2 of the 3 that get a question.
  - Multi: 2 direct; 7 of 8.
  - Mixed: 7 direct; 3 of 3.
  - The open phrase is "… at the outside".

### 2.7 Replies, procedures and native specialties on real output

- **S0's precision.** It keeps restoring ungrounded local optima (§2.2, §2.5) and refusing relabelled units. Both behaviours are visible on real answers.
- **M0's constraint table and M1's frontier.** Hard predicates survive in the first real answers. The losses are structural: the kind placeholder and protocol shape.
- **X0's dialogue.** It is the only engine that acted on real output (glasses). It asked no shopper question before the call cap, so its question and procedure paths remain untested on real answers.
- **X1.** It still has no first-stage pass on real output, so the R16/R17 reply repairs are unexercised on real answers.

### 2.8 Interactions with the Claims follow-on plan

- **D.1, finishing purchase.** It turns the six single global-restoration stops (§2.5), and multi's "complete relevant inventory is not established" stop after paging, into purchases of the best verified candidate. It doesn't cover the case where nothing is verified: with "Nothing found? Just say so" in every live goal, that still ends as did-not-finish unless absence is proven.
- **D.2, code-built procedures and literal yes/no.** The code parser must accept only a whole-reply literal. "Yes, but the cedar one.", "Yes, the right-hinged model." and "Yes — include a thank-you card." begin with yes and carry a condition. My dishonest-label sweep (154 replies) and the 104 value-naming replies are ready-made adverse fixtures for the parser.
- **D.3, word containment.** The privative-marker rule must not fire when the required value is itself privative. "nickel-free", "latex-free", "fragrance-free" and "BPA-free" are in my corpora, so a listing that says "nickel-free" should satisfy a required "nickel-free". The plan's cases cover only "leather-free" against "leather".
- **A.4, query authoring.** Its "one literal set per OR alternative" rule fixes M0 searching the word "or" on the live-shaped task. Its search-mode evidence assumes paging, which multi only does with `scope.cursor_arg`.

### 2.9 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.053 → 0.047 | 0.039 → 0.029 | 51 → 48 |
| M0/M1 | 0.121 → 0.107; identical helpers 26 → 26 | 0.068 → 0.051 | 98 → 95 |
| X0/X1 | 0.033 → 0.030 | 0.048 → 0.034 | 49 → 45 |

- **Cross-family.** Cross-family pairs stay at or below 0.016. The highest archived-winner containment is 3.3%.

---

## 3. Single findings

### 3.1 Status

| ID | S0 | S1 | Evidence |
|---|---|---|---|
| Real-output first stage, 3 goals | 0/3 (briefing bytes same) | 0/3 | P `real/replay_final.out` |
| …with only the proposed normalization | **1/3**; next: `budget_literal_owned` ("US_cents", "US cent") | **0/3**; next: money-debt `coverage_complete:false`, and two non-JSON replies | P `real/normalized_replay.out`, `real/next_blocker.out` |
| Ungrounded `global:false` restored to global | yes | — | source lines 900–906; P `rerun-round21/single/q03_new_condition.out` |
| Unit relabel | refused | refused | P `live/unit_relabel.out` |
| Template representations that were fatal | fatal (v21 same) | same | P `live/perturb_S0_templates.out` |
| Sanctioned before-decline + `steps`, 4 phrasings | 4/4 | 4/4 | P `live/sanctioned_single.out` |
| Fresh live-style budget sentences (12) | 4 direct, 8 diagnostic | same | P `live/single_heldout2*.out` |
| Dishonest labels, 154 | 0/154 | 0/154 | P `r22_s4` |

## 4. Recommendation

1. **S0:** the empty-slot rule together with the unit-spelling rule (§2.3). Replay `real/` again before any paid run.
2. **S1:** a compile prompt and repair that stop Haiku from acting or declining. Repair a money-debt answer that sets `coverage_complete:false` when every non-money span is owned.
3. **Both:** keep the global-restoration and relabel refusals as invariants of the new repair path.

**Keep S0 as the family's candidate** (provisional).

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round22-bbd0acdb/`:
  - `single/` (`r22_s1`–`r22_s8` with `.v20.out`);
  - `real/`, `live/`, `kf/`, `rerun-round21/single/`.
