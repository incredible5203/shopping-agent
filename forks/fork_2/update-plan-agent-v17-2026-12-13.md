# fork_2 update plan: agent v17 (approved, December 13, 2026)

Kevin's session.

**Status: approved; built without VR and frozen as `agent_v17.py`; the reviews come next.** The approval
(translated): "I approve the v17 plan draft. Start the build." The reviews come after the freeze.
- **VR failed its pre-registered race judge** (section 1, "The judge": "the race replay's heard half"). With 20
  steps left it moved 10 passing orders in race 51 and 23 in race 52 off accepted listings. VR was included "judged
  so that it cannot add harm" ("The principle" below), so it is removed, and v17 is DF + V1c + SR. The details are
  in the [build log](build-log-agent-v17.md).

The history of the draft:
- **The first draft.** The instruction (translated): "Keep v16 as the submission candidate, and write a v17 update
  plan draft that includes the problems the next updates must deal with." That draft (`7fa2705cf`) proposed DF alone.
- **The user's question** (translated): "Shouldn't v17 update the other eight queue items too, not only the decline
  fill?"
- **The answer in this session.** Of the eight:
  - three are ready agent changes (V1's completion, the `silent_hold` guard, the `silent_on` value rule);
  - two wait for data (the `PLAN` rule 2 group for race 53; the basket brief for a trace);
  - three are not agent changes (records and a direction).
- **This revision** (translated): "Revise the v17 plan draft to include the `silent_on` value rule."
- **The approval** came with the build instruction above. The draft was `301b1c743`.

**Where it comes from.**
- [The assessment of the three v16 reviews](../../notes/review-fork2-v16-2026-12-13/assessment-kevin.md).
- The v14 and v15 review assessments.
- [The race-53 pre-registration](analysis/race53/preregistration-race53.md) with its v16 addendum.

**The starting point.**
- **v16** (`agent_v16.py`, `18a691d7…`) is the submission candidate: v15 (G1) + D1-out.
- **Race 53.** v16's race judge is pre-registered.

**The principle, and one departure from it.**
- **Unchanged.**
  - A change removes a defect seen in two or more worlds at its cause, or returns a fork-only departure that has a
    measured cost.
  - Subtract before adding.
  - A change whose pass effect is below one race's noise is judged on pre-registered mechanism measures.
- **The departure: four changes in one version,** by the user's decision. It stays judgeable because:
  - each change has its own pre-registered mechanism measure;
  - the two that act on the same path are judged together by one replay: DF and V1c on the decline path, SR and VR
    in `silent_hold`;
  - the two pairs act at different points of the episode: the decline, and the checkout's silent-line hold.
- **VR's evidence is weaker than the rule asks.** Its loose matches are seen in race 50's records (4 pairs) and in
  probes, with no race loss traced. It is included by the user's decision and judged so that it cannot add harm.

## 1. v17 = v16 + DF + V1c + SR + VR, and nothing else

### DF: the decline fill returned to the source

**What the fork does.**
- When the model calls the decline with few steps left (about `finish_keep()` + 3), or after the decline holds are
  spent, the fork holds the call (no step is used) and fills the cart in code: `refuse_holds → decline_hold →
  fill_at_decline → fill_empty_cart → cart_stated_fits`.
- **The fork's `cart_stated_fits`** (`agent_v16.py:11969-11985`) takes `ranked_fits`: proven listings first, then
  unproven ones that no record contradicts. With `read`, it falls back further to `unruled`.
- **Its message** (`fill_at_decline`, `agent_v16.py:4737-4739`) says "an opened listing that no record contradicts".
- **The source's** (`control/agent_v8.py:11213-11228`, read as text) takes `stated_fit`: a listing whose record
  states every requirement. Its message claims exactly that.
- **Origin.** It is fork-only since v0.

**The defect, seen in two worlds** (two v16 reviews; confirmed in code).
- **The shape.** An unproven fill, then the model removes it at a step's cost, then a refused decline, and no step is
  left.
- **Race 52, `w-0a1d70c91597`:** `t-427b025a79` and `t-88b1a1a9da` on `5FRa6j`. Train shows 2 such runs in races
  50-52, against 0 for `sasu_v8`. The cost is about 1 run.
- **The replica world:** `t-e622afe641` (run16, run46) and a basket in run20.

**The change.**
- `cart_stated_fits` takes the source's form: `stated_fit` only, with no `ranked_fits` or `unruled` fallback.
- `fill_at_decline`'s message takes the source's text.
- Code left without a caller is removed. `ranked_fits` stays: other paths use it.
- **To verify at build:** the callers of `fill_empty_cart` (`4733`, and the end path at `12781`), and whether the end
  path's "a cart line that no record contradicts" (`12662-12663`) belongs to the same widened rule.

**What it may cost.** The passes from unproven fills. Of 8 recorded fills, the model ordered from 3: run19 correct,
run30 correct, run38 incomplete. Whether those fills were proven is checked first; if they were, the cost is 0.

### V1c: V1's completion in the decline-to-purchase conversion

**What the fork does.**
- `ruled_out` (`agent_v16.py:11999-12045`) has two key-absent clauses. A listing is ruled out when the shelf states a
  property (`shelf_states`) and the listing names no key for it:
  - one clause in the negated-value branch;
  - one in the general branch, unless `held_under_twin` finds the value.
- V1 (v13) removed the veto's checkout actions and kept `ruled_out` for ranking and pools.
- **Two deciders still use it whole:**
  - `cart_sound` (`12086`), which decides whether `sound_end` turns a decline into a purchase of the cart;
  - `proven_picks` (`12633`), which builds the proven basket at the end.
  - **Correction** (after the v17 reviews, approved by the user): `cart_sound` has a third caller, `decline_hold`.
    There, a sound cart skips the model's check of the cart before a decline. So V1c reaches three decisions, not
    two.
- **The source has neither.** They are fork-only (P-A, D2).

**The defect.**
- The E2 judge found the key-absent clause misfiring in three races: net −64 in races 49-51, and −22 / −19 in race
  52 on the rebuilt inputs.
- It rules out 9-23% of the practice world's accepted listings.
- In `cart_sound` and `proven_picks`, a cart line or candidate that states nothing under the shelf's key is treated
  as contradicted. A decline then stands where the cart was sound, or the proven basket skips a fitting listing.
- **Seen in two or more worlds:** yes, as the clause's misfire. Its share through these two deciders is not yet
  measured; the decline-path replay below measures it.

**The change.**
- In `cart_sound` and `proven_picks`, the two key-absent clauses do not apply. A record that states another value, or
  an excluded value, still rules a listing out there.
- `ruled_out` keeps both clauses for its other callers (pools and ranking). They pass a different argument; no
  runtime flag.
- **To fix at build:** the exact argument form, with the first-pass rule that no unreachable branch is left.

### SR: `silent_hold` does not name a listing the store just refused

**The defect** (Wesley's v16 review, section 3; never observed).
- After a failed `swap_line`, `silent_hold` can advise "swap the line for it" naming the listing the store just
  refused.
- On a sold-out-on-add reply, the added line can stay in the cart beside the old one, because `swap_line` adds before
  it drops.
- `pick_swap` used to pre-empt this on cheapest-pick carts, so it is newly reachable since D1-out.

**The change.**
- A listing in `proven_refused` is never named in `silent_hold`'s advice, as `pick_swap` guarded it.
- **To fix at build.** Whether the sold-out-on-add case leaves two lines. A fixture settles it. If it does, the
  failed swap's added line is dropped in the same handling, and that is recorded.

### VR: `silent_on`'s value-only test takes GUIDE's rule

**The defect** (Wesley's v14 review, 3.2-3.5; confirmed by probe in the v14 assessment).
- `silent_on` decides that a line states a requirement when the value's words occur somewhere: in v13's joined text
  test, and in F1's per-value facts test.
- `_near_holds` is loose there. It accepts:
  - "Waterproof: No" for "waterproof";
  - "10 oz" for "size 10";
  - "faux leather" for "leather";
  - "silky" for "silk";
  - "10000 watts" for "1000 watts";
  - "256-bit aes" for "2.5".
- In race 50's records, F1 turned 4 laptop and SSD listings from silent to not silent through "2.5" against "25".
- "X or Y" values are not split there.

**The rule** (GUIDE, `agent.py:89`, the same text in the source): "the wanted value stated under another attribute
… or in the title or description counts. A number of another kind does not, nor a bare figure whose text does not
say what it measures."

**The change.**
- **One strict value test,** shared by the text test and the facts test:
  - the value counts as stated when a fact value, a list element, or a phrase of the title or description is the
    wanted value as a whole: whole words, no prefix match, and no negation before or after it ("Waterproof: No",
    "non-…", "no …");
  - "K: V" pairs inside a value string are parsed as key and value first;
  - yes/no/true/false/none values and bare amounts never count by value alone;
  - "X or Y" values are split; any one alternative stated counts.
- **Scope.** `silent_on` is called only from `silent_hold`, so VR changes `silent_hold` alone. The shared proof
  predicates (`need_holds`, `prop_pairs`, `ruled_out`) are not touched.

### The judge (pre-registered here; the scripts are frozen at build, before the smoke)

**Offline, all four:**
1. **The standard gates:** the build gate, team originality and the originality check.
2. **Every offline check against v16, line by line** (`full_suite.sh`). A changed output must be a decline-path or
   `silent_hold` decision, and each is listed.
3. **The cross-replay of v16's smoke** (run74, run75) on the v17 bytes. Every divergence must start at a decline-path
   or `silent_hold` event.

**DF and V1c: the decline-path replay** (new; built on the E2 replay engine, with roles derived per world).
- **What it replays.**
  - **Races 49-53.** Every run of every harvested agent that declined, or reached the decline-to-purchase
    conversion, rebuilt at its last decline with its heard requirements.
  - **The replica.** The 8 recorded fills and the recorded `sound_end` states.
- **What it decides.** The fill (DF) and the conversion and proven basket (V1c), v16 against v17.
- **The accounting, as E2's:**
  - a harm is a passing run turned into a purchase that no passing run made, or a needless decline;
  - a rescue is a failing run turned into an all-accepted purchase, or a correct decline on a task where declining
    passed.
- **The bars:**
  - v17's net is at least v16's in every race, at the steps the runs had and with 20 steps left;
  - v17 drops no proven fill on the replica.

**SR and VR: the `silent_hold` judge.**
- **Fixtures:**
  - the refused listing never named after a failed swap;
  - the sold-out-on-add cart state;
  - the seven loose examples above no longer count as stated;
  - the true cases still count: `light_features=flashing`, `Water resistant: no waterproof`, `closure: slip-on` beside
    a "non-slip" title, and "one can or one bottle" split.
- **`d123_replay`'s D3 rows:**
  - searches on ordered lines labelled wrong do not fall below v16's (10);
  - searches on lines labelled correct rise by at most 2 over v16's (6).
- **The race replay's heard half** (`field_silent.py`, races 49-53):
  - passing orders moved off accepted listings stay at 0 with 20 steps left;
  - moves onto accepted listings do not fall below v16's.

**Paid.**
- **The smoke** on the exact bytes: the replica (30) and the six four-goal baskets, with v13's caps.
- **The stop condition.** Each goal v16 bought right that v17 loses is traced.
  - A loss through a dropped unproven fill (DF), or through a hold VR now makes, is that change's predicted cost: it
    is recorded and does not stop the freeze by itself.
  - Any other loss stops the freeze until traced.

**In the race** (an addendum to the race pre-registration, filed before any submission):
- the decline-fill signature (a cart write before a declined finishing call, then an emptied cart, within 3 steps):
  no such run ending without an order;
- E-1 and E-2 split by shape;
- declines and wrong declines against `sasu_v8`;
- `silent_hold` holds cannot be read from race bodies, so VR and SR rest on the offline judge.

## 2. The rest of the queue (later versions)

| Item | Why not in v17 | When |
|---|---|---|
| **The hearing gap: the `PLAN` rule 2 group** (`PLAN` rule 2, `spread_text`, the Haiku plan route) | It acts in the dialogue, the stage G1 changed. Race 53 must first measure G1, or the two cannot be told apart | After race 53, judged on never-listed held-back properties pooled over races |
| **The basket brief gives a sibling's cheapest rule to the wrong item** (40 of 44 basket runs) | The cause is not traced; `item_pick` and `wider_hold` both read it | After a trace and a brief fixture |
| **The key-name assumption** in `need_holds`, `need_stated`, `prop_pairs` and `ruled_out`'s shelf test | The proof gates must stay strict | Recorded; no change planned |
| **Source-shared defects:** the bundled-question settle, the literal statement hold, the emptied-cart commit | Source behaviour; the capture-path re-ask was refuted on race data | Recorded until a race-shaped judge exists |
| **Cheapest-pick rescues lost with D1-out** (about 0.5 replica goals per run) | Not a defect | If wanted, start from the source's disciplined late swap or the cart check's `better` listings; a step-guarded D1 (`tail()` + 6) is recorded |

## 3. Instruments and records (not agent changes)

- **Race 53, after it completes.**
  - Harvest it after the detail release.
  - Run the pre-registered judge: section 2 and the v16 addendum.
  - Report LS by kind, G1-2, G1-3, G1-4, E-1 to E-4 split by signature, C-1 and `not_the_best_option`.
- **The replay engine** (`e2-judge/replay/engine51.py`) still maps roles by name.
  - Derive them per world as `g1_race_measures.py` now does. The decline-path replay needs this first.
  - Rebuild a race's replay inputs only after its roles read.
- **`field_silent.py`:** add a coverage threshold.
- **The cart reader:** choose the count candidate whose price × count equals the cart total. Race 51's `w-4b2b46`
  views are unread today.
- **M1:** refit on races 49-53 with a wording-free classifier.
- **The suite.**
  - Retarget `review_v4_cases` C5/C6 and `review_v5_cases` B6 to `swap_line`.
  - Add `-B` to the three child launches.

## 4. Order and spend

1. **The instruments v17's judge needs:** derived roles in the replay engine, then the decline-path replay. They are
   committed before the build.
2. **v17's build:** DF, V1c, SR and VR, each applied by its own script, in that order, each checked by the suite. Then
   the offline gates, the smoke, the freeze and the reviews.
3. **Race 53's judgement** when its details are released. It does not gate v17. It decides when the `PLAN` rule 2
   group starts.

**Spend.**
- **The ledger.** D-F2-1 is at $14.8958 of $15.25.
- **The raise.** v17's smoke, at v13's caps ($0.82), needs D-F2-1 raised to about $15.75. The expected spend is
  about $0.50. It is decided with the plan's approval.

## 5. Decisions

| Item | Decision |
|---|---|
| v16 as the submission candidate | The user, December 13 |
| The record corrections after the v16 reviews | Approved and made (`ca0f5f6e0`) |
| The race-53 judge repairs and the v16 addendum | Committed (`5531984b3`) |
| v17's scope: DF, V1c, SR and VR | The user, December 13 (this revision) |
| VR removed after failing its race judge | The plan's rule, applied in the build (December 13) |
| Freeze | Done (`agent_v17.py`, `2b23198a…`); the smoke's three losses traced, none to DF, V1c or SR |
| Approval of this plan | Approved (the user, December 13); the build has started |
| Reviews of the draft before the build | None; the reviews come after the freeze |
| D-F2-1 raise to about $15.75 for v17's smoke | Approved with the plan |
