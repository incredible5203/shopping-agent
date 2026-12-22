# Race 61 and fork_4 v94 · why an accurate product name can still lead to an incorrect purchase

22 December 2026 · [Revised v95 plan](../../update-plan-agent-v95-2026-12-22.md) · [Eight dependency reviews](dependencies.md) · [World and task coverage](out/coverage.csv) · [Experiments](replay.md) · [Verification](verify.md) · [Manifest](out/verified.json)

Three errors can look identical in a shopping trace. An attribute can disappear from the brief, attach to another item, or survive correctly until the order path accepts a contradictory line. An additional question helps only when the agent knows which property is missing, recognizes the answer, and enforces it. The strongest negative control in this review obtained 78 additional requirements and sent eight additional contradictory orders.

## Which evidence belongs to which version

The [archived race analysis](../../../../winners/research/race61-2026-12-22/README.md) at `b909b8301c83485f9376ff4a1a9517d36a7c9279` and the eight sheets of `Race61-train-v10-kite-v2.xlsx` describe the same race. The workbook is local, with SHA-256 `339aa843be62a8afb7fcfd34388a4832a507812642941b5338243922f7c51b74`. We reconciled all 90 task IDs and pass counts and the first detail reads on 19 reference steps for four runs. The archive verifier checked 22,860 outcomes, 843 feedback projections, 1,928 distinct products from 9,637 usable details, 20,674 attribute entries and 42 controlled reader comparisons. One more detail result was unresolved. The 53 passing examples and 430 targeted examples supplement 360 target episodes. Their sampling precludes estimating prevalence from them.

The [kite receipt](../../../../notes/submissions/fork4-v83-ridge-hot2-2026-12-21/README.md) identifies **kite v2 as fork_4 v83**. The [train review](../../../fork_2/analysis/v111-plan/race61/review-Codex.md) separates submitted train v10, fork_2 v97, from its v110 investigation. Race 61 measured neither v94 nor a v95 candidate. Of the [104 original comparison methods](out/functions.csv), 102 have the same normalized syntax in v83 and v94. The [expanded audit](out/dependency-methods.csv) has 245 unchanged out of 248. The exceptions are `Runtime.act`, `CartLines.basket_effect` and `CartGate.grants`. A shared parser defect can persist despite extensive checkout changes. Actual earlier dispatch outcomes require their own evidence.

Suite 160 had one catalog epoch `w-34b449840e56`, one family `world`, two validator runs per version, 127 versions and 90 tasks. T1 and K1 share 5CAQA. T2 and K2 used different validators. The groups below are analyst descriptions of observed activity in a mixed catalog. No original task prompt or internal model reasoning is public. Forty tasks lack an observed value, and many visible values came from other runs.

| Observed task group | Tasks | Kite | Train | All versions | Tasks with no pass |
| --- | ---: | ---: | ---: | ---: | ---: |
| Camera kit | 37 | 3/74 | 0/74 | 153/9,398 | 24 |
| Lighting kit | 22 | 4/44 | 1/44 | 444/5,588 | 8 |
| Mixed basket | 16 | 7/32 | 6/32 | 763/4,064 | 5 |
| Single focus | 15 | 10/30 | 7/30 | 1,611/3,810 | 0 |

Kite passed 24/180, published raw 13.34%, rank 71. Train passed 14/180, raw 7.78%, rank 116. The leader passed 38/180. Every single-focus task had at least one success. Kite missed 20 of those 30 visits. A hard kit distribution alone cannot explain this gap. On 72 tasks neither target passed either run, and another version passed 35 of those tasks. The figures are main-race evidence. There is no new qualifying measurement.

## The question and the cart can fail independently

[Episode ledger](out/episodes.csv) · [Question and answer text](out/turns.csv) · [Finite reply labels](out/signal-labels.csv) · [Transitions](out/public.json)

* Kite sent 97 orders. Of these, 24 passed, 62 missed procedure, five missed a request and six were inferior options. A further 42 declined with unmet requests and 41 ended without completion. Nine of the 62 process failures had the same final item IDs and quantities as a passing example. Inventory substitution alone cannot restore these nine.
* All 176 observed first Kite questions bundled properties. Four visits had no question. The first reply asked for a split 60 times, needed rephrasing 89 times, stated a specific requirement 15 times, left a choice open ten times and redirected twice. A split request led to no second question 24 times, a change of subject five times and the first label alone 31 times. Just eight of those 31 yielded a specific response. Task 49 shows a procedure fragment, “shopper to state their exact requirements”, used as a battery property even after the list shrank.
* Across all 283 Kite questions, 19/238 bundles and 9/35 single-property questions produced specific information. Ten had another form. Twenty-eight useful turns occurred in 27 visits covering 19 tasks. Among those visits 17/27 passed, versus 7/153 elsewhere. No specific answer was visible on any of the 62 process failures. These are associations. The question chosen, underlying difficulty, remaining time and information available differ. A single question can still target the wrong property.
* Train used 344 questions and received a specific response in 35 visits. It declined 127 times for unmet requests. Both agents show poor acquisition. Their downstream decisions differ. The train study also found that independent extraction could lose valid outcomes. This motivated separate comparisons at acquisition, ranking, cart edit and order.
* Reply labels describe this finite archive. The parser separates property labels before the product subject. Interpreting every occurrence of “or” as two properties would split some product names. Unclear, split, redirected, unrestricted, denied and changed instructions have different consequences even when wording changes. These strings are excluded from runtime rules.

## Follow the reference before attributing the loss

The [reference ledger](out/chains.csv) gives IDs, observed first-read steps, visible attributes and terminal results. Reading every hop proves availability of evidence. It leaves extraction, ownership, choice and enforcement open.

| Task | Observation | Implication |
| --- | --- | --- |
| 2 and 5 | K2 inspected all three color links at steps 18, 20 and 22 and bought white. It resolved the box in two reads on task 5. K1 failed to finish task 2 and bought a box without meeting procedure on 5. Train found the links and declined. | Preserve successful exploration. Separate availability, property resolution and process completion. |
| 17 | A 32 GB minimum allowed a 256 GB choice. Both Kite runs passed. | Exact string equality would reject admissible values. Preserve the comparator and its direction. |
| 44 | The card-type disclosure in T2 led to microSDHC. Both Kite runs ended with SDXC and no corresponding reference read. | The earliest visible gap is information acquisition. Capacity, interface and card type need separate fields. |
| 56 | The linked card type was SDXC. Both Kite runs used microSDXC without the three-link sequence. The physical reference also involved equivalent lengths. | A common suffix cannot identify the form factor. Normalize quantities before resolving a reference. |
| 75 | Both Kite runs ended with US and a process failure without following the five links. | Even a correct visible value leaves the required process unresolved. |
| 87 | K1 read all four products at steps 15, 17, 19 and 21 and ordered the excluded 16 GB. K2 reached 16 GB without that disclosure. Train chose 8 GB but lost on optimality. | K1 rules out a missing read as the sole explanation. Preserve exclusion through lookup, ranking and final proof. Evaluate remaining eligible options separately. |

## Disposable experiments and competing explanations

The [recipe](replay.md) uses actual v94 methods and local `agent_main` visits with generated, branch-dependent model proposals. A model that approves an unsupported proposal is deliberate. These trials test whether code catches the proposal. They do not measure real model error rates. Once prompts diverge each arm gets its own generated responses. No historical completion is copied past divergence. Calls here are simulated inference calls. P denotes a transmitted order and X a terminal exit in action strings. An exit alone establishes no justification for declining.

### Read the request, then check whether the information survives

[Per-form counts](out/proposal-summary.csv) · [Acquisition records](out/proposals.csv.xz) · [Full visits](out/wire.json) · [Order checks](out/final-wire.json)

Each arm used 684 cases across six products, including 498 scored for acquiring the injected requirement and 186 observation-only controls. Controls include quoted and revised instructions, inability to contact the buyer, bundles, ambiguous ownership, approval, final messages, tight budgets and short or nested tool arguments. A recovers one literal categorical omission in an exact, single-item clause. R recovers one explicit missing choice operation. Q avoids adding speculative fields to that operation. S forces single questions globally. C changes spacing alone.

| Arm | Acquired / 498 | Gains / losses relative to v94 | Question calls |
| --- | ---: | ---: | ---: |
| v83, v94, C | 198 | 0 / 0 | 516 |
| A | 204 | 6 / 0 | 516 |
| R | 222 | 24 / 0 | 564 |
| Q | 222 | 24 / 0 | 492 |
| RQ | 270 | 72 / 0 | 516 |
| ARQ | 276 | 78 / 0 | 516 |
| S | 158 | 52 / 92 | 492 |

The 144 full visits exposed a reversal. V sent 28 contradictory orders out of 92. A alone left 28. Q and ARQ each sent 36, eight newly wrong. ARQ used 96 contacts and 1,234 calls against 80 and 1,200. Checking recognized contradictions in `basket_ok` (G) made ARQG appear clean here, at 1,396 calls. Move to a different shop and the result changes.

### Which evidence may authorize an order

[Original 13 shapes](out/future.json) · [Current cart](out/closing-future.json) · [Nested fields](out/nested-future.json) · [Original path](out/final-future.json) · [Decision details](out/final-future.csv.xz)

The 156 visits per arm combine six requests and two shops with renamed, singleton, nested, case-varied, competing, partial, missing, typed, revised and stale attributes. “Compatible” below measures the fixture's product condition. It does not certify buyer permission.

| Arm | Compatible sent | Conflicting sent | Unknown sent | Lost compatible | Newly conflicting |
| --- | ---: | ---: | ---: | ---: | ---: |
| V | 34 | 34 | 40 | 0 | 0 |
| ARQG | 36 | 18 | 36 | 8 | 4 |
| ARQH | 30 | 0 | 0 | 14 | 0 |
| ARQJ | 42 | 0 | 0 | 4 | 0 |
| ARQF | 48 | 0 | 0 | 0 | 0 |

H requires positive proof at dispatch and prioritizes a fresh cart line. J reads nested recognized namespaces and accepts a completed unrestricted answer. F consults the unique original SKU when flattening transformed `facets.finish` into `facets finish` and the transformed block agrees with current observations. The gain includes 14 extra compatible transmissions. Contacts moved from 148 to 152 and calls from 1,240 to 1,514. The 144 earlier visits now had zero contradictory sends, 72 sends in total and 1,288 calls. The two panels overlap in design.

A [new 72-visit panel](out/fresh.json) broke that apparent win. V sent 33 supported orders, 18 conflicting and nine unknown. ARQF sent just 15 supported. It lost six valid orders each on equivalent units, lower bounds, negation and alternatives, offset by six newly supported literal cases. A [typed research comparator](out/typed-orders.json) recovered all 24 losses and achieved 39 supported, zero conflicting and zero unknown transmissions at 684 calls versus V's 642. It runs outside the sized artifact. It assumes the fixture's units and simple alternatives, so it cannot be enabled on arbitrary text.

On [40 further visits](out/unfamiliar.json), AF alone lost 10 of 14 compatible orders. [State snapshots](out/snapshots.csv) show missing `full` entries even with a visible matching SKU, value wrappers flattened into `finish value`, and a deep block collapsing into an empty dictionary. [U](out/scoped.json) checks variant identity and more nested structures. [W](out/corroborated.json) requires agreement with the complete normalized current row, allowing an absent detail copy. AUW recovered eight of the ten losses. Two remained when the namespace was unknown. A hypothetical trusted descriptor X recovered both. The actual contract cannot be assumed to provide that descriptor. A production path must obtain authoritative detail or keep the fact unresolved. Marketing and reviews cannot supply it.

### Identify the owner before changing any active requirement

[Ownership controls](out/coherent-preserve.csv) · [160 visits](out/coherent-visits.csv) · [88 changed proposals](out/coherent-stress.csv) · [96 changed layouts](out/coherent-shops.csv)

V preserved the expected line count in 24/40 tests. Disabling every merge achieved 36/40 and broke four true duplicates. O protected two explicitly separate products. It achieved 40/40 including four recovered compatibility edges. The 160 visits changed 36 exits to matching baskets and withheld 24 wrong orders. The next 88 visits exposed 12 new unsupported orders, eight involving another title and four with an incompatible second attribute. P combined separation with a per-line check during order dispatch. That removed all 12, then four conflicts between flat and nested evidence passed on the 96 new layouts. Z restricts this new path to flat agreement and rejects ambiguous lines.

| Panel | V matching / wrong | Z matching / wrong | Z held | Cart edits, both | V / Z calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| 160 original | 92 / 24 | 128 / 0 | 32 | 208 | 1,208 / 1,168 |
| 88 changed | 0 / 24 | 36 / 0 | 52 | 136 | 872 / 736 |
| 96 changed layouts | 0 / 0 | 20 / 0 | 76 | 192 | 1,152 / 896 |

All 344 visits per arm closed with zero contacts. Every cart edit and returned observation matched the baseline in its own case. Z preserved all baseline matching transmissions. Its additional restraint cost eight matching transmissions relative to P on the last panel, including nested products. It retained every baseline outcome on that panel because the baseline held all 96. A matching basket here means IDs and quantities under controlled proposals. It cannot certify hidden compatibility, optionality, payment or a legitimate refusal. The pre-edit defect persists, including writes of a contradictory second article before an exit. This is the reason for the implementation and release limits in the [decision](../../update-plan-agent-v95-2026-12-22.md).

### Limits on extrapolation

The tests use isolated and reordered shops, mixed catalogs, several currencies, two-item dependencies, incomplete and contradictory replies, several cart schemas and step limits down to one. The [profile experiment](out/profile.csv) compares two discovery priorities on 48 four-category schedules. Category-local, revision-aware observations retained the requested discriminating topic or correctly withheld it in 48/48 versus 24/48 for global popularity. This is an offline discovery heuristic, with no inference about the customer's intent. The [store strategy](../../../../notes/store-strategy.md) and [REIGN audit](../../../../winners/notes/2026-12-03-REIGN.md) motivate early relevant inspection, independent of fixed catalog names.

Unseen layouts, languages, noisy OCR, pagination gaps, new capability descriptions, ambiguous multiple recipients, concurrency and real model reactions still require fresh validation. Neither the finite cases nor an inventory of code paths establishes performance on every future shop. No payment, qualification, submission, live inference, build or freeze was performed.
