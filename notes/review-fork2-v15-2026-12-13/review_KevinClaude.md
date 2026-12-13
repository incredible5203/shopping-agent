# Review of fork_2 v15 (Claude review)

**Written.** December 13, 2026, about 08:05-08:55 UTC, revised after a fact-check about 09:20 UTC, by Wesley's Claude session (marked `_KevinClaude`).

**For.** The user, for the v15 submission decision before race 53's qualifying closes at 19:00 UTC, and Kevin's
builder session. It also answers the four questions in the v15 build log.

**The request** (translated): "fork_2 was updated to v15. Review it. Analyse whether the earlier defects were removed,
whether the fixes created new errors or degraded existing functions, and what is still missing."

**What was reviewed.**
- `forks/fork_2/agent_v15.py` (`55c7c4ab…`, 786,938 bytes, frozen) against `agent_v14.py` (`b20147dc…`) and the
  source, `control/agent_v8.py`.
- The [v15 plan](../../forks/fork_2/update-plan-agent-v15-2026-12-13.md), the
  [build log](../../forks/fork_2/build-log-agent-v15.md), `analysis/v15-build/`, and the smoke runs run72 and run73.
- [Kevin's assessment of the v14 reviews](../review-fork2-v14-2026-12-13/assessment-kevin.md).
- The public harvests of races 49-52.

**How.** A review workflow ran four lenses, each checked by an adversarial verifier who rebuilt most numbers
independently (each verifier names what it only read, such as three of the six changed suite checks):
- G1 in the code;
- the smoke and its attributions;
- what G1 should do in a race, and the pre-registered judge;
- what is still wrong, including an offline trace of the endgame defect.

Only verified or corrected figures are used here. The scripts and outputs are in [evidence_v15/](evidence_v15/): one
folder per lens, plus its `-verify` folder. No paid call was made. The source was read as text only. Offline probes
loaded fork versions with no model. One suite re-run wrote a bytecode file into the repo, which was then deleted
(section 6). A separate fact-check then compared this document, claim by claim, with its evidence.

**A parallel review.** Kevin's Claude session wrote
[v15-review_KevinClaude.md](../review-fork2-v15-kevinclaude-2026-12-13/v15-review_KevinClaude.md). The two reviews
agree on:
- G1's code;
- the `t-6fd2a792df` correction;
- G1-4's band;
- the endgame defect being open.

They differ in six places:
- **The endgame defect.** This review traces one of its two shapes, by fixture and signature, to the fork-only
  `pick_swap` (section 7).
- **The endgame cost.** That review gives "cost about 2 runs"; this one about 1 shared-validator run (sections 7
  and 10).
- **The race judge.** That review calls G1-1 to G1-3 good judges; this one finds G1-1 and G1-2 sensitive to
  mechanisms G1 does not touch, and G1-3 dependent on the cart reader (section 5).
- **What the smoke shows of G1's cost.** That review says the predicted cost "did not appear in the smoke"; this one
  finds the replica cannot show it (section 3).
- **`t-3254025544`.** This review finds a source-shared statement hold, not the unsplit "X or Y" (section 3).
- **Two deciders on one line.** That review proposes one arbitration between the cart review and `pick_swap`. This
  review proposes removing the executed swap instead (section 9).

## 1. Summary

| Question | Answer |
|---|---|
| **Was the targeted defect removed?** | **Yes, at its cause.** G1 returns the shopper-message budget to the source. <ul><li>The order-only reserve is back.</li><li>The choose-stage gate is gone from its three call sites.</li><li>`keep_messages`, `gate_due`, `gate_prompt`, `set_cart` and `run_cart` are now AST-identical to the source.</li><li>Nothing unreachable is left, and nothing that was not the gate's was removed.</li></ul> `make_g1.py` reproduces the bytes. The build gate, the team check and `source_similarity` pass when re-run. Of the 46 offline checks, 40 give v14's output and the 6 that change are all budget or gate decisions. |
| **Did G1 create errors or degrade functions?** | **No code defect.** Every behaviour change is the source's, apart from one inferred, small interaction with the fork-only `refusal_stands` (section 2). <ul><li>The smoke's 26/30 against v14's 29/30 is within run-to-run variance (p = 0.25); code could account for at most the two unmeasured continuations.</li><li>Every changed episode parts at a sampled reading of the request, on byte-identical requests.</li><li>G1's measured local effect is the intended one: +3 property questions over 36 episodes, choose-gate messages 2 → 0, unused messages 1 → 0.</li></ul> The two real costs are small and are the source's: <ul><li>the rare choose-stage message that drew a requirement: a gate message in race 52 (`t-ab4b7d1c62` 5CAQAg) and a late model-sent message in race 51 (`t-36bbeb0166` 5E2LP6);</li><li>in worlds with four or more messages, a freed slot can become a held question rather than an interview question.</li></ul> |
| **The build log's and plan's attributions** | **Four need correcting** (sections 3 and 5.1). <ul><li>`t-6fd2a792df`: the plan's input carries no free-message count, so G1 has no part in the first question; its share through the later messages is about zero by inference, not measured.</li><li>`t-3254025544`: the loss is a source-shared statement hold that fails on a paraphrase, not an unsplit "X or Y".</li><li>The plan's race-52 case `t-fa91401549`: not a choose-gate message, but most likely a choose-stage reserve that G1 does remove.</li><li>The question gain is +3, not +1.</li></ul> |
| **The end-stage reserve (Q2)** | **No exposure found.** <ul><li>The 1,408 recorded briefs hold 150 choose-stage steps, 4 order-stage steps and 0 end-stage steps.</li><li>In races 49-52 no declined run was graded `process_requirement_missed`. None of the 110 passing declines of races 50-51 sent a message in its last three steps, and no `train` run ending without a purchase sent an end-stage message in races 50-52.</li></ul> |
| **The race judge G1-1 to G1-4 (Q4)** | **Not yet fit to judge** (section 5). <ul><li>**G1-1** counts unused messages that G1 cannot touch: step-starved runs and order reserves the source also keeps. v15 would fail it in race-51 conditions even if G1 works fully.</li><li>**G1-2** is borderline for v15.</li><li>**G1-3** is a code tripwire whose count breaks with a cart reader that cannot see `hold_item`.</li><li>**G1-4**'s ±3-point band is about one null standard deviation (chance failure 28-45%).</li><li>The measure scripts and the P2 tool repairs they depend on are not committed, although the plan requires it before a submission.</li></ul> A noise-calibrated replacement is proposed: the lost-slot task count LS (field null −5 to +6; v0 0, v8 +10, v13 +13). |
| **G1's expected race effect** | About **+2 passes** in race-52 conditions, if `t-fa91401549` is in its reach, and 0 to +1.0 if not. That is close to race 52's 2-3-run survival gap, but inside one race's noise. |
| **What is still missing** | <ul><li>**The endgame defect is open, and one of its two shapes is now traced.** `pick_swap` (D1, fork-only since v4) swaps the line on the model's checkout call while keeping `tail()` steps. When the model reverts it, the first real checkout lands on the last step. In race 52 that signature ended both runs of `t-2a1f5b1683` with no order; both runs of `t-d2d6d53579` show the same swap and revert, but their checkouts were accepted. Public data cannot show whether code or the model made each swap. An offline fixture reproduces the mechanism in v8, v13, v14 and v15 but not in v0 or v3. Its race-52 pass cost is about 0-1 run. The emptied-cart commit (`E49`) traces to no fork code.</li><li>**The instruments (P2) are not repaired.**</li><li>**Interviewer defects shared with the source:** a reply to a multi-property question settles every property it named.</li><li>**Queued fork-only items:** `PLAN` rule 2 and `spread_text`, F1's loose fallback, the key-name assumption, and V1's completion.</li><li>**200 fork-only items remain** (v14: 208). None has a demonstrated race gain.</li></ul> |
| **Recommendation** | <ul><li>**v15 is fit to race.** The submission is the user's decision.</li><li>**Before the submission:** commit the race-measure scripts and the P2 repairs, and restate the judge (section 9, R1).</li><li>**v16:** remove `pick_swap`'s executed checkout-time swap, which is source-ward (R2), weighed against D1's replica rescues.</li></ul> |

## 2. G1 in the code

**The diff carries exactly the plan's items.** It removes 56 lines and adds 5: `keep_messages`' two lines, and three
`gate` and `gate_prompt` lines rewritten to the source's form (the plan expected only the first two).
- **Reproducible.** `make_g1.py`, run on a copy of v14, gives v15 byte for byte.
- **Five functions now equal the source** (AST): `keep_messages` (including `again`, `room` and `held`), `gate_due`,
  `gate_prompt`, `set_cart` and `run_cart` ([out/touched_vs_source.out](out/touched_vs_source.out)).
- **Four touched functions still differ, but only by older fork layers.** `gate`, `call_reply`, `code_gate` and
  `code_gate_text` carry:
  - the order-stage refusal memory;
  - the `code_gate` fallback;
  - `order_proven`;
  - `sound_end`.

  None of this came from G1.

**Nothing left behind, nothing extra removed** ([evidence_v15/g1-code/](evidence_v15/g1-code/)).
- **What was removed had no other reader.** `cart_empty`, `shelf_offer_text`, `SHOW_STEP`, `gate_due('choose')` and
  the choose entries of `gate_ok` were read only by removed code.
- **Their helpers keep other callers.**
- **What `'choose'` remains** is the source's: the BRIEF text, the process reading and the ledger line.
- **No `gate('choose')` call is left.** Every remaining call passes `'order'` or `'end'`.

**`call_reply` is intact.**
- **What was removed.** The last `elif` of an `if/elif` chain, whose condition has no side effects.
- **What a cart call now does.** One made before the first item goes straight to `carry_out`, as in the source.

**The budget's readers are the source's.** Every reader of `msgs_free`, `reserve` and `held` is source-equal except
`Loom.turns`, which adds only loop caps; its `msgs_free` test (`agent_v15.py:13893`) is the source's
(`control/agent_v8.py:12628`). The source-equal readers include:
- `ready_to_ask`;
- the interview;
- `late_question`;
- `list_now`;
- `first_moves`.

The fork-only code that reads the budget only spends messages; it never holds them back.

**Behaviour changes. The first three are the source's; the fourth is an inferred interaction with the fork-only
refusal layer:**

| Change | Where it shows | Cost |
|---|---|---|
| Choose-stage steps are left to the model's reading of the ledger | 150 of the 154 recorded process steps are choose-stage | **Small.** On race tasks where the fork sent a pre-cart message that was not a property question (that script's proxy for a gate message), it had more process misses than `sasu_v8`, not fewer: race 51, 9 vs 5; race 52, 8 vs 5 (Kevin's Claude session's `choose_gate_tasks.py`). A gate message drew a held-back requirement in 1 of race 52's 10 gate runs (`t-ab4b7d1c62` 5CAQAg). In race 51 a late model-sent choose-step message did so once (`t-36bbeb0166` 5E2LP6) |
| The middle question can be narrower: with one more free message it is no longer the last free one, so it names 2 properties instead of 3 | 3 replica tasks (cross-replay) | None measured; a third label in a middle question is the least likely to be heard |
| In worlds with 4 or more messages, a freed slot can become a held question (`held = 1`) instead of an interview question | not in races 50-52, whose budgets were 2-3 | None measured. The judge should not assume one more question per freed slot there |
| `refusal_stands` ("no message is left to ask again") can be reached a little more often, on tasks with both a choose step and an order approval | inference only; no local brief has both | Small; belongs to the endgame work |

**The local smoke shows G1 acting as built.** Over the 36 replica and basket episodes:
- property questions 105 → **108**;
- choose-gate messages 2 → 0;
- episodes leaving a message unused 1 → 0.

## 3. The smoke and the build log's attributions (question 3; question 1 is answered in section 2)

**No v14-to-v15 outcome change is caused by a G1 defect.**
- **Where the episodes part.** All five changed episodes part at the first or second trace event: the
  forbidden-step reading, the brief, or (basket 6) the item-budget reading.
- **The requests there are byte-identical.** Only the sampled outputs differ. Every model call runs at temperature 0,
  and outputs still vary on identical requests. Of 99 plan requests that recur byte-identically across the recorded
  runs, 78 give a different parsed plan.
- **The reverse replay.** v14's code on v15's recording reproduces 28 of 30 replica episodes and 5 of 6 baskets
  exactly. That settles G1's share at zero for `t-3254025544`, basket 2 and basket 6.
- **The cola task and `t-fa3dff6e42`.** They part upstream of G1, and G1 then changes their second question. The v14
  continuation was never run, so G1's share there is about zero by inference.

**26/30 against 29/30 is within run-to-run variance.**
- **Paired by task:** v14 wins 3, v15 wins 0 (p = 0.25), or 2-0 (p = 0.5) with the unjudged order counted as correct.
- **Across 28 pairs of v10-v15 replica runs:** paired tasks differ by 3.39 on average (range 1-7). About 8 tasks are
  unstable.

**The build log's stop-condition table, corrected:**

| Goal | Build log | This review |
|---|---|---|
| `t-6fd2a792df` (the cola) | "Indirect at most": the plan's input "now shows three free messages instead of two" | **G1: none in the first question; about zero after it, by inference.** <ul><li>The plan prompt carries no free-message count. Its `COUNT` is `max(msg_limit − msg_used, list_cap())` in listing mode, 12 under v13, v14 and v15.</li><li>The first question differs because the brief, sampled on an identical request, gave a different "ask first" text, and because the plan model itself reorders labels on identical requests.</li><li>The gate message G1 removes drew the held-back need 0 of 13 times on the subject shopper, but that shopper answers property-free messages generically by design (see "What the replica cannot show"); the older shopper gave it 3 of 22 times.</li></ul> |
| `t-3254025544` | The "X or Y" value is not split | **A source-shared statement hold that fails on a paraphrase.** <ul><li>v15 carted the correct Pepsi listing (pack type: single, labelled correct 36 times).</li><li>At checkout, `unstated_need`, identical to the source, held it, because "single" does not literally state "one can" or "one bottle". `unstated_need` already splits "X or Y".</li><li>The model then swapped to a listing with no pack-type key (request not met).</li><li>The hold fires only when the sampled brief drops the clause ", not a multipack", whose negation switches it off. It fired in v15's run alone of 8 runs. It fires once per item, so the line the model swapped in was never checked against the same requirement.</li></ul> G1: none |
| `t-fa3dff6e42`, `t-dea5de2a48` | Unjudged, most likely correct | **Agreed**, with one slip in the log. Both orders are same-name, same-price siblings of labelled-correct listings. The jam case rests on one label, and the validated rule abstains on `p-cc114a0802db`, so it does not "meet the task's validated rule". v14's `t-fa3dff6e42` run sent no gate message (the gate found the step done) |
| Basket 2 (gained) | v15 bought three goals right, as v13 did | **Variance**, reproduced exactly by both replays. v14's decline there came from `pick_swap` undoing the cart review's fix (section 7), which v15 still has |

**Two more record points:**
- The log's "interview questions 108 vs 107" counts v14's two gate messages as questions. The real gain is +3.
- The plan names `review_v9_cases` as a check that encodes the gate, but it errors on both builds
  (`AttributeError`), so it measured nothing. Only `process_steps` and `choose_told` exercised the choose role.

**What the replica cannot show.** The subject-shopper replica answers any property-free message generically, unless
its exact text was recorded three or more times. It therefore cannot measure what a dropped shelf-offer or gate
message would have revealed, in either direction. In the real qualifying record a shelf listing on the cola task did
draw "pack type: single". So G1's cost through that message is unmeasured locally. It is not shown to be zero; judge
it on race data.

## 4. The end-stage reserve (question 2)

**v14 reserved `choose + max(order, end)`. The end term never acted:**
- 1,408 recorded briefs: 150 choose-stage steps, 4 order-stage steps, 0 end-stage steps. In none does the end stage
  raise v14's reserve above v15's.
- Races 49-52, every agent: `process_requirement_missed` is never assigned to a declined run. None of the 110 passing
  declines of races 50-51 sent a message in its last three steps.
- No train run ending without a purchase sent an end-stage message in races 50-52.

**Caveat.** Race requests are not published (`query` is null), so a race end-stage step is excluded only by
behaviour. The source leaves the end stage unreserved too.

## 5. What G1 should do in a race, and the judge (question 4)

### 5.1 The expected effect

**What G1 can reach in race 52** (the 27 train runs with a choose-gate message, an unused message, fewer property
questions than every `sasu_v8` run of the task, or a process message in the last slot;
[evidence_v15/race-judge/](evidence_v15/race-judge/)):

| Kind | Runs | G1 reaches it? |
|---|---|---|
| A choose-gate message before the first cart write (none in the template question form; 3 asked about properties in other words) | 10 | Certainly |
| `t-fa91401549`, both validators: the last message went to a choice explanation after the cart was set | 2 | Most likely (below) |
| A slot left unused where both source runs asked a question with it (B*) | 7 | Possibly. Not purely the reserve: v0, with the source's budget, shows 3 such runs in race 50 |
| An order-stage message the source also sends (`t-315f89e286` "Doug" ×2, `t-813a707cb8` ×2, `t-7579c75f8b` 5FRa6j) | 5 | No |
| A slot the source also leaves unused | 3 | No |

**`t-fa91401549`, corrected.**
- **Not a choose-gate message.** That gate cannot fire once the cart holds a line, and here the cart was set at step
  19 and the message sent at step 23.
- **The likelier reading.** The BRIEF process text is byte-identical in the source and every fork version, and the
  source sent no such message. So the request most likely carried a choose-stage step:
  - v13 reserved a message for it;
  - the gate stayed silent at the first cart write;
  - the model later sent the step itself from the ledger.
- **The same pattern in race 51.** In `t-36bbeb0166`, one train run sent the step before the cart write and its
  sibling run sent it after.
- **So G1 removes that reserve,** and this case, the largest lost-slot loss of race 52, is most likely within its
  reach. `sasu_v8`'s third question there heard "white", and both its runs passed.

**The expected effect** is about +2 passes per race-52-like race, with `t-fa91401549` counted: +1.8 to +2.7 under a
re-ask yield model, +2.0 under the source's own yield on those tasks. Without it: +0.0 under the source's yield, +0.1 to +1.0 under
the re-ask model. In held-back requirements heard, the effect with it is a shift of about +2.2 to +3.3 task-paired
points, about one null SD (0.8-1.2 SD; section 5.2).
- **Most freed slots** fall on tasks nobody passes, or on runs that already heard everything.
- **Two risk cases** go the other way: `t-ab4b7d1c62` in race 52 and `t-36bbeb0166` in race 51.
- **Where it acts.** 27 of the 33 target runs of races 51 and 52 (the A and B* runs, and `t-fa91401549`) are in
  two-message worlds.

### 5.2 The pre-registered measures

| Measure (plan) | Noise and specificity | Verdict |
|---|---|---|
| **G1-1** runs leaving a message unused, at most `sasu_v8` + 2 | <ul><li>The source-dialogue null is narrow: SD 1.0-1.4 runs; 1-2 of 41 field agent-races fail.</li><li>But it counts what G1 cannot touch: in race 52, 3 of train's 10 unused runs are slots the source also leaves; in race 51, 6 of 14 are step-starved runs that sent no message at all.</li><li>v15 would read +5 to +9 in race-51 conditions regardless of G1.</li></ul> | **Not specific.** Keep as a report |
| **G1-2** property questions within −2% of `sasu_v8` | <ul><li>Fine for the source (null SD 0.24-0.71%).</li><li>v15's expected value in race 52 is −1.9% to −0.2% with `t-fa91401549` freed and −2.4% to −0.7% without; in race 51 it is about −3%, because of zero-message tasks.</li><li>The field check is close to circular: the "sasu-like" agents were picked on this very quantity.</li></ul> | **Borderline.** Compute per world, with zero-message tasks excluded |
| **G1-3** choose-gate messages before the first cart write = 0 | <ul><li>For the code gate it is true by construction.</li><li>The model can still send a choose-stage step from the ledger.</li><li>The count depends on locating the first cart write: a reader blind to `hold_item` turns v15's order-stage messages into about 4 false "gate" counts.</li></ul> | **A tripwire**, valid only with a world-complete cart-write map |
| **G1-4** held-back heard within ±3 points of `sasu_v8` | <ul><li>`sasu_v8`'s own two validators give a null SD of about 2.7-3.2 points on all runs, and 3.7-4.5 on one validator. So ±3 is about one SD: chance failure 28-45%.</li><li>v13, without G1, falls inside it by chance in 30-48% of resamples.</li><li>The frozen and corrected classifiers differ by 1-1.5 points.</li></ul> | **No power.** Report only, or use ±1.65 × the race's own null SD, or pool over three or more races |

**Further gaps in the judge:**
- **The pairing is inconsistent.** The text says "shared validator", but the race-52 baselines (10 vs 2; 393 vs 413)
  are all-run figures. On 5FRa6j they are 5 vs 1 and 196 vs 207.
- **No fallback** if race 53 has no shared validator (race 50 had none) or no `sasu_v8`.
- **Not committed.** The plan says the scripts are "frozen by commit before the submission". No G1-1 to G1-4 script
  exists in the repo, and the P2 repairs it depends on are not made (section 6).
- **G1's own predicted cost is not measured.** No measure tracks `process_requirement_missed` on choose-step tasks.
- **The endgame recurrence is not measured.** The v14 review's R2 asked for a measure of the calls left after the first end-time
  refusal, and for a `no_final_order` count.

**A noise-calibrated replacement (LS, lost slots).**
- **The measure.** Tasks where a train run asked fewer property questions than every `sasu_v8` run of the task,
  minus the reverse.
- **No classifier or cart reader needed.**
- **Its field null over 41 sasu-like agent-races:** −5 to +6, median 0. These agents were selected on property
  questions within 3% of `sasu_v8`, the same selection that makes G1-2's field check circular, so this null is
  narrower than an unselected field's: race 52's excluded XING, engineer and youth read +6, +13 and +14.
- **The fork's history:** v0 0 (race 50), v8 +10 (race 51), v13 +13 (race 52)
  ([r50](evidence_v15/race-judge/out/lostslot_null_r50.out), [r51](evidence_v15/race-judge/out/lostslot_null_r51.out),
  [r52](evidence_v15/race-judge/out/lostslot_null_r52.out); the 41-agent-race null in
  [ls_null.out](evidence_v15/race-judge-verify/out/ls_null.out)).
- **The bar.** Judge G1 by LS at or below the field maximum of the same race, with its kinds (gate, B*, order-stage,
  step-starved) reported apart.

## 6. The earlier defects: status in v15

| Defect or recommendation (source) | v15 | Evidence |
|---|---|---|
| Shopper-message budget: choose+end reserve and the choose gate (v14 review R1) | **Removed at its cause** | Sections 2-5 |
| Record corrections from the v14 reviews (assessment) | **Made** (`8ba780d04`) | E3 restated on the shared validator; the `silent_hold` scope; F1 firing less per (line, requirement) pair; run69's refused calls (Haiku loop calls, not Sonnet); `d123_replay`'s dependence on the runs present |
| The endgame defect: 4 race-52 runs with no final order (R2 / P1) | **Open.** Not traced in the repo; this review traces one shape (section 7) | No fixture or trace is committed after the freeze |
| The instruments (R3 / P2): the `hold_item` cart reader, the reply classifier, empty-table failures, schema-derived roles | **Open** | `field_divergence.py` still has no `contents_lines` reader (last changed in race 51). `field_silent.py` still exits 0 on empty tables. Roles still come from a name table |
| F1's loose value-only fallback (text and facts tests) | **Open, queued (low)** | `silent_on` unchanged |
| The key-name assumption in `need_holds`, `need_stated`, `prop_pairs` and `ruled_out`'s shelf test | **Open** | unchanged; no race loss measured |
| "X or Y" not split in `silent_on` and its search (fork-only, D3) | **Open, low** | <ul><li>No heard race requirement in races 49-52 carried a real "X or Y" value: the 1,876 unique requirement replies show only templates and cross-references.</li><li>2 replica tasks.</li><li>Not the cause of `t-3254025544` (section 3).</li></ul> |
| `PLAN` rule 2 and `spread_text` | **Open, queued** | <ul><li>Never-listed held-back properties favour the source in races 50-52: pooled 51/23 tasks.</li><li>Races 50-51 are confounded by P-D.</li></ul> |
| V1's completion (`cart_sound`, `proven_picks`) | **Open, queued** | unchanged |
| The cart review and `pick_swap` deciding one line | **Open** | Section 7. Better solved by removal than by an arbitration layer |
| M1 refit (P3) | **Open** | `analysis/m1` unchanged since the race-52 pre-registration |
| The suite writes bytecode into the repo | **Open (hygiene)** | `run_checks.sh` and `full_suite.sh` call `python3 -I` without `-B`, and three checks start child interpreters without it. This review's own suite re-run created one `agent_v15.cpython-312.pyc` (08:22 UTC), which its agent then deleted |

## 7. The endgame defect: one shape traced to `pick_swap`

**What race 52 showed.**
- **The four runs.** They ended at the step limit with no final order, after the store refused the finishing call
  with a requirement change.
- **Fork-specific.** `no_final_order` is 4 of 180 runs for train against 4 of 3,960 for every other agent-run in the
  race (one-sided Fisher p = 0.0002), though from 3 tasks only. Refused first end calls with 0 steps left: train 3 of
  30, `sasu_v8` 0 of 29, the field 1 of 585.

**What it is not.** The step accounting is the source's:
- `tail()`, `finish_keep()`, `left()` and `rushed()` are source-identical;
- every step limit in `_Limits` matches the source; only call and cost limits are added;
- the first executed end call falls in the last two steps about equally often for train and `sasu_v8` (24 vs 25 in
  race 52; pooled over races 50-52, 26 vs 25 at exactly 0 left).

So a new reserve is not the remedy. Both lines search until the end.

**Shape 1: a code swap at checkout, then a revert by the model** (`t-2a1f5b1683`, both runs. Both runs of
`t-d2d6d53579` show the same swap and revert, but their checkouts were accepted, at 50/50 and 48/50, so no order was
lost there).

*The mechanism.*
- `pick_swap` (D1, fork-only since v4) runs on the model's checkout call whenever more than `tail()` + 1 steps are
  left. It keeps only `tail()` steps: 1, or 2 when an order-stage message is still due (`agent_v15.py:2109-2111`,
  `12871-12891`; `swap_line` adds first, then drops). With `tail()` = 1, as in the fixture, it fires with 3 or more
  steps left.
- The model then often puts its own line back, at two more writes.
- The first executed checkout moves to the last step, where a refusal leaves nothing.

*The fixture* ([endgame_fixtures.out](evidence_v15/remaining/out/endgame_fixtures.out)): one item, cheapest pick,
50 steps, 44 used.
- In v15, v14, v13 and v8, the code spends steps 45-47. After a scripted revert, the first checkout runs at 50/50, is
  refused, and no order is placed.
- In v3 and v0, which have no `pick_swap`, the first checkout runs at step 46 with 4 steps left. It is refused the
  same way, and the second checkout, at step 47, places the order.
- With 3 steps left, v15 swaps and leaves 0 even without a revert; v0 leaves 2.

*In race 52.*
- All 4 add/drop swaps in the hanging-planter shop were reverted, at about 4-5 steps each. Race bodies do not show
  which side made a cart write, so their attribution to `pick_swap` rests on the signature, the timing and the
  fixture, not on a trace.
- The swapped-in listing was a tabletop planter on a "hanging planter" request. That fits a proof by key that ignores
  the kind of item.
- The `sasu_v8` run with a near-identical trajectory (5Et5W6: the same searches from step 15 to 38, and the same two
  listings examined at steps 43-44) checked out at step 45, the step where train shows the add/drop signature.

*Locally.* 27 `pick_swap` moves in runs 53-73. The model reverted 15 of them. In v14's run69, basket 2 flip-flopped
between jogger and pullover until the step limit and declined.

*The invalid design assumption:* "a code action at checkout that keeps `tail()` steps is free, because the next
finishing call goes through and the model keeps the change". Both premises fail across worlds:
- on `t-2a1f5b1683`, race 52's store refused the first finishing call of every run, train's and `sasu_v8`'s alike;
  on `t-d2d6d53579`, where it did not, the same swap and revert cost steps but no order;
- the model reverts about half of the swaps.

*The cost and the gain.*
- **Race 52.** About 0-1 shared-validator run: the source's twin run also failed `t-2a1f…`.
- **The replica record.** `swap_counterfactual.out` (runs 42-67, before v14's smoke) counts 6 rescues and 0 harms by
  empirical labels, on two cheapest-pick tasks (`t-b47de9595e`, `t-32cbbe307e`), plus 5 unjudged swaps on
  `t-a9bf915ffc` ([swap_counterfactual.out](../../forks/fork_2/analysis/v14-candidates/out/swap_counterfactual.out)).
  That count is an upper bound. It also predates run69, where the same `t-32cbbe307e` swap undid the cart review's fix
  and basket 2 declined (section 3).
- **No demonstrated gain.** `t-b47de9595e` was also right without `pick_swap` (v3) and wrong with it (v7).

**Shape 2: a commit on a cart emptied just before** (`t-427b025a79`, `t-88b1a1a9da`, both in `w-0a1d…`).
- **No fork code does it.** Replayed with scripted model calls (fixture F-B), v0, v3, v8, v13, v14 and v15 behave the
  same: none adds, empties or blocks anything, and each lets the `E49` commit through.
- **No fork path writes an empty whole-cart list.**
- **The likely cause** is the model's own cart-then-empty, at the two steps a refused decline needs.
- **Cost.** At most 1 shared-validator run (`t-427b…`); `sasu_v8` failed `t-88b1…` on both validators.

**Other fork-only endgame paths show no signature, locally or in race 52:** `sound_end`, `order_proven`,
`cart_basket`, `rebuild_cart`, `trim_surplus` and `refusal_stands`.

## 8. Other shortcomings found

**1. The bundled-question settle** (shared with the source).
- **The rule.** After any reply that is not a pacing ("one at a time") reply, whether or not it names a requirement,
  `settle` marks every property of a list of three or fewer as asked (`list_short`, `agent_v15.py:7992` =
  `control/agent_v8.py:7483`).
- **What breaks it.** The qualifying shopper answers one subject per message: in the qualifying record, "packaging
  type" blocks a following held-back property 24 of 26 times. So a decoy in the lead silences every property behind
  it, and none is asked again. Race shoppers differ. They state the property at position 2 or 3 in 27-34% of stacked
  requirement replies, so a no-requirement reply there mostly means that no listed property is held (Curlew2
  comparison, A1).
- **On the cola task it decides all 12 subject-shopper runs.**
  - "Pack size" was heard in all 5 runs where it led a message, and in none of the 7 where it sat behind another
    property.
  - "What pack size would you like for the cola?" alone revealed it 15 of 15 times.
- **Its race weight is unmeasured.** The capture-path re-ask that would address it was refuted on race data (the
  Curlew2 comparison), so this stays a recorded defect, not a candidate.

**2. The literal statement hold** (shared with the source). `unstated_need` reads the words after a property in the
request as the value to match literally. When those words are a gloss of the named value ("one can or one bottle" for
"single"), a record that states the named value reads as silent. The hold is also one-shot per item (`agent_v15.py:6085`), so
the line the model swaps in after it is never checked against the same requirement.
This is seen on the replica only.

**3. The inventory.** 200 fork-only items remain:
- 64 changed functions, 96 added, 4 removed;
- 33 constants added and 3 changed.

No item has a demonstrated race gain. The 8 budget and gate items with a measured cost are gone. Two cost candidates
remain:
- D1's executed swap (section 7);
- the `PLAN` rule 2 group (14 items, confounded).

## 9. Recommendations

**R1. Before any v15 submission (the plan's own condition):**
- **Commit the race-measure scripts and the P2 repairs:**
  - the `hold_item` cart reader;
  - pacing by pool spread and cross-reference requirements in the reply classifier;
  - a loud failure when a world yields no purchase, no cart write or no message;
  - a print of orders read per world.
- **Restate the judge:**
  - LS per kind as the primary G1 measure, against the field maximum of the same race;
  - G1-2 per world with zero-message tasks excluded;
  - G1-3 as a tripwire with a world-complete cart-write map;
  - G1-4 as a report, frozen and corrected side by side, or at ±1.65 × the race's null SD;
  - all runs as the primary pairing, the shared validator as secondary, and a fallback if race 53 has no shared
    validator or no `sasu_v8`.
- **Add two measures to the same race:**
  - **The endgame.** `no_final_order` runs, refused first end calls with 0 steps left, and swap-then-revert sequences
    before the first end call.
  - **G1's predicted cost.** `process_requirement_missed` on tasks where v13 sent a choose-gate message.
- **Correct the build log:**
  - the `t-6fd2a792df` and `t-3254025544` causes;
  - the question count (+3).
- **Correct the plan.** The `t-fa91401549` mechanism is not a choose-gate message, and it is most likely within G1's
  reach. `review_v9_cases`, which the plan's offline judge names as encoding the gate, errors on both builds and
  measured nothing.

**R2. v16: return `pick_swap`'s executed swap to the source.** Leave the cheapest-pick rule to the ledger and the
model, as the source does.
- **What it removes.** The traced last-step checkouts. It also removes the "two deciders on one line" conflict
  (basket 2) without adding an arbitration layer.
- **What it may cost.** Some of D1's replica rescues on cheapest-pick tasks. The qualifying margin (26-27 of 30
  against 17 needed) covers that.
- **How to judge it:**
  - by the endgame measures of R1;
  - by the replica swap counterfactual re-run on the v16 smoke;
  - on `t-b47de9595e`, `t-32cbbe307e` and `t-a9bf915ffc` in particular.
- **If the replica cost proves larger.** The alternative is to keep the swap only when it leaves the steps a refused
  finish needs. That is a narrower change to D1's step accounting, not a new layer.

**R3. Then continue to subtract, one change per version:**
- the `PLAN` rule 2 group, judged on never-listed held-back properties, pooled over races;
- V1's completion;
- F1's fallback rule.

Record the two source-shared interviewer and hold defects (section 8), but leave them alone until a race-shaped
judge exists.

**R4. Hygiene.** Run the suite with `-B` (the runners and the three child launches). Clean up `agent_v*.pyc` after
builder runs.

## 10. Corrections to my v14 review

1. **The endgame cost.** "2 shared-validator runs" should read **about 1** (`t-427b025a79`).
   - `t-2a1f…` would most likely have failed anyway: train never displayed the correct listing, and the source's
     near-identical run (5Et5W6) failed.
   - `sasu_v8` failed `t-88b1…` on both validators.
2. **The cause candidate.** "`sound_end`" should read **`pick_swap`** for the first shape (section 7). The second shape
   traces to no fork code.
3. **"94 against 65 cart writes before the first checkout."** This does not reproduce under a defined window. In the 5
   steps before the first executed end call it is 162 against 128; the field ranges 95-222, and train ranks 2nd of 23.
4. **`t-fa91401549`.** I left the attribution open. It is most likely a choose-stage reserve with a model-sent late
   message (section 5.1), so G1 most likely reaches it. Public data cannot settle it.

## 11. What this review ran

| Where | What |
|---|---|
| [out/touched_vs_source.out](out/touched_vs_source.out) | v15's touched functions against the source (AST) |
| [evidence_v15/g1-code/](evidence_v15/g1-code/), [-verify](evidence_v15/g1-code-verify/) | scope and orphan scans, `call_reply`, budget readers, the end-stage tally, the gate, team check, `source_similarity` and the 46-check re-runs (run with `-B`; three child launches still wrote one `agent_v15` .pyc, since deleted; section 6) |
| [evidence_v15/smoke/](evidence_v15/smoke/), [-verify](evidence_v15/smoke-verify/) | per-task outcomes for v10-v15, the reverse replay, the cola and `t-3254025544` traces, run-to-run variance, plan determinism, the replica shopper probe |
| [evidence_v15/race-judge/](evidence_v15/race-judge/), [-verify](evidence_v15/race-judge-verify/) | G1's reach in races 51-52, the expected effect, nulls for G1-1 to G1-4, LS |
| [evidence_v15/remaining/](evidence_v15/remaining/), [-verify](evidence_v15/remaining-verify/) | the status audit, the endgame census and fixtures F-A to F-C, `pick_swap` boundary and revert counts, the "X or Y" probes, the v15 inventory |
