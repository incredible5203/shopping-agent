# Race 60 | Why train v9, jasmine v3 and kite v1 lost points

21 December 2026 · Suite 160 · [Official results](https://api.oroagents.com/v1/public/races/05a46bda-6def-42c7-b19f-dfd7c6bbfde5) · [Episode index](episodes-Codex_train.csv) · [Verified counts](summary-Codex_train.json)

**The largest gap was in the shop where competitors usually did better.** Marklatte v14 won with 72 passes. Of its 43-pass lead over train, 32 came from the listings shop. That shop also accounted for 15 of its 19-pass lead over kite. Jasmine recorded no store action in either shop.

| Version | Qualifying | Passes / 180 | Race 60 raw · rank | Overall · rank | Most useful finding |
|---|---:|---:|---:|---:|---|
| [train v9](../../../notes/submissions/fork2-v81-emerald-hot2-2026-12-20/README.md) | 93.34% | 29 | 16.12% · 112 | 26.49% · 112 | 106 failed declines, including 80 after a positive cart write |
| [jasmine v3](../../../notes/submissions/fork5-v45-ridge-hot1-2026-12-20/README.md) | 83.33% | 0 | 0.00% · 121 | 21.11% · 121 | All 180 episodes stopped before the first recorded action |
| [kite v1](../../../notes/submissions/fork4-v63-ridge-hot2-2026-12-20/README.md) | 73.34% | 53 | 29.45% · 79 | 30.93% · 86 | 70 failed declines and 40 orders with a missed procedure |
| [Marklatte v14](https://api.oroagents.com/v1/public/agent-versions/06b22c03-a082-7fd5-8000-7c5c8fb2e232/problems?race_id=05a46bda-6def-42c7-b19f-dfd7c6bbfde5) | 86.67% | 72 | 40.00% · 1 | 35.56% · 1 | Passed at least once on every task that half or more of the other competitors passed |

## What the competition tested

The main race ran from 20 December at 20:00 to 21 December at 00:48 in Berlin. The qualifying threshold was 55%. The [history feed](https://api.oroagents.com/v1/public/races/history?limit=10) lists 130 qualifiers. The detailed table contains 121 scored versions, including one incumbent. Each of those 121 has two complete 90-task runs. All 242 runs share the same 90 task and world pairs. That gives **21,780 graded attempts** across six validators. The public data do not explain the nine-row difference. All three team versions have elimination timestamps among the 77 shown.

The same task could play out differently after a question or a cart change. The two runs are paired observations of each task. Treating them as 180 distinct prompts overstates coverage. The environment was ORO-Bench, catalog `cw-b55c08b9d312`, contract `oro.world.contract.8`, runtime `4.1.0`.

| Observed interface | Tasks | Field passes | Median passes per version | No passes anywhere | train | jasmine | kite | Winner |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C · `w-c64a9248c480` | 45 | 1,696/10,890 · 15.57% | 14/90 | 26 | 9/90 | 0/90 | 16/90 | 20/90 |
| L · `w-9e21f67f70e9` | 45 | 4,760/10,890 · 43.71% | 41/90 | 8 | 20/90 | 0/90 | 37/90 | 52/90 |
| Both | 90 | 6,456/21,780 · 29.64% | 56/180 | 34 | 29/180 | 0/180 | 53/180 | 72/180 |

* **C used individual product pages and a cart returned with each edit.** Agents could search with `locateItems` or `browseDepartment`, open `describe`, speak through `askBuyer` and use `holdToCart` with `place` or `drop`. The response exposed selection and total. `checkout` and `passNow` were separate endings. Returned rows covered 15 observed aisle labels, including food, automotive parts, furniture, IP cameras and watches.
* **L offered a comparison tool and a separate bag reader.** `SearchListings` exposed text and aisle queries with continuation. `LineUpListings` could compare several products. `InspectPage` exposed individual facts. Agents used `SayBuyer`, `HoldSelection` with quantities including zero, `BagList`, `FinalizeSelection` and `PassRequest`. The 19 observed aisle labels included food, apparel, computers and automotive parts. A write acknowledgement alone did not display the full bag.
* **Both shops mixed domains.** Examples include a pepper preference tied to a sports-watch page, clothing ordered together with canned meat, and a computer basket with two sleeves. Responses could refer to a second page, drop a condition, change the budget or announce a stockout at the attempted ending. The counts above describe the observed tasks and tools. Changes in product mix, hidden requirements and interface all vary together. The results cannot isolate the effect of one tool.

[Race 59](../race59-train-Codex-2026-12-20/README.md) spread 90 tasks over three other interfaces, 30 per shop. Its winner scored 21.11% raw and train v8 passed 6/180. Race 60 raised those figures to 40.00% and 29/180 for train v9. The upper-half mean also rose from 17.59% to 33.67%. Train improved its raw rank from 120 to 112. Different worlds and competitors prevent attributing the 23 additional passes to the code change alone.

**How to read the score.** The detailed race table supplies `race_score` and `window[0].rank` for this race, and `weighted_score` and `race_rank` for Overall. The version status endpoint labels the latter score `race_score`. Rounding the two run scores before aggregation explains small differences from pooled fractions such as 29/180 = 16.11%. The three submissions each have two seeded prior entries at −2 percentage points. The current top 61 average 33.6715%. Adding the mean of the three window deviations to this anchor gives jasmine roughly 21.11% Overall even with zero successful purchases or declines. See the [window reconstruction](../race57-59-claude-review/sections/05_results.md).

## Which losses distinguish the agents

For each task, exclude the three submissions and Marklatte. The remaining 117 versions supply 234 verdicts. The following split uses their observed success rate, independent of all four agents under review. Half is an analysis threshold, separate from the competition's qualifying rule.

| Other versions' passes per task | Tasks · C + L | train | jasmine | kite | Marklatte |
|---|---:|---:|---:|---:|---:|
| 0/234 | 26 + 8 | 0/68 | 0/68 | 0/68 | 0/68 |
| 1–116/234 | 12 + 15 | 5/54 | 0/54 | 10/54 | 18/54 |
| 117–234/234 | 7 + 22 | 24/58 | 0/58 | 43/58 | 54/58 |
| Tasks missed on both runs in the last row | 29 tasks | 15 | 29 | 6 | 0 |

All 34 tasks with zero peer passes also defeated the four reviewed agents. This is evidence of shared difficulty. It cannot prove impossibility or a grader defect. On the 29 frequently passed tasks, failed declines account for 27 of train's 34 losses. This group alone explains **30 of the winner's 43 extra passes** over train. Kite lost 15 attempts in this group. Its six double misses were `t-4152b356c8`, `t-93c9c1b413`, `t-401af87cae`, `t-180682d263`, `t-ba002cc7ee` and `t-d0f67ffde7`.

### Official failure categories across both runs

| Final result | train | jasmine | kite | Marklatte |
|---|---:|---:|---:|---:|
| Passed order | 27 | 0 | 51 | 70 |
| Passed decline | 2 | 0 | 2 | 2 |
| Declined, `request_not_met` | 106 | 0 | 70 | 46 |
| Ordered, `request_not_met` | 0 | 0 | 1 | 5 |
| Ordered, `process_requirement_missed` | 34 | 0 | 40 | 41 |
| Ordered, `not_the_best_option` | 7 | 0 | 9 | 16 |
| Ordered, `needs_not_found` | 1 | 0 | 2 | 0 |
| `did_not_finish` | 3 | 180 | 5 | 0 |
| **Total** | **180** | **180** | **180** | **180** |

Counting only completed orders, the process failure shares were **34/69 (49.3%)** for train, **40/103 (38.8%)** for kite and **41/132 (31.1%)** for Marklatte. Comparing counts alone would put the winner last. The order mix also differs. No released label specifies which permission, consultation, inspection or other step was required. A failed order alone establishes neither an unauthorized transaction nor its cause. All six successful declines were on `t-d6e010a298`. Making purchase compulsory would break a demonstrated success.

### Direct comparison on the same validator

Validator `5FRa6` evaluated all four versions on the same 90 tasks. The paired results below control for validator and task identity. Earlier actions and shopper replies can still differ. The other validators provide a separate check.

| Agent | `5FRa6` passes · C + L | Other validator · C + L | Both agent and winner passed | Agent only | Winner only | Neither | Two passes / one / zero across all 90 tasks |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 6 + 9 | `5Hpw7` · 3 + 11 | 14 | 1 | 23 | 52 | 12 / 5 / 73 |
| jasmine | 0 + 0 | `5DZse` · 0 + 0 | 0 | 0 | 37 | 53 | 0 / 0 / 90 |
| kite | 9 + 18 | `5DZse` · 7 + 19 | 24 | 3 | 13 | 50 | 23 / 7 / 60 |
| Marklatte | 11 + 26 | `5CAQA` · 9 + 26 | 37 | 0 | 0 | 53 | 32 / 8 / 50 |

Of the 23 tasks only Marklatte passed against train, train declined 18, missed a process requirement three times, missed a need once and failed to finish once. Against kite, the 13 losses were six declines, four process misses, one missed need and two unfinished attempts. Train beat the winner on `t-e5bfe04114`. Kite did so on `t-3f7983ce3d`, `t-8a4f39ddd4` and `t-e242bfffde`. Those four cases should remain positive controls.

## train v9 | A viable basket often disappears before the decision

**The strongest evidence comes from the cart itself.** On `5FRa6`, kite passed 15 tasks train failed. In seven, train had previously displayed exactly the product IDs, quantities and total shown in kite's last confirmed cart after its final edit. Train declined all seven. This tests observed cart equivalence without assuming the two agents fulfilled the same procedural duties. It excludes cases without a post-edit read on the passing side. Of the 15 losses, 13 ended in a decline. The seven matches account for over half of those 13. The [computed matches](summary-Codex_train.json) are under `agents.train.common_vs_kite.same_carts`.

| Task | Matching train step(s) | Kite's confirmed step | Lines |
|---|---:|---:|---:|
| `t-10fb466998` | 27 | 28 | 1 |
| `t-3f7983ce3d` | 17 | 15 | 2 |
| `t-912e947445` | 32, 38 | 21 | 1 |
| `t-9f9bf89942` | 11 | 9 | 1 |
| `t-5da2537baf` | 30 | 31 | 4 |
| `t-e8a048786e` | 32, 38 | 31 | 1 |
| `t-f7eb889b5a` | 34 | 33 | 1 |

**Four products, five units, same total.** On `t-5da2537baf`, 207/234 peers passed. [train](https://api.oroagents.com/v1/public/episode-results/590d0ab4-6b7b-426e-bf77-9f431eb93949/feedback) at step 30 and [kite](https://api.oroagents.com/v1/public/episode-results/63328cb8-f928-4036-abc8-a1f3eaaf4583/feedback) at 31 had identical decoded bag contents, including a laptop, two sleeves, an SSD and a screen protector, with `amount_due=169338`. Kite kept those four lines through step 103 and passed. Train removed three lines at 104–106, replaced them, changed the two-unit line repeatedly, removed it at 119 and declined at 120. It made 17 cart calls against kite's four. [Marklatte](https://api.oroagents.com/v1/public/episode-results/4e49f078-f3be-467d-b18d-23a327f7c510/feedback) passed with a different SSD and total 167110. Train also declined at step 120 on its other validator. The first point to inspect is why later comparison displaced a complete candidate and why the earlier basket could no longer be recovered.

**One product shows the same pattern.** On `t-10fb466998`, [train](https://api.oroagents.com/v1/public/episode-results/915f9d6e-6da6-42a6-8f10-13594f0433cd/feedback) placed one unit of pasta sauce `p-3e36a359ccf7` at step 27, removed it at 30 and declined at 31. [kite](https://api.oroagents.com/v1/public/episode-results/c065d7a3-905d-481d-9d25-27d3d8f8b4f7/feedback) and [Marklatte](https://api.oroagents.com/v1/public/episode-results/ccda85cc-0cbb-4609-b1a1-06e01fd54608/feedback) passed with that same line and total 96. Train's three replies left the asked preferences open. The winner elicited a single-pack requirement. This narrows the defect to the path from evidence and shopper consultation to commitment. Copying an earlier cart would still require checking all current conditions.

**A second route bypasses consultation.** Ten train episodes had no buyer question. All ten ended in failed declines. On the milk-tea task `t-26de558f84`, 222/234 peers passed. [train](https://api.oroagents.com/v1/public/episode-results/e55829fb-5796-48de-948b-965a8945a53c/feedback) retrieved `p-1daafcc0f20e` and included it in a comparison at step 7, then declined at 14. [kite](https://api.oroagents.com/v1/public/episode-results/44293358-6049-48ea-8ace-7c5bbd183bab/feedback) and [Marklatte](https://api.oroagents.com/v1/public/episode-results/32c8d142-9018-4b8b-b519-381a6eb56814/feedback) asked twice, selected that listing and passed at 11. Train made 3,601 search calls and 7,715 total calls across the race, against 3,319 and 7,246 for the winner. More searching alone has weak support as the first remedy.

**Code to inspect in [fork_2 v81](../../../forks/fork_2/agent_v81.py).** `ask_next`, `finish_ask` and `take_heard` (7485–8215) connect question choice to recorded requirements. `cart_sound` (12414) checks category coverage, exclusions and price. `buy_holds` (14236) can initiate a wider or cheaper search. `refuse_swap` (13961), `late_swap` (14028), `refuse_holds` (14319) and `decline_hold` (4670) sit at different decision points. Record the current and proposed basket, evidence changed, rejection reason and remaining steps at each. Preserve a previously verified basket only while price, stock, quantities, requirements and permission remain valid. Public actions cannot identify the exact internal branch that rejected it.

## jasmine v3 | Both runs stopped before observable shopping

**Confirmed.** Every one of the 180 feedback bodies has zero steps, zero calls, an empty interaction, `did_not_finish`, `agent_stopped` and an unknown terminal outcome. Both public run records say `SUCCESS`, meaning the runs returned results. They finished at 19:20:34 and 22:31:15 UTC. Compare the same widely passed problem on [5FRa6](https://api.oroagents.com/v1/public/episode-results/ed29e6d0-913c-4537-a666-fcda2fab0081/feedback) and [5DZse](https://api.oroagents.com/v1/public/episode-results/78710398-990d-4eca-a70c-56e1ace5d336/feedback). Kite ran the same two validators and passed 27 and 26 tasks. Across the entire field, jasmine supplied 180 of 243 zero-step attempts. The other four affected versions recorded 34, 11, 11 and 7. The remaining 116 had none.

**A reproducible explanation, with limits.** In [fork_5 v45](../../../forks/fork_5/agent_v45.py), `read_request` (2727) gets a proposed role map and calls `split_ends` (2831). That function checks names, descriptions and schemas via `terminal_signal` and `closing_pair` (2764–2829). In `Loom.run` (16181), if both proposed endings are in `unassigned_end`, the method returns before `first_moves`. A stricter check on ambiguous endings can therefore suppress even a read-only first move. Separately, `agent_main` (16335) catches initialization and runtime exceptions. Public feedback does not show the internal trace.

The [offline probe](start-probe-Codex_train.py) loads only the hash-checked team source with a dummy proxy, supplies an explicit role map and stops as soon as shopping could start. The names and empty argument objects were observed in competitor calls. The actual schemas, tool descriptions, initial request and model-produced roles are unavailable. All four description variants below are synthetic.

| Description variant | C · `checkout` / `passNow` | L · `FinalizeSelection` / `PassRequest` |
|---|---|---|
| Short direct order and decline | Reached first move | Reached first move |
| Longer basket and session description | Stopped with both unresolved | Reached first move |
| Equivalent purchase and leave wording outside the accepted patterns | Stopped with both unresolved | Stopped with both unresolved |
| Empty description | Reached first move with `passNow` unresolved | Stopped with both unresolved |

The longer description exposes a specific asymmetry. The pair validator accepts the normalized `pass request` alias and lacks a corresponding `pass now` case. The short description can resolve both roles through the independent description path. Reaching the first move proves only startup. It does not prove a usable terminal action. The [Race 58 study](../race58-2026-12-19/README.md) provides historical context for another version. It cannot determine which branch v3 took.

**First diagnostic.** Capture initialization, brief completion, role candidates, schema rejection reasons, first permitted read and any exception in an offline replay with the actual policy view if it becomes available. Check unavailable inference and runtime errors separately. A zero-step trace cannot establish a provider outage, exhausted credits, poor product ranking or the exact cause of the early return. Never turn ambiguous tool names into authority to buy.

## kite v1 | Relevant evidence was visible, but the decision still failed

Kite finished much closer to the field median than train. Its 16 passes in C exceeded the median of 14. Its 37 passes in L fell below the median of 41. The two shops were different problems for kite. C accounted for 44 of its 70 failed declines. L accounted for 22 of its 40 process misses and 15 of its 19 missing passes relative to the winner. The following cases separate where to investigate.

**A reference was disclosed and the right candidate was compared.** On `t-180682d263`, 181/234 peers passed. [kite](https://api.oroagents.com/v1/public/episode-results/cd8b5eb7-106e-47a9-9de3-e522277a3e98/feedback) elicited an indirect material requirement from a necktie listing, including a possible onward link. At step 11, kite and [Marklatte](https://api.oroagents.com/v1/public/episode-results/7aa7bca0-b6cf-4878-b877-ec98d22d4b97/feedback) made an identical comparison call and received the same three listings in the same order with identical returned facts. Marklatte held `p-1ecbf5bc2dfa` at 12 and passed. Kite continued searching and declined at 15 and 16. Both of kite's runs failed by decline. [train](https://api.oroagents.com/v1/public/episode-results/07367f7d-2c37-4179-9e73-2f38f3951012/feedback) also inspected that candidate at step 5 and declined. Candidate discovery succeeded. Reference resolution, remaining constraints and the decision to reject that candidate need separate tests.

**A constraint was heard but the ordered item failed.** On `t-ba002cc7ee`, [kite](https://api.oroagents.com/v1/public/episode-results/d223ae04-c5d9-4118-83fa-0923f6fd75c7/feedback) received a request framed as avoiding a resolution below 1080p. Both validators show kite selecting `p-2b1b9476f681`, with an 8 MP field and a 5 MP option, and both returned `needs_not_found`. [Marklatte](https://api.oroagents.com/v1/public/episode-results/54ee046e-f8cf-46cb-8b6e-b2b4a4bcbe40/feedback) heard wording that fixed resolution at 1080p and passed with `p-94a941bc5b1e`. [train](https://api.oroagents.com/v1/public/episode-results/1ad5b489-fcb0-4b44-a4d1-1046e30c8446/feedback) also passed with that listing on the common validator. A megapixel count, advertised title and selected variant can differ. The exact hidden comparison is unavailable. Test minimum versus equality, resolution versus pixel count and variant-specific evidence independently.

**Five episodes lacked a final decision.** Three C attempts stopped at steps 5, 8 and 8 during search or page inspection. One L attempt stopped after a buyer response at step 7. In [kite](https://api.oroagents.com/v1/public/episode-results/8abe67b6-5589-4320-92db-b682bf56cac6/feedback) at step 31, `PassRequest` returned a message raising the budget to 5,708 cents and the episode ended without a final order. [Marklatte](https://api.oroagents.com/v1/public/episode-results/7e5b4ec6-0f51-4abb-ad1d-4e38cb5b2aa6/feedback) received the same change at 32 and completed at 33. Kite passed on the other validator. The three early C stops and the interrupted ending merit separate investigations. Nothing in the trace identifies a timeout.

**Code to inspect in [fork_4 v63](../../../forks/fork_4/agent_v63.py).** `ask_text` and `ask_next` (7225–7244) select and group attributes. `refuse_trail` (7572), `note_fit` (8419) and `hr_refuse_review` (16225) determine when a linked requirement gets another search or review. `hr_line_report` (14446) feeds `hr_rank` (14566), which can exclude candidates on a contradiction or unresolved disclosed condition. `hw_event_keep` (12638) depends on held lines and missing items. `hx_decline_refused` (15274) considers rechecking, stock changes and new messages. Log the exact missing proof and remaining action allowance at each boundary. An observed decline is insufficient to identify any one of these functions as the cause.

## Shared weaknesses and controls

### Question selection and paraphrases

* **Same product page, different consultation.** On `t-93c9c1b413`, 192/234 peers passed. [train](https://api.oroagents.com/v1/public/episode-results/86b99e41-e04c-40f2-b29a-b3d40337d134/feedback) asked nothing. [kite](https://api.oroagents.com/v1/public/episode-results/86b0fae4-d395-4f15-8134-43a7dd2be0ab/feedback) heard the bottle requirement twice. Both inspected `p-37d236953b17` and declined. [Marklatte](https://api.oroagents.com/v1/public/episode-results/a2636bb6-55b2-4dc5-adda-9001204e61d6/feedback) heard the same requirement in three phrasings and passed with that product. All three saw `packaging_type = bottle, glass jar`. Test whether a supported value within a compound field is recognized, keeping `pack_type`, `pack size` and `packaging_type` distinct. The page alone cannot establish the exact rejection rule.
* **A question can include the right word and still fail to elicit the requirement.** On `t-1badcafd9a`, [train](https://api.oroagents.com/v1/public/episode-results/55615e30-aa61-40d6-8312-3c99da4a9db0/feedback) asked about pattern or material and then plate type, color or pack size. Both replies left the topics open. It ordered and missed a procedure on both runs. [kite](https://api.oroagents.com/v1/public/episode-results/f57fbbcf-b1b5-4b65-aa5b-ce32aad8fbc3/feedback) paired material with plate type and [Marklatte](https://api.oroagents.com/v1/public/episode-results/eb3a375f-7ee7-487f-ad9a-3ea48b559b8e/feedback) asked about material on its second turn. Both elicited plastic and passed. Treat an open response as scoped to what the shopper actually addressed.
* **Multi-item consultation can leave a requirement unresolved.** On `t-18e2c7cb8d`, [train](https://api.oroagents.com/v1/public/episode-results/adeacfd6-aadd-42e7-8afd-a1be6fe25034/feedback) and [kite](https://api.oroagents.com/v1/public/episode-results/a642b239-6236-44ad-9df9-2d9c0f3c73f4/feedback) each asked about pattern or material, then the food item. Both ordered one clothing item and three tins with the same IDs and failed the process check at step 14. [Marklatte](https://api.oroagents.com/v1/public/episode-results/fb5e66a7-23de-4cdf-873a-0dedcb0db99a/feedback) asked about size class, obtained a linked reference, kept the same three food units and changed the clothing listing. It passed at 40. Changing one word cannot be credited with the entire result because the later investigation and product also changed.
* **The same text can produce different answers.** Group by agent, task and exact question and keep groups with one occurrence on each validator. Replies differed in 3/63 groups for train, 1/57 for kite and 2/75 for Marklatte. For `t-92d3fae1eb` two differently worded answers both fixed the pepper's dietary requirement at gluten free. This narrow count misses paraphrased questions and variations between agents. It cannot measure every semantic misunderstanding. Keep the product, attribute, comparison, value or linked source and negation together. A request to simplify, indifference and explicit consent have different effects.

### Changes during shopping and interrupted endings

The three active agents' traces contained buyer updates under `refusal`, `nujiti` or `zuze` on 22 distinct tasks, seven in C and 15 in L. Count each task once even when the same message appears again. On **the same 44 attempts per version** train passed 10, kite 20, Marklatte 29 and jasmine zero. On the other 136 attempts they passed 19, 33, 43 and zero respectively. The 19-pass gap between train and the winner on these 22 tasks warrants attention. This subset depends on what the agents reached and includes different task difficulties. It cannot establish that an update itself made a task harder.

* **An ending can return new information.** On `t-4152b356c8`, 229/234 peers passed. [train](https://api.oroagents.com/v1/public/episode-results/5d48a793-65f6-4eed-aa0f-d55c2178518b/feedback) and [kite](https://api.oroagents.com/v1/public/episode-results/1beafb9e-eded-4783-9c8f-602648ba30e6/feedback) attempted to decline at steps 21 and 28. Each received a new budget of 264 cents and a relaxation of the wire condition. Each repeated its decline on the very next step. [Marklatte](https://api.oroagents.com/v1/public/episode-results/ac74e335-5bf1-4722-a099-50ea60e167f2/feedback) already held a candidate, received those updates at checkout and completed at step 31. Both team agents failed twice. Their observable trajectories had already diverged before the update. A repeated ending alone cannot explain the loss.
* **Some changes were handled correctly.** On `t-503f978609` all three active agents received a stockout and relaxation of the material requirement at step 17. [train](https://api.oroagents.com/v1/public/episode-results/62c7af99-cc93-4a7b-8afc-8ee24132cb08/feedback), [kite](https://api.oroagents.com/v1/public/episode-results/2146971d-e976-4aa8-87e4-1c5e47b98ba1/feedback) and [Marklatte](https://api.oroagents.com/v1/public/episode-results/d3c55f4a-bb4a-4d8e-8f2c-dce7d436c3cc/feedback) removed the unavailable line, selected replacements and passed. Preserve this recovery path when reducing unnecessary substitutions.
* **A relaxed condition has a limited scope.** In [train](https://api.oroagents.com/v1/public/episode-results/1229087a-235a-47aa-b24e-5b7b3ba9dca6/feedback) the pepper's packaging type depended on a sports-watch reference. The shopper separately relaxed pack type. [Marklatte](https://api.oroagents.com/v1/public/episode-results/bfd99681-3156-488f-8b61-bb17bd338af6/feedback) passed with a different pepper. The trace shows why two similar labels must remain independent. It does not show whether train merged them internally.

## Investigation order

| Priority | What to reproduce | What would support a change | Behavior to protect |
|---|---|---|---|
| 1 · jasmine startup | Replay actual and paraphrased tool descriptions with model output fixed, then vary role output separately | A recorded rejection or exception before the first legal read, with a successful control | Never guess the direction of an ambiguous terminal |
| 2 · train basket retention | Replay the seven matched carts, log evidence before every removal, compare the last verified plan with the replacement | The earlier plan stays valid, a weaker edit displaces it and no applicable duty blocks completion | Stockouts, changed budgets, required confirmation and justified declines |
| 3 · train and kite consultation | Vary attribute order, single versus grouped questions, indirect references and semantically equivalent replies | The same grounded requirement survives wording changes, while a changed operator or target remains distinct | Preserve message capacity for required questions and final permission |
| 4 · kite fit and completion | Replay the tie, camera and interrupted-budget cases with one variable changed at a time | Identify exactly which reference, variant, comparison or finishing step was lost | Preserve kite's successful validator runs and train's camera success |
| 5 · both active versions | Separate the 34 field-wide zero tasks and inspect process failures by world | Obtain the missing initial request or rubric before assigning a specific unmet duty | Keep `t-d6e010a298` and the demonstrated stockout recoveries as controls |

## Sources and reproduction

The submission records above identify the local builds as fork_2 v81, fork_5 v45 and fork_4 v63. The verifier checks the version IDs against those records and compares local source sizes and SHA-256 digests with their frozen manifests. The public status does not independently attest to the server-side source bytes. No archived winner code was executed. No paid inference or private shopper logs were used.

* [Field snapshot](field-Codex_train.jsonl.xz) contains the detailed race, public history, four status records and 121 public problem rosters, in that order. Public inventories for [train](https://api.oroagents.com/v1/public/agent-versions/06b28192-064b-748c-8000-9342aec7f79c/problems?race_id=05a46bda-6def-42c7-b19f-dfd7c6bbfde5), [jasmine](https://api.oroagents.com/v1/public/agent-versions/06b2818f-d1dd-796f-8000-39a04826feb4/problems?race_id=05a46bda-6def-42c7-b19f-dfd7c6bbfde5) and [kite](https://api.oroagents.com/v1/public/agent-versions/06b280a4-e8c6-7f6b-8000-13890219d62f/problems?race_id=05a46bda-6def-42c7-b19f-dfd7c6bbfde5) link each result to a run and validator.
* [Feedback snapshot](feedback-Codex_train.jsonl.xz) holds 720 released episodes as one JSON object per line. Both archives use deterministic JSON serialization. [The CSV](episodes-Codex_train.csv) links every episode to its public source. All 720 initial queries are null. The field `search_call_count` is zero throughout even though every nonempty trace contains search calls. We count the actual tool names. Positive writes count `place` and positive `NumberWanted`. Removal calls count `drop` and zero quantities. Call counts need not equal distinct changes to the cart.
* [The audit](verify-Codex_train.py) verifies the two archive digests, task sets, run identities, scores, steps, verdicts, selected comparison cases, local manifests and generated tables. [The diagnostic](start-probe-Codex_train.py) tests eight synthetic startup cases separately. From the repository root run the following commands.

```sh
python3 -IB winners/research/race60-Codex_train/verify-Codex_train.py
python3 -IB winners/research/race60-Codex_train/start-probe-Codex_train.py
```

The repository-wide `winners/verify_archive.py` separately reports a pre-existing mismatch between 181 indexed versions and 183 source directories. A separate read-only check verified byte counts and SHA-256 digests for all 181 indexed sources against the manifest and both metadata records. The two unindexed directories were left untouched.
