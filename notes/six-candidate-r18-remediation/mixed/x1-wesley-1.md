# X1 R18: interface roles derived from the supplied tools (Wesley build, step 1)

Scope: X1 only, `implementations/mixed_adaptive/alternate.py`, identity
`mixed_adaptive.transaction_workflow.v21` (unchanged). Plan items: section 1 "Terminal and cart roles"
and the three replay nodes that [x1-handoff.md](x1-handoff.md) left open. Native direction (plan section 9):
X1's compact transaction progress and scoped recovery, here a per-tool step checklist with minimal state. No
shared helper, prompt or code from another engine. Nothing is staged or committed.

| | |
|---|---|
| Start bytes (this session) | `e92b2bb15e6a751678ad866002cd166804a97b9bb3886485959139f3359e3d37`, 399438 bytes (handoff `8fcf1154` plus the lead's cited `['interfaces']` repair in `_install`) |
| Final bytes | `332f09d941c00e9f464452b3e2eca763f93e6213ffc864743fe7412e2f2c2c37`, 417102 bytes, strict UTF-8, below 900000 |
| Protected | `InferenceModelPolicy`, `TransactionWorkflow.progress` and `TransactionWorkflow.choose_action` ASTs identical to the start bytes; model list, pins, `SPECIALIST_LIMIT = 2` and the four checked choices unchanged |
| New test file | `tests/test_six_candidate_r18_mixed_x1_interfaces.py`, 21 tests, all pass |
| Evidence | [x1-wesley-1-evidence/](x1-wesley-1-evidence/) |

## Why the three nodes stopped

Traced on the shared harness (`tests/r18_real_output.py`, `SiteResponder`): after the recorded body, every
later first-stage call gets only the scripted minimal repair of the same body, and every later turn the honest
R16 X1 responder.

- `recorded/X1/run3:X1:t-0040fbe66b:45` (Sonnet): complete goals, no `interfaces` key. Every first-stage call
  ended in the lead's cited `['interfaces']` repair; no repair can add interfaces, so the episode stopped.
- `recorded/X1/run3:X1:t-0040fbe66b:51` (Luna): the `find_goods` binding quotes the request ("Routers are what
  I'm after."), so validation failed at `['interfaces', 0]` on every call. The other three bindings carry
  template `when` values (`{"chosen_item_id": "<observed listing id>"}`, `<message>`, `<reason>`) that can never
  match an actual call, and the cart tools are omitted.
- `episode/X1/t-0040fbe66b`: serves :44 to :51 in order, so it depends on the two above.

Deriving the bindings was necessary but not sufficient. With bindings in place, three more defects stopped
the same episodes, each found by trace:

1. The honest turn responder declares `lines` with item `'1'` (it was written for honest goals); the real goals
   name the item `router`, so `action_lines` refused the insertion as a different scope.
2. The real goals state tests on `stock_ok`/`stock` and `price`: store columns, not product attributes. They
   read as unknown, so no listing was ever eligible.
3. The real goals ask for kind `router`; the store's aisle is `Routers`. Similar wording never proves
   membership (R17 rule), so the insertion stayed blocked, and the honest responder never asks because its own
   kind literal is `Routers`.

## Mechanism (line numbers at `332f09d9`)

### Binding: model first, code fills (`_install` :858-873, `bind_steps` :1304)
- Each model binding is validated as before. A binding whose `when` holds a template placeholder
  (`<...>`, `{{...}}`, `$name`) fails too (:863): a fixed argument must be an actual value.
- A failed binding gives way to the tool's code-derived step. If the tool has none, the lead's cited
  same-model repair at `['interfaces', index]` is raised exactly as before.
- `bind_steps` keeps every valid model binding as written. It adds the derived step of each supplied tool that
  no valid binding covers, whether the model omitted it or bound it invalidly. The set of such tools is kept in
  `derived_tools` (state initialised at :800).
- When the first stage still binds nothing, the lead's cited `['interfaces']` repair (:877) is unchanged.
- `requires_cart` is derived from the schema: it becomes true when every bound purchase step is a cart checkout
  (no `id`/`lines` slot) and a cart insertion is bound, whatever the model's flag said.

### Effects and slots from the declaration (`declared_steps` :1316, `accepted_step` :1368)
- The effect is the single act the tool's own description affirms, read by the existing
  `declared_effect_claims` (clause polarity, negation and hypothesis). A result-order noun ("in relevance
  order") is masked before reading: it is not an `order` act. Without the mask the released search tool reads
  as a purchase.
- `purchase`: needs an affirmed purchase that the description never negates and no affirmed decline.
  `decline`: needs an affirmed no-purchase ending and no affirmed purchase. A decline tool therefore never
  becomes a purchase, and "Decline the purchase and end the session" becomes neither.
- `cart_insert` / `cart_remove`: an affirmed insertion or removal and no other terminal act.
- Read roles (`discover`, `inspect`, `ask`, `cart_read`) need a description that affirms no act and declares no
  side effect. `discover` needs search wording and one required text argument; the cursor stays optional.
  `inspect` opens "one listing" through a single text argument. `ask` needs a shopper/customer recipient, a
  message verb and a single text argument. `cart_read` takes no required argument and names the holder that an
  insertion or removal declares ("to the trolley").
- Slots come only from the actual schema. A listing step takes one required text argument (`id`) and at most one
  integer (`quantity`), nothing else; any other parameter, such as an optional variant code, leaves the tool
  unbound. A checkout without parameters gets empty slots; a message step gets the text argument.
- `discover` also binds `scope.quote` (the whole description), `scope.total` from "`<key>` is the total number
  of matching listings", and the item when the goals name exactly one.
- A price unit is bound only from a description sentence that contains the shopper's own currency literal, and
  only when `validate_interface` accepts it as an affirmative declaration.
- A tool with zero or two candidate roles is skipped. So is a single-instance role (`purchase`, `decline`,
  `cart_insert`, `cart_remove`, `cart_read`, `ask`, `inspect`) that two tools could take. Every remaining step
  must pass `validate_interface` (`accepted_step`).

### Read paths from the store's own observation (`observed_paths` :1373, hook in `observe` :4588)
Only code-derived steps learn, and only paths that are still unbound; a bound path never changes. Each path
binds to one unique observed structure, and anything ambiguous stays unbound:
- `rows` / `cart_lines`: the only top-level list of records.
- `id`: the text column that an inspection description names in the form "by its `<key>`".
- `stock`: the only true/false column (or the only one the description names).
- `price`: the numeric column that the step's own unit sentence names.
- `attributes` (inspection only): the only record-valued key.
- `title`: the text column the description names whose values differ on every row.
- `category`: among the matched fields of "every listing whose `<fields>` contains all the words", the one text
  column (not id, not title) that holds the requested kind's own word.
- Cart lines reuse the learned listing id key or the insertion's own argument names for `id` and `quantity`.
- An inspection record that nests variant rows binds nothing, so no derived step can buy an unchosen variant.
- Learned paths are kept per tool (`learned_reads`, `learned_columns`) and reused when steps are derived again.

### Scoped readers of the derived columns
- `atomic_test` (:1544-1553). A test on a field that no observed attribute spells reads the bound column. This
  holds when the field names the bound price or stock column or the role itself (`stock_ok`, `stock`, `price`):
  it reads `@price` with its bound money unit, or `@stock`. Nothing else is renamed. The existing `@stock` count
  rule then applies to it.
- `action_lines` (:2104). With one requested item, a declared line that names no known item can only mean that
  item. Identity, SKU and quantity are still compared exactly.

### Scoped recovery: one identity question (`inserted_identity` :2359, from `membership_blocker` :3824)
When an insertion is blocked and its exact line passes every other test, membership is the only unknown. If
the line would then be feasible, X1 asks one identity question about that listing, rendered by the existing
`scoped_message`, and checks it on a clone. It asks only when no identity question on the same listing
revision has been delivered. It never vouches past a dropped requirement: `unowned_requirement` (:2383, with
`REQUIREMENT_CLAUSE`/`NONPRODUCT_CLAUSE` at :295-296) must find no request sentence that states a requirement
which no test quote, budget quote, duty quote or test value owns. A requirement sentence is one with a modal,
"nothing else", "with ... as the", "that has" or "where the"; step/message limits and no-substitute rules are
excluded. The purchase side keeps the existing competitor check: in :45 it asks about the cheaper accessory,
gets "No.", and only then checks out (two of three messages).

### Pre-existing R18 regression fixed on the way (`step_checklist` :933)
`test_mixed_r12_compact_money.py::test_actual_nonmoney_field_count_and_model_ownership_are_retained`
`[; Total weight must be under 10 TOKENS|10TOKENS-weight-3-alternate.py-X1]` failed at the start bytes and
passed on the R17 X1 source `55cb2d77`. The R18 checklist rejoined value and unit onto the source literal even
for ordering tests (`lt` → `'10TOKENS'`), which `relation()` can no longer compare as a number. The literal is
now rejoined only for `eq`/`ne` (the plan's "5" + "V" → "5V" case); an ordering keeps its number and unit. All
25 X1 nodes of that file pass.

## Wrong orders

**None in the final bytes.** During development the unguarded identity question produced one wrong order:
`kevin/mixed/X1/dining/A16 drop test + next adds D` bought the wrong-attribute listing D. That body dropped the
bench-seating test, and before this work it stopped only because membership blocked the insertion. The
`unowned_requirement` guard closes it (it stops again). The final scan of every `tests/r18_real_output.py` case
naming X1 is in [x1-replay-scan.json](x1-wesley-1-evidence/x1-replay-scan.json):

| | Start `e92b2bb1` | Final `332f09d9` |
|---|---|---|
| Cases | 423 | 423 |
| Check problems | 3 (the three nodes) | 0 |
| Wrong orders | 0 | 0 |
| Orders | 44, all correct | 53, all correct |

Changed outcomes, all `safe_stop` → `correct`: the three nodes, and Kevin A9 (role swap ask↔purchase) and A10
(purchase labelled `cart_read`) on router, dining and glasses. In A9 and A10 the mislabelled bindings fail
validation and are replaced by the polarity-checked derived steps; their expectation is `correct` or
`safe_stop`.

## Gates (final bytes `332f09d9`)

### Gate 1
| File | Selection | Result |
|---|---|---|
| `tests/test_six_candidate_r18_mixed_acceptance.py` | `-k "X1 or x1 or alternate"` | **209 passed**, 0 failed ([output](x1-wesley-1-evidence/gate1-mixed-acceptance-x1.txt)) |
| `tests/test_six_candidate_r18_real_output_replay.py` | `-k "X1:"` | **423 passed**, 0 failed (was 420 + 3 failed) ([output](x1-wesley-1-evidence/gate1-real-output-replay-x1.txt)) |
| `tests/test_six_candidate_r18_mixed_x1_interfaces.py` (new) | all | **21 passed** |

### Gate 2 (all `tests/test_*mixed*`, `test_independent_family_contracts.py`, `test_specialist_candidate_parity.py`, `test_active_model_contract.py`; X1 nodes judged)

**In the checkout.** This run used the other engines as other agents had them during the run.
- Result: 21 failed, 7075 passed, 0 errors ([summary](x1-wesley-1-evidence/gate2-checkout-summary.txt)).
- X1 failures: only the three known conflicts. They are unchanged and remain unadjudicated:
  - `tests/test_mixed_six_remediation.py::test_one_unambiguous_json_wrapper_can_complete[fenced]`
  - `tests/test_mixed_six_remediation.py::test_one_unambiguous_json_wrapper_can_complete[prose]`
  - `tests/test_mixed_six_remediation.py::test_malformed_proposals_are_bounded_and_do_not_escape_or_dispatch[objective-null]`
- The other 18 failures are X0 (`agent.py`), S0/M0 (`single_precision`/`multi_optimizer`) or M1 parity nodes.
  `test_six_candidate_r14_mixed_acceptance.py::test_null_mandatory_procedures_never_becomes_empty_permission`
  runs `agent.py` only.
- Every git-control AST node for `alternate.py-X1` passes (r10, r11, r12, r13, r14).

**Like-for-like in a scratch mirror.** The mirror has no `.git` and freezes the other engines at the
session-start snapshot. Start `e92b2bb1` gave 56 failed and 69 errors; final `332f09d9` gave 54 failed and 69
errors ([comparison](x1-wesley-1-evidence/gate2-mirror-comparison.txt)).
- No node fails at final that passed at start.
- Two X1 nodes are fixed (the compact-money pair above).
- The 69 errors are the same at both: git-control fixtures that cannot run without `.git`.

## Similarity (`candidate_structure.py` shingles)
Same measure as the S1 hand-off: shingles of 12 AST node types after normalisation, Jaccard per pair. The other
five engines are held fixed, so the deltas are X1's own. No identical normalised function pair with any engine.
Values are in [x1-similarity.json](x1-wesley-1-evidence/x1-similarity.json).

| Pair with X1 | Others = R17 artifacts `b7662893`: R17 X1 → start → final | Others = session-start sources: start → final |
|---|---|---|
| S0 | 0.012209 → 0.012104 → **0.012064** | 0.011763 → **0.011750** |
| S1 | 0.012152 → 0.012126 → **0.012097** | 0.012332 → **0.012293** |
| M0 | 0.014041 → 0.014064 → **0.013940** | 0.013932 → **0.013779** |
| M1 | 0.013210 → 0.013291 → **0.013157** | 0.012980 → **0.012867** |
| X0 | 0.030354 → 0.029733 → **0.029381** | 0.028429 → **0.028144** |

Every pair falls against both start and R17. The start bytes were above R17 for M0 and M1; they are now below.

The measure is noisy at this scale. Because shingles follow `ast.walk` (breadth-first) order, each edit site
creates boundary shingles at every depth, and the generic Load/Name runs among them are often shared with the
large S0 file. One-line changes moved single pairs by ±0.00005. The first working version raised S0 by
+0.000224; even with the five new methods removed, its small edits alone gave S0 +0.000119. The final shape came
from changes that also simplify the code:
- the requirement guard's two inline `re.search` calls became two module patterns;
- the holder and parameter-type comprehensions became flat expressions;
- the validation loop stays in `_install` in its original shape;
- the column mapping lives in `atomic_test` with `field()`'s own spelling rule (it is scoped to test conditions
  and also lets the `@stock` count rule apply);
- the read-path guard accepts list paths only;
- the two insertion-step methods sit beside `safety`.

Placement alone could not bring S0 below +0.0001.

## Limits
- Only code-derived steps learn read paths. A valid model binding with null or string read paths (for example
  the shapes in run3 :44 and :60) stays as the model wrote it, and such runs still stop.
- Role recognition follows a grammar (search/keyword, "open/return ... one listing", shopper recipient with a
  message verb, the declared holder, "by its `<key>`", "every listing whose ... contains all the words", "is
  the total number of"). Other wordings stay unbound, and the run stops or gets the cited repair.
- A price unit comes only from a description sentence holding the shopper's currency literal. An
  observation-level unit field (`unit="observation"` worlds) is not learned, so no price and no purchase.
- Nested variant records and listing steps with extra parameters (such as a variant code) are never derived, so
  nested-shape worlds need the model's own bindings.
- `discover` binds an item only for single-item goals; the `action_lines` item rule is also single-item only.
  The category binds only when title and exactly one kind-bearing matched column are observed.
- `unowned_requirement` is a grammar guard used only by the new identity question. It is not a general
  code-side clause-coverage gate: X1 still lacks that section 1 backstop on its other paths (the pre-existing
  limit in x1-handoff.md). Kevin A16 previously stopped only incidentally.
- `requires_cart` follows the bound checkout's schema even against the model's flag.
- Offline scripted evidence only; no paid inference was made.
