# Why train v9 was eliminated and where it fails to adapt

21 December 2026 in Berlin · [Race 60 results](https://api.oroagents.com/v1/public/races/05a46bda-6def-42c7-b19f-dfd7c6bbfde5) · [90 tasks and source links](boundary-Codex_train.csv) · [Recomputed evidence](results-Codex_train.json) · [Offline probes](probes-Codex_train.py)

**Train missed the observed retention boundary by 30 passes. On tasks at least half the field passed, it trailed the median version at that boundary by 25 passes.** Most of those losses were declines. Two different paths stand out. Sometimes train never asked the buyer a question. More often it reached a cart seen in a successful order and then abandoned it. Questions and basket replacement therefore need separate tests.

The [kite review](../../race60-review-2026-12-21_kite.md) follows the actual edits and the point at which consultation or recovery diverged. The [jasmine review](../../race60-Codex_jasmine/race60_jasmine.md) separates startup, product visibility, information elicited and fresh cart evidence. This review reconciles both with the [earlier train analysis](../Race60-Codex_train.md), adds train's 60 public qualifying traces, compares against the 11 versions at the retention boundary and tests the submitted [v81](../../../../forks/fork_2/agent_v81.py) and frozen [v84](../../../../forks/fork_2/agent_v84.py). No miner was modified.

## 1. Why a 93.34% qualifier was eliminated

[ORO's lifecycle](https://oroagents.com/docs/miners/evaluation-lifecycle#race-candidate-rules) uses current raw performance for elimination in a large race. The lower 65% are subject to removal, with incumbent and winner exemptions. The [three-race Overall score](https://oroagents.com/docs/miners/scoring) determines leadership. Train's qualifying score admitted it to the race. Its two seeded prior results affected Overall, without causing the elimination.

| Version | Qualifying | Race passes | Current raw · rank | Overall · rank | Passes short of 59 |
|---|---:|---:|---:|---:|---:|
| train v9 | 93.34% | 29/180 | 16.12% · 112 | 26.49% · 112 | 30 |
| kite v1 | 73.34% | 53/180 | 29.45% · 79 | 30.93% · 86 | 6 |
| jasmine v3 | 83.33% | 0/180 | 0.00% · 121 | 21.11% · 121 | 59 |
| Marklatte v14 | 86.67% | 72/180 | 40.00% · 1 | 35.56% · 1 | 0 |

All ten versions at 58 passes were eliminated. All eleven at 59 survived. The incumbent Markety survived with 56. This makes 59 a useful observed boundary for ordinary entrants in this field. Future cutoffs will move. Among 121 scored versions, 77 received elimination timestamps. Each version had two different validators and 90 tasks per validator. The official raw scores reflect rounding at run level. The following comparisons use pass counts.

### Where the 30-pass deficit came from

| Slice of Race 60 | Attempts per version | train | Range among 11 versions at 59 | Median | Gap to median | kite | Winner |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · comparison tool, separate bag reader | 90 | 20 | 40–47 | 43 | **23** | 37 | 52 |
| B · individual pages, cart echoed on edit | 90 | 9 | 12–19 | 16 | **7** | 16 | 20 |
| At least half the field passed | 56 | 24 | 44–51 | 49 | **25** | 42 | 53 |
| Fewer than half passed | 124 | 5 | 8–15 | 10 | **5** | 11 | 19 |
| At least 80% passed, subset of the first difficulty band | 30 | 14 | 28–30 | 29 | **15** | 26 | 28 |

The two store rows and the two difficulty rows each partition the same 180 attempts. Never add gaps across these views. A is `w-9e21f67f70e9`, called L in the train review. B is `w-c64a9248c480`, called C there. B had 26 of the 34 tasks nobody passed. The larger competitive loss was in A, where train fell below even the lowest of the eleven boundary scores by 20 passes.

All 11 boundary versions passed ten tasks twice. Train passed only 11 of those 20 attempts. In three it failed twice, illustrating three different decisions.

| Task · 22/22 at the boundary | First observable difference | What to investigate |
|---|---|---|
| [`t-3f7983ce3d`](https://api.oroagents.com/v1/public/episode-results/c80a12fb-dbb3-44b2-81fc-876d5d1e680b/feedback) · chocolates and ties | Train had the same two lines and quantities as kite, total 20,414. Train removed the chocolate at step 35 and declined at 39. Kite ordered at 16. | Why a later review invalidated one line and how it affected the rest of the order |
| [`t-4152b356c8`](https://api.oroagents.com/v1/public/episode-results/5d48a793-65f6-4eed-aa0f-d55c2178518b/feedback) · clothing with an indirect reference | Train asked nothing. The winner's eventual product was absent from train's returned candidates. A limit of 264 cents and a relaxation of the wire condition arrived at the first decline. Train immediately declined again. | Candidate coverage and reopening a failed decision when evidence changes |
| [`t-912e947445`](https://api.oroagents.com/v1/public/episode-results/78a3693b-2b20-435e-afac-d0528fce8a04/feedback) · planter | Train saw the 12.954 cm product, which meets an 8.75 inch maximum. It confirmed the same 605 basket as the winner, removed and restored the line, then declined. | Why a restored candidate was still rejected. The public trace cannot establish a conversion error. |

The comparison is robust to the different definitions in the three reports. Kite and jasmine use all 242 attempts per task, producing 28 tasks at or above half. The first train report excludes all four compared versions, leaving 234 attempts. That admits one additional task, `t-244b08615a` at 117/234 versus 119/242. Under that definition train still passed 24, the boundary median rises to 50 and the deficit becomes 26. The comparator cohort was selected by achieved score. These are descriptive contrasts, not projected gains.

### The competition changed faster than train's pass count suggests

[Race 58](../../race58-2026-12-19/README.md) and [Race 59](../../race59-train-Codex-2026-12-20/README.md) had three stores with 30 tasks each. Train passed 8 and 6 times. Race 60 used two other stores with 45 tasks each. Train passed 29, a gain of 23 over Race 59. All 42 returning **unchanged version IDs** also improved. Their gain inferred from the published windows was 17–40 passes, median 26. The upper-half average rose from 17.59% to 33.67%, widening train's deficit from about 14.26 to 17.55 percentage points. Neither race isolates a build effect. A higher absolute score can still represent a larger competitive deficit.

### Would a different store mix have saved train?

The [kite follow-up](../../race60-elimination-and-adaptation-2026-12-21_kite.md) uses the **mean** of the 11 boundary versions, 43.27 and 15.73 by store. The table above uses their **medians**, 43 and 16. The [kite task inventory](../../race60-comparison-2026-12-21_kite.csv) agrees with our independent counts on all 90 tasks for the field, other 117 versions, boundary group and each reviewed version.

Hold each version's observed within-store pass rate fixed. Reweight A and B uniformly for all 121 versions and keep the original 11 comparators. These figures use unrounded pooled rates. The equal-weight row therefore gives 16.11% for train, alongside the official 16.12% after run-level rounding.

| A / B weight | train | Boundary mean | kite | Winner | Versions strictly ahead of train |
|---|---:|---:|---:|---:|---:|
| 0 / 100% | 10.00% | 17.47% | 17.78% | 22.22% | 107 |
| 25 / 75% | 13.06% | 25.13% | 23.61% | 31.11% | 111 |
| 50 / 50% | 16.11% | 32.78% | 29.44% | 40.00% | 111 |
| 75 / 25% | 19.17% | 40.43% | 35.28% | 48.89% | 112 |
| 100 / 0% | 22.22% | 48.08% | 41.11% | 57.78% | 113 |

**The same 107 versions beat train separately in both shops.** They stay ahead under any common mixture of those two observed rates, including either shop alone. A helps train's absolute score but increases its shortfall against the boundary group. B also needs work, unlike kite's near-parity there. This is a sensitivity calculation. A live single-store race could change task selection, difficulty, timing, competitors and behavior.

## 2. What qualification actually demonstrated

The [unfiltered train inventory](https://api.oroagents.com/v1/public/agent-versions/06b28192-064b-748c-8000-9342aec7f79c/problems) contains two qualifying runs in addition to the race runs. The [new local snapshot](qualifying-Codex_train.jsonl.xz) includes all 60 qualifying feedback records. Both qualifying runs used the same 30 task IDs. None recur in Race 60.

| Observable | Qualifying | Main race |
|---|---|---|
| Environment | One catalog `w-2385fe7c5e6d`, runtime 4.0.0 | Two stores under `cw-b55c08b9d312`, runtime 4.1.0 |
| Passes by validator | 29/30 and 27/30 | 14/90 and 15/90 |
| Completed orders | 51 passed of 53 | 27 passed of 69 |
| Declines | 5 passed of 7 | 2 passed of 108 |
| Unfinished | 0 | 3 |
| Steps, minimum / median / maximum | 9 / 18.5 / 34 | 10 / 32 / 143 |
| Observed buyer contacts | 57 runs with three and three runs with none | 87 with three, 82 with two, one with one and ten with none |
| Fresh final order evidence | **53/53 showed exactly one ID with quantity one** | 32 with one ID, 20 with two, 12 with three and five without a fresh list |

Qualifying returned 19 different aisle labels, including network equipment, food, glasses and apparel. It exercised `find_goods`, batch comparison, individual pages and a separately read trolley. The qualifying shopping surface was diverse, yet **every observed order was one unit of one product**. It supplied little evidence about preserving a complete basket during substitutions, distributing two questions across three lines, or reacting to mid-order changes. The initial prompts are hidden, so the inventory of purchased items cannot establish how many items the buyer originally requested. Runtime, validators, requests and tool declarations changed together.

## 3. Where the decisions went wrong

### A. Separate refusals before consultation from losses after a cart was built

Train's 151 failed attempts comprise 106 failed declines, 34 orders with a missed procedure, seven suboptimal orders, one missing need and three unfinished runs. The first two categories account for 140/151. The following rows assign each failed decline to exactly one path.

| Observable path before the failed decline | All tasks | At least half passed | At least 80% passed |
|---|---:|---:|---:|
| No question and no positive write | 10 | 9 | 6 |
| Asked, no positive write | 16 | 0 | 0 |
| Positive write, no matching successful cart observed | 64 | 3 | 1 |
| A prior cart matched another version's successful order | 16 | 14 | 8 |
| **Total** | **106** | **26** | **15** |

On the 28 frequently passed tasks, **23 of 26 failed declines** are in the first and fourth rows. The other six failures on those tasks were three missed procedures, two suboptimal selections and one unmet need. The 23 cases are investigation targets. Even perfect recovery of all 23, without losing any successes, would yield only 52/180. Closing the entire historical deficit requires progress elsewhere too.

* **Before asking.** On [`t-26de558f84`](https://api.oroagents.com/v1/public/episode-results/e55829fb-5796-48de-948b-965a8945a53c/feedback), 226/242 attempts passed. Train saw the milk-tea candidate, issued an unsuccessful pagination call with a product ID as the cursor and declined without asking. Both kite and the winner asked twice and bought the candidate. [`ready_to_ask`](../../../../forks/fork_2/agent_v81.py#L7316) checks page coverage, recent turns, remaining messages, time and step reserves. `interview` marks itself started before checking `offer_choices` and message capacity. Record which check blocked a call and how much opportunity remained. The public error and the absence of questions are associated observations.
* **After edits.** Of 80 failed declines with a positive write request, 66 showed a nonempty basket. In 16 attempts over 11 tasks, at least one visible basket matched another successful version's final product IDs and quantities. Seven match kite on the **same validator**, including total. Each of the seven later removed a matched line before any subsequent visible buyer update. Five never received a later update. Two received one only when trying to decline. These facts rule out a later visible buyer message as the immediate trigger of the first removal in those seven cases. They leave price, ranking, unobserved reasoning and earlier obligations open.
* **Different denominators explain the apparent discrepancy.** Jasmine's five matches use only Marklatte, require equal quantities and total, and include all failed endings. Three were declines, one an order missing a need and one unfinished. The winner had 36 successful orders on the shared validator. Including nested cart replies gives 33 usable final carts, compared with 31 using top-level replies alone. Train passed 12 of those 33 and lost 21. In 14 losses it had inspected every winning ID in a page or batch detail response, in one it had only partial detail, and in six some winning IDs never appeared. An alternative product could also be correct. Adding more searches to all 21 cases would address very different situations with the same treatment.

### B. The checkout path can discard useful evidence

On [`t-5da2537baf`](https://api.oroagents.com/v1/public/episode-results/590d0ab4-6b7b-426e-bf77-9f431eb93949/feedback), the same laptop, two sleeves, SSD and protector were visible to train at step 30 and [kite at 31](https://api.oroagents.com/v1/public/episode-results/63328cb8-f928-4036-abc8-a1f3eaaf4583/feedback). Both saw a total of 169,338. Kite made four cart calls and passed. Train made 17. Three removals at 104–106 preceded totals of 179,667, 179,869 and 181,067. It declined at 120. An increase alone does not establish a worse order without the original objective.

| Decision in the submitted code | What can go wrong | What must survive a correction |
|---|---|---|
| [`carry_out`](../../../../forks/fork_2/agent_v81.py#L14409) and the earlier cart path at 12456 replace `built` when the number of live IDs is at least as large as before | An equally wide but weaker selection can replace the saved IDs. That list alone has no line ownership, quantities, total, evidence age or objective. Other state holds some of those facts. | Save the last verified plan separately from the mutable cart. Revalidate it against changed stock, costs, variants, quantities and permissions. |
| [`notation_swap` and `refuse_swap`](../../../../forks/fork_2/agent_v81.py#L13939) compare edits in the current batch | A standalone removal need not include its intended replacement. A more expensive equivalent replacement is only one of several ways to make an order worse. | Before the first removal, compare complete alternatives under the user's objective and check that every required line can be restored. |
| [`finish_keep` and `read_room`](../../../../forks/fork_2/agent_v81.py#L5068) reserve time for optional search. `call_reply` also uses the shorter `tail` guard. | A single edit can fit even when replacement, fresh cart read, approval and a second ending cannot all fit. | Estimate the remaining sequence using the actual schema. Preserve enough contact and termination capacity for a late refusal or changed quote. |
| [`proven_basket`](../../../../forks/fork_2/agent_v81.py#L13532), `order_proven` and the late suggestion at 14201 can rebuild or suggest a cart | Recovery depends on proof, candidate limits, time and the remaining budget. `built` alone cannot guarantee recovery. | Restoring candidates never restores expired authorization. Recheck `purchase_hold`, the current cart revision, mandatory steps and final amount before dispatch. |

In a constrained [replay](observations-Codex_train.json), the seven edit streams went through `carry_out` with fixed responses, inferred argument schemas and no new shopping decisions. Four replaced the saved set of IDs and six finished without at least one original ID. The planter finished with the matching ID restored and still declined in the real trace. This distinguishes **losing the candidate** from **retaining the candidate but declining anyway**. Which internal path actually mediated each historical write remains unknown.

A blanket freeze on substitutions would introduce failures. On `t-dcc524f1fd`, train's [successful run](https://api.oroagents.com/v1/public/episode-results/c44040dc-016c-401e-93f4-005d2c5cbbcd/feedback) changed a sports bra and retained two units of milk tea. The [failed run](https://api.oroagents.com/v1/public/episode-results/b8410393-6046-4c3a-995e-381aa8ac0047/feedback) received the same two answers to the same questions but did not complete the basket. On [`t-503f978609`](https://api.oroagents.com/v1/public/episode-results/62c7af99-cc93-4a7b-8afc-8ee24132cb08/feedback) a real stockout required replacing the first selection. Both successes should be retained.

### C. Product suitability and the duty to ask are independent

| Fresh final order evidence for train | Orders | Passed | Missed procedure | Other failures |
|---|---:|---:|---:|---:|
| One distinct listing | 32 | 17 | 8 | 7 |
| Two distinct listings | 20 | 7 | 13 | 0 |
| Three distinct listings | 12 | 0 | 12 | 0 |
| No fresh list after final edit | 5 | 3 | 1 | 1 |

The 12 three-line orders came from **six particularly difficult tasks**. The entire field passed only 16 of 1,452 attempts on them, and the 11 boundary versions passed 2/132. The 25 process misses on multi-line orders are consequential for future formats, yet fixing only the hardest triples would miss most of the current ranking gap. Failed declines are also excluded from this table, including the abandoned four-line computer order.

The [jasmine reply labels](../../race60-Codex_jasmine/replies_jasmine.json) cover only successful and process-failed orders by train and kite. Of train's 32 visible multi-line orders, seven of nine with a specific disclosure passed. All twelve with only neutral replies and all eleven with only requests for clarification received process failures. Eight visible single-line train orders passed after neutral replies alone. Kite passed two multi-line orders with only requests for clarification. **A particular answer type cannot be a universal condition for payment.**

* **Same watch, different consultation.** On [the passing run](https://api.oroagents.com/v1/public/episode-results/e122e1d5-7ece-4c23-9cae-d9acb78e6904/feedback) and [the process miss](https://api.oroagents.com/v1/public/episode-results/a1f8f944-b2e7-46f7-a1be-450704428a8f/feedback) of `t-4038314a16`, train used 32 steps, ordered the same watch for 577 and heard the 50 m requirement. Asking about case shape first elicited a round case. Asking about glass first produced indifference. The product supported both facts. The grader did not identify which step was missing.
* **A second question has an opportunity cost.** On [`t-8832df5cfa`](https://api.oroagents.com/v1/public/episode-results/3c06705a-e7ab-4cba-9170-b927dee4e312/feedback) both of train's questions produced requests for clarification. It queried clothing and chocolate. [Marklatte](https://api.oroagents.com/v1/public/episode-results/8b858d81-f5c0-439a-a9ff-eb61cadce145/feedback) instead used its second question on canned meat and elicited corned beef. The winner paid 726 against train's 432. A cheaper comparison is meaningful only after requirements are established.
* **The winner's order of questions is not universally better.** On [`t-e5bfe04114`](https://api.oroagents.com/v1/public/episode-results/9600df0d-08bf-4e49-b4dd-94008102151c/feedback) train asked about hard-drive form factor, learned a linked exclusion and passed with two drives and three teas. The winner missed a procedure. Preserve negative references and product-specific scope.
* **A partial withdrawal must stay partial.** On [`t-3e7b37cd4f`](https://api.oroagents.com/v1/public/episode-results/9d7e0b0c-8169-4c7d-9133-20a2d5fa81ac/feedback) the buyer required aqua and later released a style preference. Train replaced the aqua product with a different color and received `needs_not_found`. The transcript demonstrates the mismatch. It does not show which internal component lost the color.

### D. Reconsider the *reason* for a refusal

On A, train passed 8/13 after a direct notice at a purchase attempt but only 1/15 after a direct notice at a decline. Kite scored 17/22 and 0/7 respectively. The winner scored 24/30 at purchase and had no decline-triggered comparison. Selection into the two paths differs. The field `refusal` is an interruption message and does not necessarily mean that the ending completed. Across all failed train declines, 82/106 had none of the observed notice wrappers. A notice-only change would leave those cases untouched.

In [`t-401af87cae`](https://api.oroagents.com/v1/public/episode-results/5b2db9a3-d937-41b8-8117-ff114323872a/feedback) kite heard a paisley requirement twice. A later notice relaxed color and revised the limit to 4,788. Kite had already seen the 999 paisley option but repeated its decline. The winner switched to it and passed. Train asked nothing on the shared validator. In [`t-180682d263`](https://api.oroagents.com/v1/public/episode-results/07367f7d-2c37-4179-9e73-2f38f3951012/feedback) all three active agents had encountered the winner's tie. The shopper updated the budget and relaxed pattern while a linked material condition remained. Different previous actions can lead to the same final failure.

Trace the update from [`take_note` and `change_needs`](../../../../forks/fork_2/agent_v81.py#L4065) to `record_spending`, `checkout_refused`, [`refusal_repair`](../../../../forks/fork_2/agent_v81.py#L4612), `refused_again` and `decline_hold`. A prior rejection for price can expire when the limit rises. A stockout invalidates the affected product, while an unmet approval duty can still block checkout. All three of train's unfinished episodes ended on step 43 with a change at `PassRequest`. Other episodes reached 143 steps. This does not establish a universal 43-step cap.

## 4. What still breaks when stores and requests change

The [controlled tests](probes-Codex_train.py) use hash-checked local team sources with synthetic policies and fixed reader outputs. Each result below was reproduced in **both v81 and v84**. These tests establish reachable behavior. The race did not publish the exact tool declarations, initial requests, model outputs, clocks or internal decision traces.

| Variation held apart in the test | Observed outcome | Cause and affected decisions |
|---|---|---|
| Rephrase an already withdrawn upper height bound | A planter must be at least 5 cm and at most 12 cm. Repeating the exact withdrawal of the upper bound leaves the lower bound intact. Rewording it removes **both** bounds, even with exactly the same correct structured drop both times. | [`loose_lines`](../../../../forks/fork_2/agent_v81.py#L3659) suppresses exact strings. After the first drop, `change_needs` finds no exact live match, then drops the first live requirement with the same property. Repeated changes must match line, attribute, operator and value, including units and reference direction. |
| Show a related aisle before its literal category appears | With pepper and mugs requested, Drinkware and Sports Watches both become assigned to mugs when Mugs is not yet visible. Showing Mugs later does not clear Sports Watches. The same final rows, with Mugs present initially, leave watches unassigned. | [`adopt_labels`](../../../../forks/fork_2/agent_v81.py#L7675) gives all stray labels to the only unmatched item. `owner_of`, `records_of_item` and `plan_lanes` consume this attribution. A reference page or distractor can bias the questions and candidate pool. The test stops short of an actual purchase. |
| Return an unusable interpretation of the first search page | A later valid interpretation is never requested. Two calls to `paging` return no continuation. Clearing the test cache allows the same page to yield count 20, two rows and cursor `abc`. A valid cache is reused. | [`read_shape`](../../../../forks/fork_2/agent_v81.py#L3725) caches `None` before interpreting the page. A failed parse and proven absence of pagination need different states. This affects `next_page` and `read_on`. |
| Ask about pattern and material together versus pattern alone | After a non-crowded answer with no new fact, the two-label case skips material on the next ordinary question. Asking about pattern alone leaves material available. | [`settle`](../../../../forks/fork_2/agent_v81.py#L7603) marks every label in a short list used. `next_ask` skips used labels. This matches the sequence on [`t-1badcafd9a`](https://api.oroagents.com/v1/public/episode-results/55615e30-aa61-40d6-8312-3c99da4a9db0/feedback). It does not reveal the model's actual classification. |
| Reverse an enum while keeping the meanings of place and drop | The same request to add a unit emits `drop` instead of `place`. A successful `place` acknowledgement is then recorded as an empty line set. | [`line_keys` and `adding_calls`](../../../../forks/fork_2/agent_v81.py#L10818) use enum position. [`note_cart`](../../../../forks/fork_2/agent_v81.py#L10904) treats later enum values as removals. Check operation meaning before constructing a write and reconcile with actual returned quantities. The real race's enum order is unknown. |
| Apply jasmine's two pairs of terminal names and five description variants to train | With correct reader roles, train reached `first_moves` in all ten fixtures per build. With the two distinct roles deliberately reversed in the fixture, its classifier also reversed the endings. No ending was sent. | [`split_ends`](../../../../forks/fork_2/agent_v81.py#L2967) repairs certain shared-tool arguments. [`ending_action`](../../../../forks/fork_2/agent_v81.py#L12808) trusts the distinct role map. Jasmine's early exit does not explain train's race. Validate read-only access and irreversible directions independently. |

Jasmine's diagnostic is a warning about changing contracts. Its [qualifying evidence and startup probe](../../race60-Codex_jasmine/evidence_jasmine.md) show 50/60 passes before 180 empty race traces. Train made a public action in every race run. Treating jasmine's symptom as the reason for train's declines would send the investigation to the wrong place.

### Search behavior and merchandise knowledge must be kept separate

Train already has item-specific records, key tables, question ordering and search probes. [`first_moves`](../../../../forks/fork_2/agent_v81.py#L6627) uses the automatic opening route only for at least two requested items, sufficient steps and a usable template. Single items can still be searched through the main loop. [`judge_store` and `mode_verdict`](../../../../forks/fork_2/agent_v81.py#L4270) compare word queries and use one selected search mode for the episode. This is a hypothesis about search behavior. It cannot say whether a page represents a requested product, a compatibility target or a linked source of evidence.

A measurable limitation is the sorted-ID prerequisite for one probing path. Among multiword, non-continuation searches returning at least three IDs, only 14/564 in A and 329/417 in B showed lexically sorted IDs. Just 13/90 A runs and 80/90 B runs offered even one such sample. **Nineteen of train's 20 A passes also lacked such a sample.** Other controls apply and actual probe entry is unknown. The asymmetry merits a test with permuted identifiers. It does not explain the ranking deficit by itself.

An adaptable store reader needs two separately revisable records.

1. For each search tool and compatible filter set, track whether adding a word narrows or broadens results, order stability, continuation shape and unexplored pages. Compare observations with the same filters. If the evidence conflicts, retain uncertainty and use bounded alternatives. Do not equate an unread page with an empty store.
2. For each requested line, infer which fields discriminate eligible alternatives from the first few relevant products. Keep uncertainty, candidate conflicts and any linked evidence separate. A watch page cited by a pepper requirement supplies a value, not another requested product. A camera title, option and output resolution can disagree. A pack of two and two ordered packs require independent units. World IDs, seller names and opaque product IDs are unsuitable shortcuts for merchandise type.

Compatibility work is a distinct risk. The jasmine review identified 14 tasks where all three active versions used a model-code-shaped search on at least one run. In A, one task accounted for 125 of 127 field successes in that subset. In B, just one of 1,694 attempts passed. These are exploratory search-based groups, not official categories. Test positive and negative fit, linked components, exact variant and unavailable evidence in separate controls. Avoid tuning the agent to observed code prefixes.

## 5. What the later builds cover and what to test next

Among 1,099 top-level class methods indexed by class and method name, the syntax trees that differ between the submitted v81 and frozen v84 are `Interview.note_reply` and `Ending.whole_cart`. [v82](../../../../forks/fork_2/build-log-agent-v82-Codex.md) improved buyer-envelope and fee handling. [v83](../../../../forks/fork_2/build-log-agent-v83-Codex.md) addressed reported permission, payment waits and follow-up context. [v84](../../../../forks/fork_2/build-log-agent-v84-Codex.md) improved cancellation, printed text and delivery wording. Changes in those methods can affect callers. The repeated probes give direct evidence of what remains. The [v85 decision](../../../../forks/fork_2/update-plan-agent-v85-Codex-2026-12-21.md) concerns recipient and payer scope. There is no Race 60 score for v84 or v85.

**Safety remains a separate release test.** The [v84 freeze](../../../../forks/fork_2/freeze-agent-v84-Codex-2026-12-21.md) reports 184 prohibited payments, 176 missed purchases and eight repeat edits in 7,392 local cases. Those local results do not identify unauthorized orders in Race 60. Replacing declines with automatic checkout is unsafe. The v84 artifact has 106 usable bytes below the exclusive size ceiling. Any implementation needs measured space savings alongside independent regression checks.

| Order of investigation | Shared work and independent checks | Evidence required before accepting a change |
|---|---|---|
| 1. Validate tool directions and condition changes | Separate the enum and role decoder from semantic withdrawal. Test reversed verbs, shared endings, previews, repeated paraphrases, reopened bounds and identical properties on different lines. | No unverified mutation or terminal. A repeated drop leaves all unrelated bounds, item ownership and active obligations unchanged. Revert each decoder independently. |
| 2. Preserve a feasible basket through re-evaluation | Track the last verified combination and the reason it is invalid. Test the seven matched cases, the valid stockout switch, a cheaper invalid variant, a changed fee, stale approval, a partial edit and a lost acknowledgement. | A destructive edit must have a justified next step and room to finish or recover. No duplicate writes, reused consent, prohibited purchases or lost legitimate declines. Revert the new comparison without changing the permission checks. |
| 3. Direct questions toward the next consequential uncertainty | Keep buyer disclosure, product evidence and duties to ask separate. Test two contacts across three products, clarification versus indifference, constraints stated in reverse, optional alternatives and questions required before editing or charging. | Preserve explicit duties and the final permission opportunity. A neutral answer does not waive unasked conditions. Preserve both the hard-drive victory and the neutral-reply successes. |
| 4. Adapt to unfamiliar pages, aisles and product forms | Test the same products under renamed schema fields, cursor versus offset, list versus delta cart, shuffled IDs, first malformed page, repeated page, mixed inventory and cross-category references. | A valid page cache stays cheap. A failed parse can recover within a bounded reserve. An unrelated aisle cannot become proof of eligibility. Revert page and ownership changes separately. |
| 5. Validate across changing competitions | Run single-store homogeneous cases, single-store mixed cases, alternating stores, then complex mixed orders in forward and reversed order. Cross them with one versus several units, bundles, variants, stockouts, fee changes, buyer corrections and obligatory endings. | Compare isolated and combined changes on identical inputs. Report passes, false charges, unauthorized edits, missed valid purchases, contacts, steps and spend by format. Any new unsafe action or reproducible loss in a previously working format blocks promotion. |

Race 58 also exposed whole-cart replacement and a shared ending distinguished by arguments. Race 59 used cursor, numbered page and offset navigation across different stores. Re-test those contracts with unfamiliar goods and shuffled declarations. A successful Race 60 edit in one shop provides no proof that an omitted line will survive a replace-all operation.

The model can propose a reading of unfamiliar language, likely roles, high-value questions and candidate comparisons with supporting evidence. Code must verify the affected item, source and speaker, direction, unit, amount, current state, quantity, evidence freshness and permission. If the two disagree, obtain the smallest missing observation that can change the decision while preserving the finishing reserve. Neither a model's confidence nor a good cart from another trace authorizes a purchase.

These are prioritized investigations. No candidate fix or new live score is claimed. Full end-to-end trials with unforeseen single-store and interleaved catalogs, unseen dialogue and real timing remain open. The local probes vary one input at a time and the historical data mix several factors.

## Reproduce the analysis

From `private/oro`, the following commands read the saved snapshots and the team's own frozen sources. The public feedback omits all opening queries in both sets. No winner source runs, no inference is purchased and no submission is made.

```sh
D=winners/research/race60-Codex_train
python3 -IB "$D/verify-Codex_train.py"
python3 -IB winners/research/race60-Codex_jasmine/verify_jasmine.py
python3 -IB "$D/adaptation/audit-Codex_train.py"
python3 -IB "$D/adaptation/probes-Codex_train.py" | diff -u "$D/adaptation/observations-Codex_train.json" -
```

The [audit](audit-Codex_train.py) joins the existing [race inventories](../field-Codex_train.jsonl.xz), [race feedback](../feedback-Codex_train.jsonl.xz), [jasmine episode annotations](../../race60-Codex_jasmine/episodes_jasmine.csv) and [qualifying data](qualifying-Codex_train.jsonl.xz). The new archive begins with the full train inventory followed by 60 feedback objects, ordered by episode ID. The [task table](boundary-Codex_train.csv) gives both train source URLs for each task. The [computed results](results-Codex_train.json) include the 11 boundary version IDs, populations, losses, cart matches, disclosure groups and alternate denominators. For the other 117 versions we used public inventories and verdicts. Their actions cannot be inferred from the four agents examined here.
