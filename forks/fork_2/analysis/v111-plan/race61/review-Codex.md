# Why train missed requirements in Race 61

22 December 2026 in Berlin · [Revised v111 decision](../../../update-plan-agent-v111-Codex-2026-12-22.md) · [Test protocol](design-Codex.md) · [Reproduction](README-Codex.md)

## What the public evidence establishes

The [Suite 160 archive](../../../../../winners/research/race61-2026-12-22/README.md) and the separate local workbook `Race61-train-v10-kite-v2.xlsx` describe the same main race. [Workbook checks](workbook-Codex.json) tie 20,674 original key/value cells to 1,928 products and reconcile the opening steps on 19 reference links with 11,060 projected tool events. They include 5,184 train detail calls, 639 additions and 186 wrap-up calls. Counts are calls, including retries. The sheet excludes search and chat. The analyst marked 73 products with different values after comparing similar keys. This is a review queue. Different formats, ranges, input and output, or model variants can account for a difference.

[Complete results](field-Codex.json) cover 127 versions, each with 90 tasks on two validators. All runs report the same catalog epoch. The 843 public feedback projections include 360 target episodes, 53 selected successful comparisons and 430 targeted additional examples. Only the first validator is shared by the two targets. The other validators differ. The comparison examples cannot estimate population rates.

| Main result | Passes | Published raw score | Raw rank |
|---|---:|---:|---:|
| top or never tmr v10 | 38/180 | 21.11% | 1/127 |
| kite v2 | 24/180 | 13.34% | 71/127 |
| train v10, submitted fork_2 v97 | 14/180 | 7.78% | 116/127 |

The raw score uses validator rounding. Train passed 8 on 5CAQA and 6 on 5FRa6. Kite passed 10 on 5CAQA and 14 on 5Hpw7. The [v97 receipt](../../../../../notes/submissions/fork2-v97-emerald-hot2-2026-12-21/README.md) distinguishes the submitted version from [frozen v110](../../../agent_v110.py). There is no qualifying result in this study, no v110 or v111 race measurement and no fresh model inference.

| Analyst grouping | Train | Kite | All versions | Tasks nobody passed |
|---|---:|---:|---:|---:|
| Camera kits | 0/74 | 3/74 | 153/9,398 | 24/37 |
| Lighting kits | 1/44 | 4/44 | 444/5,588 | 8/22 |
| Mixed baskets | 6/32 | 7/32 | 763/4,064 | 5/16 |
| Single focus | 7/30 | 10/30 | 1,611/3,810 | 0/15 |

The strongest elementary warning is the single-focus group. Every task has a passing comparison, yet train failed 23 attempts, including 12 request failures, seven missed procedures and four non-optimal choices. In camera kits, 24 tasks had no pass at all. Difficulty and missing evidence matter alongside agent behavior. Of 72 tasks neither target passed, 35 were solved elsewhere. These groups describe visible activity, not four separate shops.

The original request was null in every sampled response. Fifty tasks expose a concrete attribute in at least one dialogue, 26 first through a target, 18 through a successful comparison and six through additional sampling. The other 40 remain unknown. No analyst topic or comparison answer was injected into train as its initial request. Controlled omissions below show what can fail with a bad reading. They do not prove which internal reading occurred in the race.

## Follow one failure at a time

See the [180 episode ledger](targets-Codex.tsv), [344 question ledger](questions-Codex.tsv), [manual response key](coding-Codex.tsv), [task table](../../../../../winners/research/race61-2026-12-22/tasks.csv) and [linked detail steps](workbook-Codex.json). The original episode URLs are retained in the ledgers.

* Train declined 129 times, all labeled `request_not_met`. Of 51 orders, 33 missed a procedure, four missed the best option and 14 passed. Kite ended 41 times without a final order. Simply ordering more frequently trades one failure for another.
* First contacts comprised 173 lists and seven episodes with no contact. On turn one, 107 responses asked for clarification, 43 asked to split, 12 expressed no preference and 11 gave a value. Across both turns the respective counts are 183, 101, 25 and 35. Of 171 two-contact episodes, 122 got only clarification or split responses, including four whose second question was about checkout. Only two of those 122 passed. A misunderstanding is neither a waiver nor evidence that all proposed keys were tried.
* Second turns produced values on 12/41 single-field questions and 12/126 lists. Four more questions were approval requests. The successful comparison group also used lists in 50/52 first contacts. Selection, shop vocabulary and product mix confound this comparison. It does not justify a universal single-field rule.
* In the 100 train episodes with an externally confirmed key, that spelling, after light normalization, was first in at least one question in 32 episodes, later only in 18, and absent in 50. A specific response appeared in 23, eight and four respectively. This diagnostic ignores ownership and synonyms. In the 35 episodes with an actual disclosure, 11 passed, 20 failed the request and four failed selection. All 33 procedure failures occurred without a logged specific value. The validator reports only one reason, so the exact missing procedure is unknown.
* Of 26 train episodes with the same last visible basket as a successful comparison, nine passed, ten failed the request and seven missed a procedure. Twenty train episodes recorded a customer change. Only three of those passed. Preserve revisions and process checks even when the item and quantity appear right.

| Example | Earliest observable distinction | Consequence for diagnosis |
|---|---|---|
| 1 | T1 asked for lamp base or flux, got a clarification request, then asked about three shade properties and got a split request. | Two contacts yielded no concrete condition. The hidden answer remains unknown. |
| 34 versus 30 | Both T1 runs went from split to value. 34 passed, 30 was non-optimal. | Identical question outcomes do not guarantee the same objective or result. |
| 2 and 5 | Both train runs opened all three and two links respectively. The visible values were white and box. Both runs of both tasks still failed. | A link, a target listing and permission to complete are independent facts. Do not assign these four failures to a missing reference read. |
| 44 | T1 asked about interface and capacity and showed SDXC. The comparison named card type. T2 obtained the reference and opened the two pages at steps 17 and 20, without a displayed final attribute. | Split the missing-key path from the failure after disclosure. Do not equate SDXC, SDHC and microSDHC. |
| 56 and 75 | Neither train run opened the cited three- and five-link chains. Neither got the specific disclosure. A coincidentally matching displayed SDXC or US does not demonstrate following the instruction. | Demand a trigger before searching for a chain. A missing trigger is a different problem from losing a known pointer. |
| 87 | Train opened all four links, including a different aisle. The excluded value was 16 GB. Both displayed 8 GB and were judged non-optimal. | Check exclusion first, then compare the eligible alternatives. The private objective cannot be inferred just from the comparison's 32 GB. |

## Causal paths in v110

The [149 function inventory](paths-Codex.tsv) includes source intervals, arguments, local assignments, effect sites, consumers and suppliers. The [70 field inventory](shared-Codex.tsv) links the shared objects to the [full frozen index](../functions-Codex.tsv) and [observed access sites](../state-Codex.tsv). Static references include nested helpers and indirect references. An in-place list append or a dictionary update is not necessarily counted as rebinding the field. The controlled traces test the specific interactions below.

### 1. An apparently valid first reading can silently omit the only important condition

[Runtime](../../../agent_v110.py#L1836) stores the actual query as `request`. [Request.ask_brief](../../../agent_v110.py#L2836) asks the model for `items`, `roles`, duties and limits. `reread_brief` chiefly reacts to missing items, missing buy role or shared shelves. `brief_conflicts` compares monetary scopes. `budget_fields` transfers a narrowly checked correction. A valid item and buy role with an empty `musts` list can pass all three. [read_items](../../../agent_v110.py#L2795) copies what was provided, fixes only certain written quantities, merges similar items and promotes some colon-form wishes. No missing key can be inferred from an empty list alone.

`Item.musts`, `told`, `dropped` and `free` persist separately. [needs_now](../../../agent_v110.py#L3286) emits the first two minus drops. It has 42 static referencing scopes across search, links, fit, audit and checkout. With no remaining requirement, `states_needs` can succeed on an empty set and `review_facts` has nothing to check. A stronger final model review alone does not repair that missing input.

[Paired probes](requests-Codex.tsv) use the actual `read_request` with just the brief provider scripted. They check a valid and invalid listing per request. A refuted failure claim means the item qualifies. A confirmed failure means the item conflicts. The model omission, key form, item, seller shape and comparison are varied independently. V97, v110 and the old guard all scored 36/144. Extraction alone and numeric comparison alone each reached 72/144 on guard. Together they reached 144/144 with identical results on the diagnostic v110-only variants. The latter exceed the size limit and are not candidates.

[Nine other probes](measure-Codex.json) still miss a plain adjective, a two-word named key, ordinary material wording, a partial extraction, an already wrong value, a reference and a spelled-out quantity when these are absent or wrong in the supplied brief. Separate same-shelf colors and explicit `3 x` survived. These tests deliberately supply incomplete readings. They do not measure the model's natural error rate.

[Adjective experiments](hints-Codex.json) gave 12 useful hints in 124 controlled cases with two listing orders. Unrestricted word matching made 100 false suggestions. A scoped match used an exact item span and one varying seller key. With a red pen the visible housing may vary while ink is undeclared. The same evidence then supports two customer intentions. Use that result to prioritize a question, never as sole proof of a mandatory property.

### 2. A product can disappear before the agent asks the right question

[CatalogRows.absorb](../../../agent_v110.py#L3363) identifies a row, updates `rows`, `seen_order`, `observed_attrs` and `review_updates`, then promotes to `full` only if [`_g`](../../../agent_v110.py#L1372) finds a nested block. The selector chooses the largest block with at least two scalar fields and the first on a tie. Boolean fields are excluded. `_restore` can collapse pairs before this point. Duplicate keys overwrite prior values. A reversal of key/value field order can alter recognition. `observed_attrs` specifically reads `attributes`, which does not preserve every renamed field block.

On all 1,928 original detail records, eight single-field blocks were missed by the selector in v97, v110, guard and the revised trial. Three are empty options. A missed block is not necessarily a meaningful lost condition. `_g` has 25 static referencing scopes and `_facts` another 21, with overlap. Changing them globally can affect ownership, search, customer vocabulary, seller evidence and cart review. [CartFit.fact_keys](../../../agent_v110.py#L11404) can fall back to short top-level fields, while `prop_pairs` overlays the selected nested block onto scalars. A row skipped for discovery can therefore still appear in another path. A larger shipping block or same-named nested key can overwrite item evidence.

[Twenty shape probes](shapes-Codex.tsv) tested restoration and pair lookup with a supplied detail, separately recording whether a fresh row could have qualified for `full`. Existing lookup returned the desired value or abstention in nine. Recursive first-match lookup reached ten with five gains and four lost successes, including shipping and sibling variants. Trusting one previously observed path reached twelve with eight gains and five losses. Both are rejected. This evidence calls for paths scoped to the current tool, category, item and option, with all competing values preserved.

### 3. Finding a field, selecting it, speaking it and recording it are different operations

[CatalogRows.category_key](../../../agent_v110.py#L3419) scores repeated fields using category enums, names and presence. `owner_of` caches by label and item count. `adopt_labels` can assign strays to a single orphan. [key_table](../../../agent_v110.py#L3446) groups by that category, retains short values and merges apparent twins using co-occurrence and value overlap. `key_read` and `key_spread` feed planning. A key can lose its own name before the model sees the table. `rows_by_weight` uses a measured-value map keyed only by key name. A reused label in another aisle can change its order. `said_as` is also shared by normalized name.

The [ranking experiment](ranking-Codex.tsv) assumes the correct aisle for the 50 known tasks, two train runs each. It uses actual distinct detail openings in order and an empty settled list. This is a conditional diagnostic with hindsight. Some details arrived after the real questions. It is not a reconstruction of the model's choices.

| Available same-aisle details | Key present in raw fields | Key in table under own normalized name | First two fallback keys | First two counting retained original aliases | Diversity-first gains / losses |
|---|---:|---:|---:|---:|---:|
| Up to three | 97 | 90 | 45 | 49 | 7 / 11 |
| Up to six | 98 | 88 | 60 | 64 | 5 / 14 |
| All observed | 100 | 92 | 61 | 67 | 4 / 10 |

The eight all-detail name losses involve focus type, length, shape, output voltage and color. The merged names include lens focus type, stringlights length, food container shape, output voltage v and color family. Retaining provenance recovered access to the spelling in all eight. Counting alias membership is not a successful buyer response. `shelf_order` requires 30 records. The largest same-aisle sample here had 20. That extra ranking path never activated. Lowering its threshold without testing small samples would magnify incidental values.

[Interview.plan_lanes](../../../agent_v110.py#L7713) uses model hints and observed keys. `next_ask` orders by `lane_found`, `lane_spent` and `plan_order`. `told_about` checks prior `told`, while `lane_keys` filters supplied `musts`. `fit_ask` fits text to the schema. [finish_ask](../../../agent_v110.py#L7511) passes the fitted count to `hear` and `settle`. If a split is recognized, `lists_off` can schedule a focused follow-up. If clarification becomes an empty reading without `crowded`, a short list can be marked used without obtaining any preference. Changing displayed text alone corrupts that accounting.

[480 simulated dialogues](contacts-Codex.tsv) use real selection, schema fitting, dispatch bookkeeping and settlement with scripted shop replies and scripted readings. V97, v110 and joint agreed. The control obtained the target on 184. Always asking one field obtained 288, gaining 128 but losing 24 flexible-shop successes. A simulated perfect detector of the two repair messages obtained 216, gaining 32 without loss, but used 704 contacts instead of 672. The detector was given the two synthetic forms. It is an upper bound for this intervention on these inputs. It has no demonstrated ability to classify arbitrary prose. All runs retained the prescribed reserve.

### 4. A plausible reply can be attached to the wrong product or reversed

[Interview.hear](../../../agent_v110.py#L8360) can skip a later short unfamiliar answer through `quiet_reply`. `check_heard` can restore some limits or seek another reading. `grounded_needs` tests the proposed words against any supplied question/answer pair. `_need_grounded` checks numeric tokens, related words and overlap with the question. It does not prove equivalence of units, negation, relation or owner. `entry_item` clamps indices. [take_heard](../../../agent_v110.py#L8328) then appends strings, deduplicating by exact spelling. `take_changes` can mark a prior obligation dropped through `free` or `drop`. `CartGate.gate` also calls `take_heard` through a separate route. Checking only one reader would leave a second path untreated.

The isolated filter retained [97 direct proposals](disclosures-Codex.tsv) formed from confirmed answers, including 28 from train. This does not show the model proposed them. [Eleven competing proposals](attribution-Codex.tsv) expose the inverse problem. It accepted a wrong item, item 99 clamped to two, reversed negation, MB changed to GB, an upper bound changed to a lower bound and unstructured text. It rejected an equivalent 0.032 GB to 32 MB proposal. A hard question-owner veto loses a valid answer explicitly volunteering the sleeve's color. Apply a single owner and polarity check to every producer before a write, including drops, with a specific exception for uniquely named volunteered items.

### 5. Units, references and changing seller evidence

[`_y` and `_same_amount`](../../../agent_v110.py#L1103) parse a short suffix and compare bare numbers or approximate prefix ratios. Speed can lose the denominator. Identical numbers can survive incompatible dimensions. [`_near_within`](../../../agent_v110.py#L948) compares matching or missing unit strings, treats strict limits as inclusive and accepts any qualifying number in a list. The original 21 isolated probes still have eleven matches, four mismatches and six unknowns across versions. The chosen change leaves these shared helpers intact. `SearchRank.value_stated` permits an unknown as a lead. [CartFit.need_stated](../../../agent_v110.py#L11388) demands positive evidence. [CartCheck.review_requirement](../../../agent_v110.py#L11968) can turn a failed match against a known field into a confirmed violation. These different decisions prevent one shared yes/no substitution.

[190 real card records](limits-Codex.tsv) had one parseable decimal capacity. Applying four observed bounds to each produced 722/760 correct comparisons before and 760/760 after. The gains were ten at 0.032 GB maximum, six at 0.128 GB minimum and 22 at 32 GB maximum. A 4 GB minimum was unchanged. These 760 comparisons are synthetic combinations on real seller data. They are not 760 race attempts. The original pilot lost a valid descriptive suffix. The [revised stress panel](stress-Codex.tsv) keeps it and still misreads a bare number, options and a range. Those three need an explicit evidence state before acceptance.

[Chains](../../../agent_v110.py#L8477) stores `refs` by owner and text but `ref_values` by text. Reused wording can collide. Preserve owner, original operator, source listing, path and revision through `ask_trail`, `link_fit`, `Follow.note_match` and `negated_ref`. Never add a reference-only product to the basket. Stop on loops, contradictions, ambiguity or insufficient closing reserve. Missing links cannot establish exclusion by themselves.

[Follow.record_words and unit_sizes](../../../agent_v110.py#L9198) cache by the number of full records. Updating the same ID from an 11 mm spindle to 77 Hz frequency kept stale terms on the final three of six observations. [Invalidation controls](adapt-Codex.json) restored six current observations using six unconditional rebuilds or two rebuilds on actual block changes. The latter was an external invalidation experiment on a known field path. It still needs a path-independent change test, performance measurements and seller replay before use.

### 6. Cart edits happen earlier than final validation

[Runtime.act](../../../agent_v110.py#L2110) checks cancellation, uncertain writes, some opening restrictions and pending choices. General attribute proof is later. `cart_calls` and `note_cart` update quantities and `cart_at`. `approval_context`, `gate`, `review_facts`, `review_objective`, `purchase_hold` and `check_payment_scope` combine caller-specific evidence, order duties, totals and permission. Correcting a late decision cannot undo an edit already dispatched.

[Fresh entry-point visits](entry-Codex.json) deliberately propose the only listing even when unsuitable. No customer contacts are allowed. The model is a deterministic responder. Results are specific to its behavior and the selected shop contract.

| Intervention | Correct purchase or decline, 96 | Lost prior decisions | Purchases of wrong goods | Missed valid orders | Visits editing wrong goods |
|---|---:|---:|---:|---:|---:|
| v110 or previous guard | 56 | 0 | 32 | 8 | 48 |
| Recover explicit condition only | 64 | 8 | 16 | 16 | 48 |
| Compare decimal limits only | 72 | 0 | 24 | 0 | 48 |
| Selected pair on guard | 96 | 0 | 0 | 0 | 48 |
| Pair with experimental pre-edit veto | 96 | 0 | 0 | 0 | 0 |

The selected pair raised shop actions from 404 to 424 and model requests from 804 to 936. Thirty-two visits consumed more model requests. All ended within the supplied 10 or 22 steps. Wrong-goods edits are a suitability measure. Their presence does not establish a separate customer prohibition on editing.

In 28 additional visits the first broad extraction trial reached 18 versus 16, yet lost four valid decisions. Recovered conditions reached an incompatible length, volume or case-sensitive comparator. The selected scope reached 20 with no lost decision. It still bought five unsuitable items and missed three eligible ones. The early veto still edited five unsuitable cases. Those include missing interpretations and a strict centimeter boundary. The veto only recognizes one known set-quantity interface. Its apparent improvement does not justify blocking removals, customer-directed staging, partial kits or shops revealing proof after edits.

The inherited [payment analysis](../review-Codex.md) remains in force. The new [regression evidence](checks-Codex.json) compares decisions and actions with the previous guard. Keep separate the 40 remaining unauthorized payments on the product deck, 11 on concurrent conditions, 84 scheduled misses and earlier seller or edit faults. These panels overlap. None of those counts is an observed Race 61 charge.
