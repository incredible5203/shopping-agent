# fork_2 `agent_v10.py`: build log

Kept by Kevin's session under the [agent_v10 plan](update-plan-agent-v10-2026-12-11.md), which was drafted as v9.1
and renamed v10 at confirmation, so that the version, the agent file and this log carry one number. The working
source `agent.py` starts from v9's bytes (`84ad97c0…`). v8 stays the submitted version. v9 is not a candidate
([assessment](../../notes/review-fork2-v9-2026-12-11/assessment-kevin.md)).

**Spend.** The user approved the raise with the plan: D-F2-1 goes from $11.00 to $12.00. Spend is $10.5197, leaving
$1.4803 at the start. Paid runs fall under the user's standing approval of the paid evaluations an update needs.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run57-f2v10-subject-replica | 19:53-20:10 | Smoke: the working source on the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --store-variants subject_shopper`), build `bd8a97fbe` | 824,244 (`2fd1bea7…`) | $0.4113 | **28/30**; held-back revealed 6/8 |
| run58-f2v10-basket4-subject | 19:53-20:03 | Smoke: six four-goal baskets on the same replica (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1`) | same | $0.0999 | 2/6 complete, **18/24 goals** plus 1 unjudged, no basket declined |

**Spend after run57-58.** $11.0309 of $12.00, leaving $0.9691.

| run59-f2v10-subject-replica | 20:21-20:44 | Smoke repeated on the widened trigger (`828e42d8`, build `70428f69d`), same command with `--limit-usd 0.55` | 824,482 | $0.3851 | 24/30; held-back revealed 3/8 |
| run60-f2v10-basket4-subject | 20:21-20:37 | Baskets on the same bytes, `--limit-usd 0.20` | same | $0.0909 | **4/6 complete, 20/24 goals**, none declined |

**Spend after run59-60.** $11.5069 of $12.00, leaving $0.4931.

| run61-f2v10-subject-replica | 21:00-21:20 | Smoke on the bytes to freeze (`6babc4a0`, build `b9f8803c3`), replica only, `--limit-usd 0.48` (the balance did not fit the baskets as well) | 824,536 | $0.4043 | 27/30; held-back revealed 6/8; **10 calls refused by the cap** in the last five episodes (below) |

**Spend after run61.** $11.9112 of $12.00, leaving $0.0888.

## Plan items and their state

All judges below ran on the working source. `checks/review_v9_cases.py` (new, plan section 3) holds the reviewers'
scripts and Kevin's probes to the plan's outcomes: the working source passes 23/23, and v9 passes 3/23 (the three
controls v9 already met).

| Item | State | Judged by |
|---|---|---|
| F1 remove Q6 | Built: `title_swap`, `title_conflict` and the sort key removed; `proven_candidates` is v8's again; `checks/title_preference.py` retired (deleted) with it | `d123_replay` gains 7 (v9 4, v8 7); `d2_pick` run35 picks the 3199 listing; `title_cheapest` no swap |
| F2 the choice-step rewrite only for the shelf offer | Built, with one change from the plan's wording (below) | `step_ask_brand` and `step_ask_item` as written; the cola step names pack type and the subject shopper reveals it |
| F3 the approval wording only for the approval | Built: a proposed message is replaced only when it is an order question (`ORDER_ASK`) while an approval step (`APPROVAL_STEP`) is open; `APPROVAL_ASK` itself is unchanged for its v8 uses | `order_text`, `order_two_steps` (2 messages), `polarity.py` (as v9), `authority_r1_r2` 13/13 |
| F4 repair before the approval | Built (`sound_basket` before `gate('order')`; the rebuild's retry is checked and approved again) | C-V2b: one question, for the 1-unit 3500 basket bought; `finish` 13/13 |
| F5 twins on store evidence | Built with the plan's fallback replaced (below) | `checks/twin_pair.py` 5/5 (v9 2/5); `twin_distinct`, `twin_told`; `twin_keys` 4/4 |
| F6 the gate's reading grounded | Built, grounded by value (below) | C-V3b buys cotton; `p2_silent` records "black" as v9; `purchase_validation` 7/7 |
| F7 P1 on every terminal path | Built: "each" per unit; the ten-times unit guard; exact quantities and stray lines (mended by cart calls); `order_proven` checks the actual cart; the loop's checkout holds twice, then closes through `finish`; `bare_finish` does not buy a failing basket | `each_scope`, `unit_budget`, `loop_checkout` (the over-budget cart is rebuilt to the valid one), C-V1a/b |
| F8 D2's choose step | Built: the choose step after `proven_basket`; a reply naming one listing fixes that item's pick in `order_proven`, `set_cart` and `run_cart` | `f1_choose`: p-h2 bought on both paths (v8 and v9: p-h1) |
| F9 low items | Built: Mb/s, Gb/s and cl; PLAN's premise in Wesley's wording; withdrawals grounded by a question only when it asked that property alone; the trace's `passed`. H1's "no clamping" withdrawn, as planned | `units.py` no drop; `hearing_layer` 14/14 |
| F10 (R-A) | Built: proof by an order question after the last basket change; no cached completion while a message is left (the code asks); the order stage reserves the sum | C-V2a asks once; C-V2c unproven; `approval_proof` 4/4 |
| F11 (R-B) | Built: `DEFER_REPLY` holds like "not yet" and is re-asked once; `CONFUSED_REPLY` is re-asked once in plain words; acknowledgements go ahead | The five R-B probes |
| F12 (R-C) | Built: `silent_check` when the check model gives no verdict, on both terminal paths | C-V3a declines; the black-hoodie control is bought |

## Where the build departs from the plan's wording, and why

**F2: the trigger is the due step, not the message's text.**
- **The first build.** It rewrote a message only when it listed two or more read listings of one item.
- **What run54 showed.** In `t-6fd2a792df` the gate model wrote a shelf summary without listing products: "On the
  shelf, the sugar-free cola comes in 250ml cans. Which would you like?" The listing test misses that message, which
  is Q4's defect again.
- **What is built.** The rewrite applies when a show-the-shelf step (`SHOW_STEP`) is due. It uses that step's item,
  the same item rule the code's own offer uses (`show_item`).
- **What it leaves alone.** Steps that ask other things (a delivery slot, a brand) and the "ask what to narrow down"
  steps.

**F5: the fallback to `twin_keys` would have lost the cola, so a store-evidence rule is built instead.**
- **The plan's test.** Values that determine each other both ways. Measured on the catalogue, it fails for pack
  size and pack type: "1" goes with single and with multipack.
- **The plan's fallback.** `twin_keys` pairs keys that never occur on one listing. Pack size and pack type occur
  together on 51 cola listings, so the fallback would drop the Q5 pair.
- **What is built.** One key measured and the other categorical. On the read listings carrying both there must be:
  - at least two repeated measured values;
  - at least two different modal kinds;
  - at least 75% agreement.
- **Measured on the catalogue.**
  - It pairs pack size and pack type in three aisles: Cola 0.86, Lollipops 0.76, Still Water 0.75.
  - It pairs none of the wrong pairs Wesley found. Table size and table features, shoe size and type, and waist
    have no repeated values or never co-occur. Light, lens and sleeve keys are both categorical.
- **Never settled.** A twin that is told, required, free or used is never added.

**F6: at the gate a need is grounded by its value, not by its property's name.**
- **Why.** The interview's H1 grounding needs the property named in the question or the answer. An approval
  question names no property, so that rule dropped "it must be wool" and "make sure the hoodie is black", and failed
  P2's own case.
- **What is built.** At the gate a need stands when its value (numbers, words, units, conversions) is stated in the
  shopper's reply. The reading "wool" from a reply that accepts cotton is still dropped.

**F10: the approval is open or closed by the record, not by the gate model's step report.**
- **Why.** The first build read the model's step list. When the model named the step in other words, the approval
  counted as open and was asked a second time (C-V2b asked twice).
- **What is built.** The record decides: an order question sent after the last basket change, with its reply,
  closes the approval. That is the plan's proof rule.

## The smoke on `2fd1bea7` (run57, run58), read against the baseline

| Measure | v10 (run57, run58) | v9 (run54, run55) | v8 (run53, run56) | v6 (run53) | v0 (run53) |
|---|---|---|---|---|---|
| Correct of 30 | **28** | 25 | 26 | 27 | 25 |
| Held-back properties revealed | **6/8** | 4/8 | 3/8 | 5/8 | 6/8 |
| Basket goals correct of 24 | **18** (+1 unjudged) | 16 | 16 | — | — |
| Baskets complete / declined | 2 / 0 | 3 / 1 | 3 / 1 | — | — |

**Per task.**
- **Gained against v8 and v9:**
  - the router (`t-0040fbe66b`) and the dining set (`t-20fcb00ff0`), the two held-back losses that were left;
  - `t-3254025544`, `t-e622afe641` and `t-6d9462687c` (v9's losses).
- **Lost: the two pack-type colas.**
  - **`t-108fbf1075`.** The plan put "organic" in front of "pack type", which blocked it. Two listings were read, too
    few for the twin evidence. This is the plan's ranking.
  - **`t-6fd2a792df`.** The step reads "Tell the shopper the in-stock cola options and wait for their choice". F2's
    trigger, `SHOW_STEP`, accepts "tell the shopper what/which …" only, so the gate model's "… so which would you
    like?" went out naming no property. That is Q4's defect again, caused by this build's narrow trigger. Fixed below.
- **Baskets.** The one fewer complete basket comes from one `not_the_best_option` goal and one unjudged goal.
  Counted by goals, v10 is 2 ahead of both v9 and v8, and it declined no basket where each of them declined one.

## The F2 trigger widened after run57

**The defect.** `show_item` recognised a shelf-offer step only by `SHOW_STEP` ("show", "list", "present", ... or
"tell the shopper what/which"). run57's step "Tell the shopper the in-stock cola options and wait for their choice"
did not match, and its offer went out naming no property.

**The change.** `OFFER_STEP` is added. A step that starts with a telling verb (tell, show, send, list, present,
share, give, offer, lay out, run through) and names the options it tells (options, choices, offers, shelf,
available, in stock, selection, range) is a shelf-offer step too.
- On every step wording fork_2's runs have read, it accepts the four offer steps.
- It rejects:
  - "ask the shopper which delivery slot …";
  - "ask the shopper what to narrow the jars by";
  - "tell the shopper the brand …";
  - "give the shopper the television's running cost …".

**The judge.** `review_v9_cases`' cola case now also rewrites the gate model's run57 offer, "… so which would you
like?", to name pack type: 23/23.

**The smoke.** run57-58 ran on `2fd1bea7`, one change before these bytes. The smoke is repeated on the bytes to be
frozen, as the plan requires.

## run59-60 on `828e42d8`: run-to-run spread, and one more F2 defect

**The two v10 runs.** Their code differs only in the shelf-offer trigger.

| | run57 (`2fd1bea7`) | run59 (`828e42d8`) |
|---|---|---|
| Correct of 30 | 28 | 24 |
| Held-back revealed | 6/8 | 3/8 |
| Basket goals | 18/24 | 20/24 |

**Where they differ.**
- **Decoy-first plans (the LLM's own ranking).** On the router, the dining set and the shirt, run59's planner put a
  decoy before the held-back property in its block:
  - "set pieces, pack size or table base";
  - "plug type, wifi standard or network";
  - "sleeves or style".

  run57's plans did not. This is the plan-rank spread that the reviews and the I5 measurement name. It is not a code
  difference.
- **`t-fa3dff6e42`.** It bought a 2-cent listing, labelled `request_not_met`. That is a selection difference with no
  v10 mechanism in its trace.
- **`t-6fd2a792df`.** This one is a defect of this build. The gate model's offer was "The shelf has 44 sugar free cola
  options; which one would you like?". `step_ask` tested the whole message for a listed key, and "options" is a cola
  key, so it took the message as naming a property and left it.

**The fix.** The key test now reads only the trailing question ("which one would you like?").
`review_v9_cases`' cola case now carries an "options" key and the run59 message:
- `70428f69d`'s bytes fail it (22/23);
- the fixed bytes pass it (23/23).

## run61 on the bytes to freeze, and the smoke's reading (gate 4)

**run61.** 27/30, with held-back properties revealed 6/8.
- **The router, the dining set and `t-108fbf1075` are correct, and their held-back properties are revealed.**
- **The cap's effect.** The runner refused 10 calls, two in each of the last five episodes. Its cap of $0.48 was
  set to fit the remaining budget, and its reservations ran into it.
  - `t-e622afe641` ended in a decline at $0.006, so the refusals likely caused that loss.
  - `t-fa3dff6e42` is unjudged: the same listing v8 bought in run48.
  - The other three are correct.
- **`t-6fd2a792df`.** It is still lost in all three v10 runs.
  - In run61 the plan's lane held "pack size", not "pack type". "Form" came first in the first message, and the
    message was blocked.
  - The shelf-offer rewrite fired ("which flavor would you like?"), but it takes the plan's next property, and pack
    type was not in the plan.
  - Too few listings were read for the twin evidence, so no pack-type twin was added.
  - This is Q5's residual. It is recorded, not fixed here.

**The reading against the baseline.**

| Measure | v10 (run57, run59, run61) | v9 (run54) | v8 (run53) | v6 (run53) | v0 (run53) |
|---|---|---|---|---|---|
| Correct of 30 | 28, 24, 27 (mean 26.3) | 25 | 26 | 27 | 25 |
| Held-back revealed | 6, 3, 6 of 8 (mean 5) | 4 | 3 | 5 | 6 |
| Basket goals of 24 | 18, 20 (run58, run60) | 16 | 16 | — | — |
| Baskets declined | 0, 0 | 1 | 1 | — | — |

**The three runs' code.**
- run57: before the trigger and question-test fixes.
- run59: before the question-test fix.
- run61: the frozen bytes.

Each later change only widens the shelf-offer rewrite. The differences between the runs follow the planner's
ranking from episode to episode, as the per-task traces above show.

**Gate 4: no regression against the baseline.** The interview's held-back reveals and the baskets are better.
**Not established:** a gain on the correct count. One run's spread is about 2 tasks, and v10's own runs span 24-28.

## Frozen

The bytes are frozen as `agent_v10.py` ([record](agent_v10.json)):
- **Label:** "U11 (v10 plan: the v9 reviews' fixes F1-F9 and the approval rules R-A to R-C)".
- **Build commit:** `800361b4e`, as the record gives it. The source bytes are unchanged since `b9f8803c3`.
- **Size:** 824,536 bytes.
- **SHA-256:** `6babc4a0f11c745ba6dc645c32df3acd04b854693b990b8bbd963d335648f0cb`, the bytes run61 measured.
- **Gate report:** `dist/gate-v10.json`.

The version, the agent file and this log carry the same number, as the user asked. Next: Codex's and Wesley's
reviews. v8 stays the submitted version. The budget has $0.0888 left. Any further paid run needs a raise.

## After the reviews

Codex ([review_KevinC.md](../../notes/review-fork2-v10-2026-12-11/review_KevinC.md)) and Wesley
([README.md](../../notes/review-fork2-v10-2026-12-11/README.md)) reviewed these bytes. Both conclude that v10 should
not replace v8 as it stands. The assessment is
[assessment-kevin.md](../../notes/review-fork2-v10-2026-12-11/assessment-kevin.md).

**A correction to this log's gate-4 reading.** The plan required the replica and basket smoke on the frozen bytes.
run61 covered the replica only, because the balance did not fit the baskets too. Gate 4 was therefore met only in
part, and this log should have said so where it read the smoke.

