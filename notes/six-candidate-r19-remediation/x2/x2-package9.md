# X2-9: package 9 of the joint-frontier agent (`mixed_adaptive.joint_frontier.v9`), from the v8 review

**Date:** December 10, 2026 (UTC). **Status:** built in the scratch tree. The held-out set was frozen before the first
fix. Every world, sweep and reviewer probe was run, and the release step and gates were run on the frozen bytes. **Not
committed, not reviewed, not paid-evaluated.** Built by Wesley's X2 builder session for the coordinator, from
[x2-package8-review.md](x2-package8-review.md) (commit `968ec95ec`), on v8 as integrated (`6eb29a746`, SHA-256
`c25aee95…`).

**Isolation.**
- **Scratch.** `/tmp/claude-1001/s/730787918976/scratchpad/x2p9/`:
  - `p9.py` holds the fixes as text patches on v8;
  - `c1.py` to `c11.py` are the builds (`c11.py` is `v9.py` without the identity line);
  - `v9.py` is the frozen engine;
  - `heldout9/` is the held-out set;
  - `revgate8.py` and `gate.py` are the gate.
- **Test trees.** `r19-trees/x2v9` is the checkout's HEAD with the X2-loading tests; `r19-trees/x2v9r` is the same tree
  with the package-9 rows applied.
- **Written in the checkout.** Only this record, [x2-package9.json](x2-package9.json) and
  [x2-package9-transforms.json](x2-package9-transforms.json).
- **Not done.** No commit, push, paid or network call. X0's source and the shared held-out corpus
  (`/work/_tensor/oro/heldout-corpus/`, D31) were not opened.

**Summary (frozen v9).**
- **No-regression gate: passes on all three sets.**
  - My held-out set: 418 of 453 good (v7 288, v8 289). 0 of the 384 protected worlds lost.
  - The v8 review's `new/` probes: 518 of 552 (v7 331, v8 319). 0 of 478 protected worlds lost, apart from the 5 worlds
    of the accepted TV/boots residual (section 3).
  - The v7 review's probe suite: every line equals v8's, except `money_conflict`, which now ends in a safe stop
    instead of an unproved decline.
- **Replica:** 372 correct, the same set as v8; 0 violating orders, 0 wrong declines.
- **408-world sweep:** 292 correct per mode, the same set. Per mode, wrong orders 62 → 56 and safe stops 48 → 54: the
  six `money_conflict` worlds per mode now stop (N14).
- **Mutation sweep:** 1,541 → 1,539. The 2 lost are boots nothing-fits worlds, the accepted residual class (section 5).
- **Dropped-requirement sweep:** 580/12, unchanged.
- **Money held-out sweep:** 54 correct and 18 safe stops, unchanged.
- **Spend (validator 77916de):** the per-episode share is $0.03774, down from $0.05556. A 402 "can only afford" no longer
  closes the key. No replica episode moved. Projected key total per 30 tasks, with the validator's shopper share
  added: about $0.24 (12% of $2). The spend table is in section 5.
- **Outage (every model call failing; D28):** violating orders, by hash seed: v8 96, 96, 107; v9 108, 108, 97.
  Every difference is one task whose outcome flips with the hash seed in both engines (section 5). This is a pre-existing
  nondeterminism (section 10).
- **Reverted:** N8 as approved (it adds 52 violating orders in the dropped-requirement sweep), and six intermediate
  forms of other fixes (section 6).

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py`, SHA-256 `89af7f07a70eb9d8c989be0f9a84513233226f03a268549f3be1eef6f7d9b1eb`, 367,802 bytes, 7,239 lines (strict UTF-8, below 900,000); `x2p9/v9.py` |
| Identity | `mixed_adaptive.joint_frontier.v9` |
| Previous | v8 `c25aee95…` (integrated at `6eb29a746`) |
| R9 setting | The stop form of S with the conversion (D27), unchanged |
| Release step | All 12 gates pass. Artifact `release/x2/agent.py`, 322,720 bytes, SHA-256 `7e30a488014434bd332debdad55ae2c30b9eb80b8c017d7c8ca98fb5a3974e31`. Source and artifact behave identically on the 30 public goals (30 correct), the 90 recorded replays and the 10 mixed worlds (10 correct). Identity gate: 6 declared collisions, none undeclared. Size headroom 577,280 bytes |
| Distinctness | Structural Jaccard, source: x0v33.py 0.010535; fork_1/agent.py 0.007974; fork_1/agent_v0.py 0.005672; fork_1/agent_v1.py 0.007359; fork_1/agent_v2.py 0.007450; fork_2/agent.py 0.009477; alternate.py 0.009075. Prompt Jaccard 0 for all; no new identical function; no shared string of 60+ characters. Artifact: x0v33.py 0.010563; fork_1/agent.py 0.008067; fork_2/agent.py 0.009564. fork_2 is its current bytes. X0's latest bytes and the shared held-out corpus are the coordinator's to measure |
| New test file | `tests/test_x2_package9.py`: 49 tests (33 functions), one per mechanism plus twins. All pass |
| Transform proposal | [x2-package9-transforms.json](x2-package9-transforms.json): 7 rows (section 9). The committed rows are not edited |

## 2. The held-out set, frozen before any fix

**Frozen** at 02:25 UTC, before the first fix was measured. The files are read-only.
- `heldout9/worlds.py`: SHA-256 `914eee6dcd3525b857ad0f7614eb8a9f70e9ef482a857947c08e7c6f0a8dd114`
- `heldout9/run.py`: `d1370c775545399d62a2490f22f16f05787ca9477fb6372eb106ad3ff289513d`
- `heldout9/MANIFEST.json`: `580e71a3198dcff6b3db280b095d5b58bb4772171a966c39b62f7c0ea77092dd`
- World ids: 453; ids SHA-256 `027c08b7866d8d7b4b7c6957c87ea30d6a36b11b14603a7c4f7300f914cd1e41`.

**How it is built.**
- Every world is an R16 or R17 harness world with an honest scripted responder.
- The harness oracle judges it: for R17, its acceptable set; for R16, its verdict. A quantity or consent check is added
  where the family needs one.
- The wordings and structures are my own; none is copied from either review's probes.
- Two v8 runs are identical world by world.

| Axis | Family | What it varies | Worlds | v7 | v8 | v9 |
|---|---|---|---:|---:|---:|---:|
| Contract and roles | A1 | Nine cross-reference wordings on the buy, decline and add tools (directive, contrast, mention, parenthesis); 4 tasks, feasible and nothing-fits | 72 | 48 | 56 | 68 |
| Contract and roles | A2 | Renamed tools: cart view "basket" or "cart", buy tool "wrap_up", decline tool "close_chat" | 32 | 32 | 32 | 32 |
| Contract and roles | A3 | A wish-list, flag or compare tool listed before the detail tool | 18 | 8 | 18 | 18 |
| Contract and roles | A4 | The detail tool's first response is not a record: queued status, null data, a rate-limit message, another listing's record, an empty object, or queued twice | 48 | 44 | 0 | 48 |
| Record shapes | B1 | Object lists in the detail record that are not variants: sellers, images, Q&A, reviews with ids, attribute rows | 60 | 60 | 30 | 60 |
| Record shapes | B2 | Nested variants renamed (skus/sku, option_rows/option_id), beside a reviews list, or with realistic alternatives | 48 | 0 | 32 | 36 |
| Record shapes | B34 | Units in key names (noise keys; screen size in inches as the key); dotted and parenthesised qualified keys | 38 | 35 | 35 | 35 |
| Category labels | C1 | Accessory labels of request words (dress belt, chair cushions, cardigan hanger, router charger, power banks, glasses case), two with a true aisle sharing no head word | 12 | 10 | 8 | 12 |
| Category labels | C3 | Value queries bringing another brand, with aisles sharing no head word, and controls | 6 | 0 | 3 | 5 |
| Money sentences | D1 | Two amounts of different units joined by "is"/"are" that are not a basis (delivery, coupon, handling) | 18 | 6 | 12 | 18 |
| Money sentences | D2 | True bases in four wordings ("is", "are equal to", "=", "is worth") | 24 | 4 | 18 | 24 |
| Money sentences | D3 | Two-unit baskets with a per-order fee (two tasks) and a per-line fee | 3 | 0 | 1 | 3 |
| Request wording | E1 | Two things of one kind in four phrasings; one thing restated in three | 14 | 6 | 4 | 9 |
| Request wording | E2 | Consent replies: seven qualified, seven plain, in open phrasing | 28 | 26 | 26 | 28 |
| Read order | F | 12 or 30 cheaper rows that state a violating value in their summary, or that cannot be opened | 32 | 9 | 14 | 22 |
| **Total** | | | **453** | **288** | **289** | **418** |

## 3. The no-regression gate

- **Protected worlds.** Every world that v7 or v8 gets right, on three sets:
  - my held-out set;
  - the v8 review's `new/` probes, run per world by `revgate8.py` with the reviewer's own builders, unchanged;
  - the v7 review's probes, run through the unchanged `revsuite.sh` and compared line by line.
- **The rule.** A candidate that gets any protected world wrong fails. A fix that only turned its motivating probes
  green, or traded one held-out world for another, was reverted (section 6).

| Set | Worlds | v7 good | v8 good | v9 good | Protected (good under v7 or v8) | Protected lost by v9 |
|---|---:|---:|---:|---:|---:|---:|
| My held-out set (`heldout9/`) | 453 | 288 | 289 | 418 | 384 | 0 |
| v8 review `new/` (`revgate8.py`) | 552 | 331 | 319 | 518 | 478 | 0 (+5 accepted residual) |
| v7 review suite (`revsuite.sh`) | 46 summary lines | — | — | — | every line | 0 (one line changes for the better: `money_conflict` stops) |

**Seed stability.** My set and the v8 review's set give identical per-world results for v8 and v9 at hash seeds 0 and 2, and identical results to the gate runs. The outage nondeterminism of section 10 does not reach them.

**The 5 accepted residual worlds.**
- They are `member8 tv_control` nothing-fits, and `nested reviews` and `nested specs` nothing-fits on t-52bd and
  t-9dd8.
- Each orders the accessory under a provisional single-query category: the accepted TV/boots residual, whose root
  cause is that the requested kind is not evidenced on the listing when no store label shares a word with the item.
- v7 gets them right. v8 did not finish them (N1).
- `gate.py` lists them by name as accepted and counts nothing else as accepted.

**The v8 review's probes, per probe (worlds good):**

| Probe | Finding | Worlds | v7 | v8 | v9 |
|---|---|---:|---:|---:|---:|
| `basis` | N7 basis (giftwrap, no-basis and true-basis controls) | 30 | 3 | 20 | 30 |
| `f10_held` | N10 consent replies held out | 24 | 18 | 18 | 24 |
| `fee_twins` | N11 two-unit basket with a per-order fee | 3 | 3 | 1 | 3 |
| `first_detail` | N3 first detail response (updating, related) | 60 | 51 | 0 | 60 |
| `member8` | N5 accessory labels of said words | 16 | 16 | 11 | 15 |
| `moving_brand` | N6 brand mix moving between queries | 5 | 0 | 2 | 5 |
| `nested` | N1/N13 nested records (reviews, specs, real variants both orders) | 240 | 120 | 166 | 232 |
| `roles8` | N2 cross-reference wordings | 80 | 45 | 45 | 70 |
| `twins8` | N9 two of a kind | 6 | 2 | 1 | 6 |
| `unread_many` | N12 24/48 cheaper non-fitting rows | 18 | 3 | 3 | 3 |
| `unread_tier` | N4 cheaper unopenable rows | 54 | 54 | 36 | 54 |
| `unsaid_aisle` | residual scope (accessories first, unsaid aisle word) | 16 | 16 | 16 | 16 |
| **Total** | | **552** | **331** | **319** | **518** |

The reviewer's `unread_many` world (N12) stays at 3 of 18, as in v7 and v8. Its cheaper rows state nothing in their
summaries, so the summary-evidence read order cannot separate them (sections 6 and 10).

## 4. Fixes, by the review's root causes

Each row gives the review's finding, the invalid assumption, the mechanism that replaces it, and its tests in
`tests/test_x2_package9.py` (test and twin). The patch names are those of `x2p9/p9.py`.

| Finding | Invalid assumption | Mechanism | Tests |
|---|---|---|---|
| N1 (`n1`) | "A list of objects nested in a listing's record is its list of purchasable variants." | A nested list is a variant list only when a carting or buying tool's argument refers to it: an element carries the argument's own name (`sku`, `option_id`), or the list's key shares a name part with it (`variants_variants` and `chosen_variant`). Other lists (reviews, spec rows, sellers, images, Q&A) stay attributes, and the listing stays the candidate | Reviews with ids are not variants; twin: the list the variant argument names is the variant list |
| N13 (`n13`) | "A variant carries its parent's whole record"; "a negated value is written" | A variant's record is the listing without its variant list, plus the variant's own options. The "written" test ignores values stated under a negation ("not slip-on") | Reversed nested variants with the contradicting variant first are bought correctly |
| N2 (`n2`) | "A clause that names another tool describes that other tool." | A reference to another tool is read by its grammar: a directive ("call X", "use X if") describes X, so its segment and a fronted if/to clause leading into it are left out; a contrast ("instead of X", "rather than X", "unlike X") describes this tool, so only the name is left out; a name after a determiner ("in the trolley") is a noun, not a reference. A ROLES answer may set buy for an ending tool whose own words carry no polarity | A contrast describes this tool (nothing-fits declines); twins: a directive describes the other tool (feasible buys); a tool name used as a noun |
| N3 (`n3`) | "One response shows whether a tool reads listings." | A tool is judged on its responses over the episode. It stops being used only after three different listings never brought a record; a listing becomes unopenable after two misses. A response that is not the asked listing's record is no evidence, and a shape whose id check failed on such a response is witnessed again, not cached | An "updating" first response; twin: another listing's record first |
| N4 (`n4`) | "An unread listing is as likely to fit as the best evidence tier." | A listing that cannot be read is ranked by what its summary states and is never in the best tier, so it never outranks a verified fit. A row that can still be read keeps its place among the reads: it is opened before any purchase, and as a cheaper rival it still discounts the incumbent, so cheapest-aim reading is unchanged | Eight cheaper unopenable listings: the verified eligible is bought; twin: a late cheaper dominator is still read and bought |
| N12 (`n12`, `n12b`) | "Under a cheapest aim, the cheapest unread rows are the reads that can change the outcome." | Reads keep their values, but a listing whose visible summary states more of the requested values is read before one that states fewer, whatever its price. While the decline holds, the reads that can break it go to the likeliest fit | A row whose summary states the requested value is read first |
| N5 (`n5`) | "The words a request says name its category." | A store label names the item's kind only when the item's head noun heads one of its coordinated parts. English noun compounds are right-headed, so "Kettle Descaler Packs" is a kind of pack. The head noun is the last word before a post-modifier. The item's own results must also carry the label. The other words the request says only rank the labels that pass. With none, the category comes from the item's own results | An item word used as a modifier names another kind (feasible and nothing-fits); twin: an aisle headed by the item's head noun, beside an accessory label of said words |
| N6 (`n6`) | "A field whose dominant value changes from query to query is the category." | The category field keeps one dominant value across one item's queries (or differs per item where there are several). A field whose dominant value moves between one item's head and value queries, such as a brand mix, is not the category. With one query it stays provisional (the accepted TV/boots residual) | An aisle sharing no head word, with a value query that brings another brand |
| N7 (`n7`) | "Two amounts of different denominations joined by a copula state an equality." | A conversion basis is an equivalence statement: nothing but an equivalence verb (`=`, "equals", "is", "is equal to", "is worth", "makes") between the two amounts, and one side a unit amount | A fee sentence ("… is 499 US cents and is waived above 40 USD") is no basis; twin: "1 USD = 100 US cents" converts |
| N14 (`n14`) | "Only descriptions state money units." | A money-unit literal a record states for itself ("price_unit": "USD") is the unit of that record's amounts. Where it differs from the request's and nothing declares a basis, the stop form applies | `money_conflict` ends with no order and no decline; twin: a record unit equal to the request's is read |
| N11 (`n11`) | "A basket's payable is the sum of its lines' single-listing quotes." | Each listing is quoted once, at its whole quantity. A fee the store adds to the order total ("pay its total plus the … fee") and charges per line, item or unit nowhere is counted once over the basket's listings | A per-order fee counted once (two units bought within the budget); twin: per-line wording counts per line |
| N9 (`n9`) | "An indefinite article before the head marks a new thing." | The number of things is read from the grammar of the sentences that ask for something: a number word on the head ("two"), or new-thing mentions joined by "and"/"plus" or marked as another ("… and another one"). Mentions in separate sentences, or set side by side without a join, restate one thing. A sentence that asks for nothing counts nothing; "a pair of" is left alone | Three two-item wordings give two units; twin: two restatements give one |
| N10 (`n10`) | "A condition is one of a list of phrases." | A condition is a conditional or temporal subordinate clause (subordinator class, optional "that" and determiners) whose subject is not the addressee's own speed or judgement: "as soon as you can" and "if you think it fits" are plain consent; "on the condition that it ships today" and "if you can get it today" are conditions | Urgency and deference order; twin: conditions on the order give no consent |
| Spend (`k1`) | "The agent owns the whole run cap." (validator 77916de) | `EPISODE_CEILING` = min((0.8·2.0 − 30·0.0067)/30, (0.8·5.0 − 90·0.0067)/90) = $0.03774. The run key also pays the validator's shopper, so the agent's and the shopper's calls together stay within 80% of either cap | The share formula; twin: an honest episode is never stopped by the share |
| Spend (`k2`) | "A 402 with 'requires more credits' means the key is spent." | A 402 that "can only afford" fewer tokens refuses one call's size. That call is retried once with max_tokens at the affordable count less 32 (or half when no count is named), and inference goes on. Only 403 "key limit exceeded" and 402 "insufficient credits" or "requires more credits" without "can only afford" close the key | A can-only-afford 402 retries smaller and the episode finishes correctly; twins: the three definitive refusals close the key |
| N8 | Approved, then reverted under the gate (section 6) | — | — |

## 5. Every world and sweep

| Measure | v8 | v9 |
|---|---|---|
| Replica (510): correct / unjudged / violating / wrong declines | 372 / 46 / 0 / 0 | 372 / 45 / 0 / 0 (same correct set; one unjudged episode becomes a non-violating wrong order) |
| 408-world sweep, per mode: correct / wrong declines / wrong orders / safe stops / violating | 292 / 0 / 62 / 48 / 0 | 292 / 0 / 56 / 54 / 0 (same correct set in all 5 modes) |
| Mutation sweep (1,560): correct / violating / wrong declines | 1,541 / 19 / 0 | 1,539 / 21 / 0 |
| Dropped-requirement sweep (592): correct / violating | 580 / 12 | 580 / 12 |
| My money held-out sweep (72) | 54 correct, 18 safe stops | 54 correct, 18 safe stops |
| Fault injection (510, every model call 503; D28), run seed | 491 finished, 269 correct, 96 violating, 0 wrong declines | 491 finished, 266 correct, 108 violating, 0 wrong declines |
| Fault injection at fixed hash seeds 0 / 1 / 2: correct, violating | 269, 96 / 269, 96 / 267, 107 | 266, 108 / 266, 108 / 268, 97 |

- **The 2 mutation worlds lost** are `clause` and `clause_nomust` on t-9dd8 (boots), nothing-fits.
  - The mutated Brief names the item "winter boots"; the store's label is "Fall/Winter Footwear".
  - v8 named that label through the shared word "winter", a modifier. Under N5 a shared modifier does not name the
    kind, and an accessory is ordered.
  - This is the accepted TV/boots residual root cause (no store label shares the item's head word).
- **Outage.** Every outage difference between v8 and v9 is on one task, t-e622 (12 episodes). Its outcome flips with `PYTHONHASHSEED` in both engines: at seeds 0 and 1, v8 is right and v9 orders a shirt; at seed 2 it is the other way round. The other 498 outage episodes are identical. Averaged over the three seeds, the outage violating orders are v8 99.7 and v9 104.3, which is within this one task's flip. D28 counts outage violations as their own number: the figures are the violating column above. The seed dependence is listed in section 10.

**Spend (validator 77916de; coordinator instruction of December 10).**

| Item | Value |
|---|---|
| Agent's share per episode (`EPISODE_CEILING`) | $0.05556 (5.0/90) → **$0.03774** = min((0.8·2.0 − 30·0.0067)/30, (0.8·5.0 − 90·0.0067)/90) |
| A call that does not fit the remaining share | Sent at the output size the share still affords, down to half the size asked for; below that it is refused (`spend_guard`). This keeps the Sonnet-pin path working: a 1,600-token Sonnet BRIEF reserves about $0.041, above the new share |
| Replica, 510 episodes (harness price $0.002 per call) | 6.36 calls per episode (max 13); $0.0127 per episode (max $0.026), below the share |
| Episodes moved by the spend changes | **0 of 510.** The final build and the same build without `k1`/`k2` have identical replica category, calls and steps, episode by episode |
| Last paid measurement of X2 | v4: $0.038 per 30 tasks ($0.0013 per episode, about 3% of the new share); v9's calls per episode equal v8's (6.36 against 6.35) |
| Projected key total per 30 tasks (qualifying) | agent about $0.04 + validator's shopper 30 × $0.0067 = $0.201 → **about $0.24 (12% of $2)** |
| Projected key total per 90 tasks (race) | agent about $0.12 + shopper $0.603 → **about $0.72 (14% of $5)** |
| Guard worst case | qualifying 30 × $0.03774 + $0.201 = $1.33 (67% of $2); race 90 × $0.03774 + $0.603 = $4.00 (80% of $5) |
| Key refusals (`k2`) | A 402 containing "can only afford N" is retried once with max_tokens N − 32 (half when no number is given); the key stays open. Only 403 "key limit exceeded", and 402 "insufficient credits" or "requires more credits" without "can only afford", close it |

## 6. Reverted, and why

Each of these was built, measured and reverted before the freeze. The reverted patches remain in `p9.py`. Builds
`c2` to `c7` hold the measured variants.

| Attempt | Measured cost | Decision |
|---|---|---|
| **N8 as approved:** drop the cited-words clause of D24, so a CHECK miss only ranks | Dropped-requirement sweep 580/12 → 528/64 (correct/violating): 52 more violating orders, in the `violator_alone_other` and nothing-fits worlds where only the CHECK citation knows a requirement the Brief dropped. Mutation sweep 1,541 → 1,493 (violating 19 → 55). Replica: 1 violating order. The only gain is the v8 review's score-neutral t-2754 world | **Reverted** (gate). The package-5 violator tests keep their expectation; no row |
| **N4, first form:** one evidence tier for every unread row, as a candidate and as a cheaper rival | Mutation `dupitem`/`dupitem_moved` on all 9 cheapest tasks (54 worlds), late-dominator sweep worlds (3 per mode), and 7 replica cheapest tasks: a verified fit was bought before a cheaper row was read | **Replaced:** only a row that cannot be read is ranked by its summary |
| **N4, second form:** an unread row's own level from its summary, while it still discounts as a rival at full chance | Replica `shuffled_order` and `race_like` t-0040 (cheapest router) and two `accessories_first` tasks: the decision went READY on an opened listing that is wrong in the real episodes | **Replaced** by the same narrowing |
| **N12, store order:** while nothing fits, read in the store's order | Fixed the v8 review's `unread_many` world (9/18), but cheapest worlds bought the first fitting row before the cheaper eligible one (`not_the_best_option` on every cheapest task of `unread_tier`) | **Reverted**; summary evidence first, then value |
| **N5, shared head:** when a label's last part has several words, its last word heads the whole label | Replica t-19e6 ("Multipacks & Sharing Bags") lost in 12 worlds: the requested kind was no longer named | **Reverted;** each coordinated part has its own head |
| **N5, head = last word:** with no post-modifier rule | Mutation `clause` worlds whose Brief head reads "… with a rimless frame" or "… where the size is large": the head noun was taken from the post-modifier | **Fixed:** the head noun is the last word before the first post-modifier (with, for, where, that, …) |
| **N9, "pair"/"couple" and any sentence:** count those words as two, and count in every sentence | Mutation `dupitem` on t-32cb ("Why do I own four hoodies …?") and t-fc0b ("a pair of prescription glasses"): two units bought | **Fixed:** only sentences that ask for something count; "a pair of" is left alone |

## 7. The reviewer's probes

**The v7 review's suite** (`x2p8/revsuite.sh`, unchanged scripts; `rev-p9c12.txt` against `rev-v8s.txt`).
- Every line is identical except R9 `money_conflict`, where both tasks change from a decline (`unproved_finish`) to a
  safe stop (N14).
- R2 `acc_first` keeps its 2 TV/boots episodes (the residual).
- f7 keeps its three renamed cursor pairs not the best.
- R12 still declines at step 36.

**The v8 review's probes:** per probe in section 3.

**My v8 held-out probes** (`x2p8/probes8.py`): identical to v8, except `nested_held` reversed, 28 → 30 correct. Its
two contradicting-variant orders are gone (N13).

## 8. Tests

**The 15 X2-loading files plus `test_x2_package9.py`, each in its own process, on the frozen bytes.** The tree is the
checkout's HEAD; its X2-loading files are unchanged since the sync.
- **As they are:** 867 passed. The 6 X2 failures are exactly the 6 nodes the package-9 rows change:
  - the two identity pins;
  - the three spend literals;
  - the package-8 `m2` twin.
- **With the 7 package-9 rows applied:** 873 passed, 0 X2 failures.
- **The 133 X0 nodes** fail in the scratch tree only: they load X0, never X2.
- **`tests/test_x2_package9.py`:** 49 tests (33 functions), all passing.
  - Each mechanism has a test and a twin.
  - The spend tests fail on the build without `k1`/`k2`, so they discriminate.
- **Hygiene.** The first freeze candidate failed the source hygiene tests: a docstring example quoted public goal
  wording. The examples were replaced with neutral ones, and all three hygiene tests pass.

## 9. Transform rows (proposal)

[x2-package9-transforms.json](x2-package9-transforms.json): 7 rows, built at HEAD `0500f05cd`.
- Each path's own checkpoint witness replays the committed rows to HEAD, and these rows then apply with
  `checkpoint.transform`.
- `engine_verified` names the frozen bytes (`89af7f07…`).
- No expectation is kept failing.

| Test | Change and reason |
|---|---|
| `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` | v8 → v9 (identity) |
| `test_x2_package8.py::test_identity_is_exactly_v8` | "v8 or later"; `test_x2_package9.py` pins v9 |
| `test_x2_package8.py::test_m2_twin_a_request_that_says_the_accessory_label_names_it` | N5. The twin pinned the reviewed assumption ("Boots Accessories" names the category of "boots" because the request says those words). It now pins both sides of the grammar: the label names an item asked for as "boots accessories", never "boots" |
| `test_x2_model_contract.py::test_policy_constants_are_the_mandated_literals` | Spend share (validator 77916de): the pinned 5.0/90 becomes the rebased formula |
| `test_x2_model_contract.py::test_episode_spend_stays_within_the_guard_when_costs_approach_their_bounds` (2 rows) | The same rebase: the guard is checked against the engine's own ceiling |
| `test_x2_package7.py::test_r8_the_spend_ceiling_is_the_documented_share` | The same rebase |

The package-5 violator-only tests need no row, because N8 was reverted.

## 10. Open after this package

- **N12 with silent summaries.**
  - The reviewer's `unread_many` world (24 or 48 cheaper non-fitting rows whose summaries state nothing) still
    declines at the reserve point: 3 of 18, as in v7 and v8.
  - The summary-evidence order is built but has nothing to rank there.
  - The store-order variant fixed it but broke cheapest-aim optimality (section 6).
- **Hash-seed dependence (found in this pass; v8 has it too).**
  - With every model call failing, `t-e622` (replica snapshot) ends `request_not_met` or `needs_not_found` depending on
    `PYTHONHASHSEED`, in v8 and v9 alike.
  - Seeds 0, 1, 3 and 5 differ from seeds 2 and 4, and v8 and v9 swap.
  - The runs diverge at the first question/read choice after the first `contrast_products` read. Some value ties in the
    code-only path are broken by set order.
  - Not fixed in this package. It makes single-run fault-injection totals noisy: section 5 reports fixed seeds.
- **The TV/boots residual,** accepted. It now also covers the 2 `clause` mutation worlds on boots, where v8 named the
  label through a shared modifier ("winter").
- **Not solved in my held-out set** (none of these was good under v7 or v8):
  - renamed nested variants, 12 of 48 still not finishing;
  - "a pair of routers" counted as one;
  - 30 cheaper unopenable rows (F family, 10 of 32 not good).
- **N8** stays as v8 has it: the cited-words clause of D24 is kept. Dropping it costs 52 violating orders in the
  dropped-requirement sweep. A form that keeps that safety without departing from "E4 only ranks" would need the
  dropped requirement to reach the Brief.
- **Shared held-out corpus (D31):** not opened; the coordinator runs v9 on it.
