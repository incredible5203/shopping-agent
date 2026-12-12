# fork_2 `agent_v11.py`: build log

Kept by Kevin's session under the [agent_v11 plan](update-plan-agent-v11-2026-12-12.md). The working source `agent.py`
starts from v10's bytes (`6babc4a0…`). v8 stays the submitted version. v10 is not a candidate
([assessment](../../notes/review-fork2-v10-2026-12-11/assessment-kevin.md)).

**Spend.** The user approved the raise with the plan: D-F2-1 goes from $12.00 to $13.50. Spend is $11.9112, leaving
$1.5888 at the start. Paid runs fall under the user's standing approval of the paid evaluations an update needs.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run62-f2v11-subject-replica | 03:23-03:39 | Smoke on the bytes to freeze (`731d6dfa`, build `75dfb5576`): the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --store-variants subject_shopper`) | 835,888 | $0.3741 | **28/30**; held-back revealed 5/8; no call refused |
| run63-f2v11-basket4-subject | 03:23-03:32 | The same bytes: six four-goal baskets (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1`) | same | $0.0908 | 3/6 complete, **19/24 goals** plus 1 unjudged, none declined |

**Spend after run62-63.** $12.3762 of $13.50, leaving $1.1238.

## Plan items and their state

All judges ran on the working source. `checks/review_v10_cases.py` (new, G6) holds Wesley's v10 code-review
scripts and `codex_v10_probes.py` to this plan's outcomes: the working source passes 25/25, v10 0/25.
`review_v9_cases` stays 23/23.

| Item | State | Judged by |
|---|---|---|
| G1a a line never removed for want of an owner | Built: one item owns every line (`line_items`); in a several-item basket an untied line is reported once (`stray_told`), never zeroed | `stray_false`, `stray_finish` (v8's outcomes); the "Hoodies" control |
| G1b v8's count fix first | Built: `mend_quantities` falls back to `fix_counts` when the cart tool cannot set a count | `additive_qty` buys 1 unit |
| G1c one check at every dispatch | Built: `dispatch_hold` before every loop buy, whatever the steps left (hold twice, then close through `finish`); `bare_finish` honours a recorded refusal; `finish` and `order_proven` recheck after the gate, and `order_proven` honours a recorded refusal | Probes A1 (declined; the valid control bought) and A2 (declined) |
| G1d the ten-times rule on unit evidence | Built (below) | Probe B: a same-unit cap holds; `unit_budget` (dollars against cents) still buys |
| G2a the shelf-offer rewrite | Built: `_offer_step` (a telling step about the item's products) and `BARE_ASK` (a question with no subject) | `offer_step`, `two_choose_steps`; the cola cases of `review_v9_cases` |
| G2b the approval by role | Built: `APPROVAL_MSG` (an approval verb whose object is the order, basket, cart or picks, or a pronoun for them); `ORDER_ASK` removed | Probe F3 (the address question as written, the approval separately); `approval_twice` (one approval) |
| G3a picks | Built: a positive id, ordinal or two own title words among the offered listings; a negated clause excludes; no-preference never picks; the pick kept on retry (`apply_choice`) | `pick_stopwords`; probe D (p-h1); `f1_choose` (p-h2) |
| G3b grounding at the gate | Built, polarity at the gate only (below) | `value_ground` (28 of 30 kept, below); `gate_value_drop_loop`; probe F6; C-V3b; `p2_silent` |
| G4a a hold released only by a yes | Built: the deferral is kept, the re-ask's reply read at once | Probe C3 (declined); `reask_last_round` (the refusal read); the R-B probes unchanged |
| G4b consent after deferral words | Built: `deferred()` | `defer_hold` (every mixed reply buys) |
| G4c `silent_check` | Built, narrowed further (below) | `silent_loop`, `silent_veto` (2 vetoes, the controls); C-V3a declines |
| G5 | Built: the order-stage reserve, the approval bound to the total, unknown gate calls and failed sends, MB/s, D2's room | `reserve`; probes C1, C2a, C2b; `units`; `proven_room` |
| G6 | Built: `review_v10_cases`, `step_wordings` | — |

## Where the build departs from the plan's wording, and why

**G1d: the evidence is the brief's budget unit.**
- **The rule built.** The exemption applies only when the budget is not stated in a minor money unit: cents,
  pence and the like (`MINOR_UNIT`).
- **Why.** A cap stated in cents cannot be a larger unit than the prices, so a total ten times over it is over the
  cap. A cap in dollars, or with no unit, keeps v8's rule.
- **The reason for this proxy.** The store's own money unit is rarely stated in its records, so the plan's "the
  store's prices do not use" test has nothing to read.

**G3b: polarity at the gate only.**
- **What happened.** Applied to the interview's grounding too, as the plan said, it dropped recorded true needs in
  `heard_named`. Shoppers reveal with emphatic negations: "I'm after crystal and nothing else", "I won't settle for
  anything but track lights", "the bit I won't let slide".
- **The attempt.** A list of emphatic forms (`GROUND_ONLY`) cut the drops from four to one, but not to zero.
- **What is built.** The rule stays at the gate, where F6 and W5 arise and the replies are short approvals.
- **Two inferred readings are still dropped at the gate.** "gender: boys" from "for my son" and "pack type:
  multipack" from "the 2-pack" state no word of their value. Grounding cannot verify an inference.

**G4c: a veto needs a genuine contradiction.**
- **What `need_holds` alone left.** It still vetoed "50 inches or more" against 55, "1 litre" against 1000 ml,
  "large" against L, and "male" against men.
- **What is built.** The veto also needs:
  - no number on either side (numeric needs are `need_holds`' job);
  - no shared value word after the size letters and gender forms (`GROUND_SIZES`, `GROUND_IRREGULAR`). "Unisex"
    never contradicts.

**G6: `step_wordings` found five offers the trigger missed.** "Tell the shopper their options …", "… the available
sneaker options …", "… the options found …". `_offer_step` now does two more things:
- it matches item words in singular form;
- it reads "the/their/available/found options" with no other noun as a product offer. "Gift-wrap options" still
  does not match.

All 55 recorded offer wordings are placed, and none twice.

**G5: D2's room.** The choose step needs one step for its message, one per cart call and one for the buy, so
`len(picks) + 2` steps.

## The gates before the smoke

- **Every offline check passes on the working source, 43 in all.** That includes `review_v9_cases` 23/23,
  `review_v10_cases` 25/25 and `step_wordings`. `lead_allocation` stays 23/32 and 23/32, `settle_replay` 2/2,
  `d123_replay` gains 7, and `decline_other` gives 6 (v8 6).
- **The build gate first failed on team identity.** The string `'child'`, in G3b's irregular-plural table
  (`'children': 'child'`), matches another team's agent name. That entry was removed. The gate then passed:
  - 835,888 bytes, SHA-256 `731d6dfa20f6e757e1e12ed7fddcbac6e905ac320eddc7cfa4c42370991707bb`;
  - no security fault, identity finding, team identity or explanatory text;
  - structural Jaccard 0.756 against `sasu_v8`; team check at most 0.0126.

  The checks the removal could touch (`hearing_layer`, `heard_named`, `review_v10_cases`) were rerun, and all pass.

## The smoke on the bytes to freeze (gate 3), read against the baseline

Both parts ran on the exact bytes, as the plan requires, with caps that refused no call.

| Measure | v11 (run62, run63) | v10 (run57, run59, run61; run58, run60) | v8 (run53, run56) |
|---|---|---|---|
| Correct of 30 | **28** | 28, 24, 27 | 26 |
| Held-back revealed | 5/8 | 6, 3, 6 | 3/8 |
| Basket goals of 24 | **19** (+1 unjudged) | 18, 20 | 16 |
| Baskets declined | 0 | 0, 0 | 1 |

**Per task.**
- **The pack-type cola `t-6fd2a792df` is correct for the first time in any fork_2 run.** Pack type was revealed.
- **The two losses carry no v11 mechanism in their traces.** No `dispatch_held`, pick, `silent_check`, basket fault
  or approval event appears. Both are the plan's ranking with a decoy in front:
  - `t-4c419a2ae3`: "sleeves or style";
  - `t-0040fbe66b`: "max upload speed or maximum download speed".

**Gate 3: no regression against v8 or v10.** A gain on the correct count is still not established. One run's
spread is about 2 tasks.

## Frozen

The bytes are frozen as `agent_v11.py` ([record](agent_v11.json)):
- **Label:** "U12 (v11 plan: the v10 reviews' fixes G1-G6)".
- **Build commit:** `49e33edaa`, as the record gives it. The source bytes are unchanged since `75dfb5576`.
- **Size:** 835,888 bytes.
- **SHA-256:** `731d6dfa20f6e757e1e12ed7fddcbac6e905ac320eddc7cfa4c42370991707bb`, the bytes run62 and run63 measured.
- **Gate report:** `dist/gate-v11.json`.

Next: Codex's and Wesley's reviews. v8 stays the submitted version. The budget has $1.1238 left.

## After the reviews (race 51)

`train` v2 (v8) was eliminated in race 51, and `sasu_v8` was ranked first. Codex, Wesley's Claude session and
Kevin's Claude session reviewed the race gap and these bytes. The assessment is
[assessment-kevin.md](../../notes/review-fork2-v11-2026-12-12/assessment-kevin.md).

**What it means for this log's gate-3 reading.** "No regression against v8 or v10" compared fork versions only.
`sasu_v8` was not in the smoke, and the instrument has no several-item race-shaped task. The reading says nothing
about the race.

