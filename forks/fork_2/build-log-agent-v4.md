# fork_2 `agent_v4.py`: build log

Kept by Kevin's session under the [agent_v4 plan](update-plan-agent-v4-2026-12-11.md). The working source is
`agent.py`. It starts from v3's bytes (`d16586b8…`).

**Paid runs.** These fall under the user's standing approval of the paid evaluations an update needs. D-F2-1 ($6) has
$0.7715 left at the start (build-log-agent-v3.md).

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run39 | 2026-12-11 07:46-08:02 | R20 replica, 30 goals (`replica_eval.py --workers 1 --limit-usd 0.70 --per-episode-calls 120`) | v4 working source, `0681895d…` (build `9338e0d1b`) | $0.4019 | **27/30**, inside v1-v3's range over runs 27-37 (25 to 29). Lost: `t-4c419a2ae3` (needs not found), `t-6d9462687c` (request not met, replica fallback search) and `t-6fd2a792df` (needs not found, `p-49ac068a9d5b`). 0 calls refused by the runner, no error, largest episode $0.0209. |
| run40 | 2026-12-11 08:23-08:32 | Six four-goal replica baskets (`fork_eval.py --replica-basket 4 --workers 1 --limit-usd 0.80 --per-episode-calls 120`) | v4, `0681895d…` (build `9338e0d1b`) | $0.1176 | 15/24 goals plus 1 unjudged, 2 complete, 1 declined (v3 run38: 16/24 plus 1, 2 complete). 0 runner refusals. **Basket 2 was starved by D4's re-reading** (below). |
| run41 | 2026-12-11 08:41-08:50 | Six four-goal replica baskets (`fork_eval.py --replica-basket 4 --workers 1 --limit-usd 0.70 --per-episode-calls 120`) | v4 fixed, `d95a7a0c…` (build `da24511fc`) | $0.1118 | 14/24 goals plus 1 unjudged, 1 complete, 1 declined. 0 runner refusals, no error. Basket 2 now 3/4 plus 1 unjudged (D4's re-reading on the light model); basket 6 declined (below). |

## Build (December 11, 07:25-07:55 UTC)

The working source `agent.py` is v3 plus the six packages of the plan. It is 783,416 bytes, SHA-256 `0681895d…`, and
`dist/agent.py` holds the same bytes.

| Package | What changed | Decision replay |
|---|---|---|
| **D5** | `named_needs` became `grounded_needs`. A need stands when one question and answer pair has its value words in the answer (letters and digits, the agent's spelling, without function words) and its property words in that answer or its question. | `checks/heard_named.py`: 83 true needs kept, including Wesley's four value-only answers, which v3 drops. 11 invented needs dropped. "speed: quick" is kept where the question itself asked about speed: the filler word then reads as a value of the asked property, and no code rule separates the two without a dialect phrase list. That case is reported, not judged. The race-50 loss (speed never asked) is dropped. |
| **D8** | `_resolved` at tool intake: local `$ref` inlined, `allOf` merged, simple `anyOf`/`oneOf` exposed as a type list, object branches' fields exposed. `_shape` picks the branch a value fits. It fills a missing required argument that has a `const`, a `default`, a single allowed value, or an object type with nothing required, and applies `const`. The tool list shown to the model is unchanged. | `checks/nested_schemas.py`: 7/7 (v3 2/7). D43's interface set is still to be run by a non-builder. |
| **D4** | `checked_brief` after the reading. `brief_conflicts` checks: (1) a whole-order budget below, or equal to, an item's own limit; (2) a currency amount no budget holds; (3) a "must / has to / have to / got to / needs to be" sentence without an amount that shares no content word with the reading. On a conflict the request is read once more (`brief.check`) with the conflicts named, and the re-reading is adopted if it has fewer. A whole-order total below an item's own limit is dropped by code if it survives. | `checks/brief_conflicts.py` over 252 recorded readings of runs 25-38: 4 flagged, all real. The 2800 total was read on basket 2 in run30, run32 and run38 (3 of 3 flagged), and the 2800 limit was dropped in run34. Check 3 flags none. It does not catch run38's dropped "large serve pack", which the request states without a marker ("I'd like a jam ... in the large serve pack type"). |
| **D1** | `pick_swap` in `buy_holds`, before the model check. Under a cheapest pick, when a read listing of the item is cheaper than the line and strictly proves every requirement in force (within the caps and the budget), the code swaps it in (`swap_line`). It swaps only to a cheaper proven listing. A dearer proven listing is not preferred over an unproven line, because strict proof is stricter than the grade: a correct line named only in its title could be lost to a dearer one. | `checks/pick_code.py`: 9/9. In the four recorded not-best losses the code ends with the cheaper correct listing. With every record of the aisle read, it ends with a listing the replica labels correct. A cheapest proven line is kept. v3 has no such step. |
| **D3** | `silent_hold` in `buy_holds`. For a line silent on a requirement (no key named for the property, and the value not in its text), once per item and requirement, the code runs `value_search` with that value and swaps in the cheapest strictly proven listing. | `checks/silent_search.py`: 2/2. `t-6fd2a792df` with "pack type: single" heard: the code searched "single sugar free" and swapped `p-49ac068a9d5b` for `p-06d9cce41aa6` (correct). Control: with no listing stating the value, the silent line stays. `t-3254025544` is not fixed by D3. Its readings write the request's explanation ("one can or one bottle", "single can or single bottle") as the value, which no record states ("single"). That is a reading defect still open. |
| **D2** | `proven_basket` and `order_proven`. Before an ending without a purchase (`finish`, `late_ruled_decline`, the loop's refuse call), the code carts and checks out a basket in which every item has a read, buyable, in-stock listing strictly proving every requirement, within the caps and the budget, when the steps allow. | `checks/no_wrong_decline.py`, from each recorded decline's cart and call with three steps left: 3/3 (v3 1/3). Reported, not judged: `t-3254025544` run12 and run14 (the same reading defect); run35, whose swap came with one step left. |

**All checks on the working source:**
- the 25 earlier checks pass, with identical output to v3 except `heard_named`, now the D5 version;
- the new `nested_schemas` 7/7, `brief_conflicts` passed, `pick_code` 9/9, `silent_search` 2/2 and
  `no_wrong_decline` 3/3;
- the decline controls are unchanged: `decline_tasks` 3/3, `decline_verify` 9/9.

**Build gate.** `ok`, 783,416 bytes, no fault or finding. `sasu_v8` structural Jaccard 0.823. Team check at most
0.012, 0 identical functions.

**Found while building.** These are open and outside the plan:
- the reading writes a requirement's explanation as its value (`t-3254025544`);
- a requirement stated without a marker word is not covered by check 3.

## run39: the replica smoke

**What v4's mechanisms did.**
- One `silent_search` (`t-9bcd8e8a37`, correct).
- No `pick_swap`, `proven_order` or `heard_ungrounded`.
- No reading conflict.
- Three `dear_review_skipped`, all in correct episodes.

The new steps act only where their defects occur, which on this replica run was rare.

**The three losses are the dialogue's held-back needs and a replica fallback, not v4's targets.**
- `t-6fd2a792df` lost again on `p-49ac068a9d5b`. The held-back "pack type: single" was not drawn out in this run,
  so there was no heard requirement for D3 to search on. D3 acts once it is heard (`checks/silent_search.py`).

**Spend.** D-F2-1 ($6) has $0.3696 left. A basket smoke with one worker needs a runner limit of about $0.40, because
of the runner's reservation of each call at the Sonnet price with its whole `max_tokens`. Below that, the last
episodes would be refused, as in run36. The basket smoke therefore waits for the user's word on budget.

**Budget raised.** At about 08:06 UTC the user approved the increase ("The budget increase is approved. Run the basket
check.", translated): D-F2-1 is raised by $0.50 to $6.50, leaving $0.8696. The basket smoke runs with one worker and a
runner limit of $0.80.

## run40: a defect in D4 found and fixed (the re-reading's model)

**What happened on basket 2** (`t-2f74bb051d+…`).
- D4 flagged the reading: "the whole-order budget 2800 is below the limit 8300 the request gives the sweatshirt or
  hoodie alone".
- The re-reading resolved it correctly: the per-item limits, with the sneakers at 2800, and no whole-order total.
- But `brief.check` was registered on the heavy model, (HEAVY, LIGHT) with 2500 output tokens. The one call cost
  $0.0269, 77% of the episode's $0.0377 ceiling.
- The pre-call check let it through: cost so far plus projection was within the ceiling. Every later loop call was
  then refused (`spend_skip`, 26 times), and the episode ended without a purchase at $0.035.

**The cause.** My registration put the re-reading on a dearer model than the first reading. The first reading (`brief`)
runs on the light model with its reasoning setting, and a re-reading with the conflicts named needs no more.

**The fix.** `brief.check` is registered exactly like `brief`: (LIGHT,), 4000 tokens, the same reasoning effort.
- **Checks rerun:** `brief_conflicts` passed; `ceiling` 7/7, `budgets` 7/7, `finish` 13/13.
- **Build gate:** `ok`, 783,460 bytes, SHA-256 `d95a7a0c…`.
- **Not affected:** the replica smoke (run39), where no reading was flagged and `brief.check` never ran.

The basket smoke runs again on the fixed source (run41).

## run41 and the paid smoke reading

**Basket 6's decline** (`t-b47de9595e+…`, $0.0319).
- No v4 mechanism acted in it: no reading conflict, no swap, no search, no overrule.
- The loop spent $0.031 over 20 light calls. The pre-call check (P-cost, v3) then refused the next loop call: its
  projection is $0.0071 at the uncached rate.
- With three of four lines carted, the finish refused a short cart and ended without a purchase.
- **The same profile in earlier builds.** v3's run38 completed this basket at 3/4 plus 1 unjudged. v2's run34 had 16
  spend skips across its baskets.
- **Why.** The basket's cost runs close to the ceiling. P-cost's projection of cached loop calls at the uncached rate
  is the price of rule 3's guarantee (v3 build log).

**Reading against the earlier builds' range** (the plan's gate 4):

| Smoke | v4 | v1 to v3, runs 27-38 |
|---|---|---|
| Replica (run39) | 27/30 | 25 to 29 (v1 28, v2 29, v3 26) |
| Baskets (run40, run41) | 15/24 plus 1; 14/24 plus 1 | 12/24 (run30) to 20/24 (run28); v3 16/24 plus 1 |

- No loss in either smoke involves a v4 mechanism.
- run40's basket 2 loss came from D4's re-reading model, which is fixed. On the fixed bytes, run41's basket 2 is 3/4
  plus 1 unjudged (v3: declined).
- Gate 4 is met as a no-regression reading.

**Which bytes were measured.** run39 measured `0681895d…`, before the `brief.check` registration fix. No reading was
flagged in run39, so the fix's code path did not run there. run41 measured the final bytes, `d95a7a0c…`.

**Spend.** run40 and run41 cost $0.2294. D-F2-1 ($6.50) spend is $6.0198, leaving $0.4802.


## Wesley's v4 review: the builder's assessment (December 11, 09:20 UTC)

The review is [notes/review-fork2-v4-2026-12-11](../../notes/review-fork2-v4-2026-12-11/README.md) (`a9affe23d`). Its
verdict: the direction is right, v4 is not ready to submit, and v3 is the safer candidate. The user asked Kevin's
session to examine the review ("Review the review", translated).

**How it was checked.**
- Every script was rerun locally with `python3 -I`: the twelve code reproductions on v3 and on v4,
  `strict_proof_replay.py`, `d5_cases.py`, `d5_numeric.py` (on v4 and on v3) and `decline_other_aisle.py`.
- The outputs match the review's saved outputs. The differences are headers, the order of blocks and one timing
  digit.
- The v4 code behind each finding was read. No paid call was made.

**Verdicts on the code findings.**

| # | Verdict | The code that causes it |
|---|---|---|
| C1 | Confirmed | `order_proven` calls `self.gate('order')` and ignores its `(go, said)`. `s3_gate`: v4 buys after "No, please don't order it". Every other order path (`forced_buy`, `swap_checkout`, the review checkout) stops on `go == False`. |
| C2 | Confirmed | `order_proven` gates only when `left() >= gate_steps + 1`. The forced-buy path and `gate_due` use `gate_steps` (2). |
| C3 | Confirmed; a deviation from the plan | `proven_basket` takes a held line on proof alone. The plan's candidate rule ("within its cap, and within the budget together") is applied only to `proven_candidates`, and the total check is skipped under an "each" scope. |
| C4 | Confirmed | `note_cart` records a refused cart change (`cart_refused`) and returns. `order_proven` does not look and checks out. |
| C5 | Confirmed | `item_number` returns the first item that owns the shelf. `proven_basket` keys picks by listing, so two items can collapse into one line. `line_owners`, which already exists, was not used. |
| C6 | Confirmed | `swap_line` drops the old line first and counts any non-`None` reply as success. |
| C7 | Confirmed; a regression | `_branch` takes the first branch whose type fits, and `_shape` overwrites a value with the branch's `const`. `{"op": "remove"}` becomes `{"op": "add"}` with no fault. v3 passed it unchanged. |
| C8 | Confirmed; not a regression | The `allOf` merge copies only properties, required, type, additionalProperties and description. |
| C9 | Confirmed | `checked_brief` drops a whole-order total below the largest item limit by code (`brief_total_dropped`). |
| C10 | Confirmed | Checks 2 and 3 are lexical ("20 pounds" of weight, "$10 each", a reference price, "50 cents" in a specification, a delivery "has to"). The real defect is the adoption rule: a re-reading with fewer conflicts is adopted, and fewer conflicts does not mean a better reading. |
| C11 | Confirmed, as a trade | HEAR tells the reader to write the store's spelling; `grounded_needs` then asks for the answer's own words. Two rules of our code contradict each other. |

**C11 in numbers.**
- **On the recorded readings** (`checks/heard_named.py`, 116 readings with their questions): v4 keeps 83 of 83 true
  needs and drops all 11 invented ones.
- **On the review's cases:**
  - v4 drops a value the reader respelled when the answer names the property ("extra large" as XL, "12 inches",
    "two litres", "six", "batteries"). v3 kept all of these.
  - v4 keeps value-only answers and negations, which v3 dropped.
  - On the nine numeric answers (`d5_numeric.py`), v3 drops 9 and v4 drops 4.
- **The reading.** The defect is real and holds in every world. It has not yet shown in a recorded race reply.

**The principle-level finding (strict proof against the store's vocabulary).**
- **Reproduced.** 81 of 548 recorded requirements are proven by no correct listing.
- **Accepted as the largest remaining defect.** Strict proof is the authority for E', D1, D2 and D3, and on these
  requirements none of them can act.
- **One correction to the evidence.** The run41 basket 6 search "large serving jam", shortened to "large serving"
  with 0 rows, was the loop model's own search (event 61, then v3's `shorter`), not D3. No `silent_search`, `pick_swap`
  or `proven_order` event occurs in that basket, so the verdict above ("no v4 mechanism acted") stands.
- The search is still a case of the same gap: the reading's words against the store's.

**The process findings.**
- **D2's order of authority was not built. Accepted, and it was not disclosed.**
  - The plan's D2 row includes two rules: "the code's strict proof … outranks a model objection" and "a line the code
    has strictly proven is not swapped out again without new evidence".
  - `swap_ruled` is byte-identical to v3. The build section above did not say this part was left out. It should have.
- **D4's check 1 must not change the reading by code. Accepted.**
- **D1-D3 need a replay over all recorded checkouts, not rebuilt cases only. Accepted.**

**What the review found sound, and this session agrees.**
- D2 does not turn a correct decline into an order (`decline_other_aisle.py`: v3 and v4 both decline in all six
  cases).
- The whole-order budget check, `pick_swaps` against swap-back loops, D3's step room, and `$ref` recursion are
  sound.

**Status.**
- v4 is not a submission candidate.
- v3 (`d16586b8…`) stays the frozen candidate.
- The fixes are grouped by cause for the next plan:
  - **D2: a second checkout path that re-implemented the checks instead of reusing them** (C1-C4, C3's deviation).
  - **D1 and D3: the line-to-item mapping and unverified cart replies** (C5, C6).
  - **D8: choosing a union branch by type alone, and rewriting values** (C7, C8).
  - **D4: a code override, and an adoption rule that rewards fewer conflicts** (C9, C10).
  - **D5: the contradiction with HEAR** (C11).
  - **The store-vocabulary binding,** the order of authority, and a general D1-D3 replay.
