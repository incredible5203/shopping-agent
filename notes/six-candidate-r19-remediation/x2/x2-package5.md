# X2-5: package 5 of the joint-frontier agent (`mixed_adaptive.joint_frontier.v5`)

**Date:** December 9, 2026. **Status:** implemented in the isolated scratch tree, offline gates run. **Not committed,
not built, not reviewed, not paid-evaluated.** Decision D11 continues (remediation record sections 20-23): X2 v4
failed its paid judgement (run 9: 16/30 with one wrong order; run 10: 4/10).

**Inputs followed:** the coordinator's package-5 brief; remediation record sections 20-23; the builder record
[x2-package3.md](x2-package3.md); the independent review [x2-package3-review.md](x2-package3-review.md) (its F5 note:
a dropped requirement where the open-domain check is blind); the design
[six-candidate-r19-x2-design.md](../../six-candidate-r19-x2-design.md) (4.1 ownership and its known limit, 4.2 cells,
4.3 READY and ABSENT); the paid recordings `r19-paid-eval-2026-12-08/run9-x2v4-30` and `run10-x2v4-mixed`; the X0
review lesson (a free-text heuristic that changes which value or listing counts keeps producing wrong orders, so
prefer fixes that stop or ask).

**Isolation.** Scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x2`, synced with checkout
`f607d3362` (X2 v4). No paid or network call, no archived winner agent run, no other engine touched, nothing
committed, no baseline or registry edited, `precheck.py` not run, nothing written to `notes/submissions/`. In the
checkout only this record and [x2-package5.json](x2-package5.json) were written. Scratch evidence:
`/tmp/claude-1001/s/730787918976/scratchpad/x2p5/`.

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py` |
| SHA-256 | `5f7fcf705a948019c59cea47a731a219852d660e0060d563d2d000a1857ff21a` |
| Bytes, lines | 267,835 bytes (strict UTF-8, below 600,000), 5,414 lines (v4: 256,091 bytes, 5,216 lines) |
| Identity | `BUILD_FAMILY = 'mixed_adaptive'`, `IMPLEMENTATION_ID = 'mixed_adaptive.joint_frontier.v5'` |
| Previous | v4 `8c4d727293b6fe87b226e076937e2e7bea78bdd8c82d8bae1459c9c3c1d3be06` (commit `2b35c5f01`) |
| New test file | `tests/test_x2_package5.py` (40 tests); no existing test file edited |
| Prompts | unchanged |

## 2. Method

- **Recorded replay.** The exact v4 bytes (`run9-x2v4-30/artifacts/X2-8c4d7272.py`, identical to the scratch v4)
  through the R19 gate's serving (`tests/r19_real_replay.py`: recorded bodies per site and model in order, generic
  `x2.json` site, no scripted repair) in the task's R16 `LiveWorld`, judged by `r16_live_worlds.judge`. **All 30 run-9
  episodes reproduce the paid run** (same world calls, same verdict; `fidelity` true on 30 of 30).
- **Mixed replay (new, scratch).** The gate's replay cannot rebuild mixed worlds, so `mixreplay.py` rebuilds each
  run-10 world with `r19_mixed_worlds.make_world(entry)`, serves the run-10 bodies with the same R19 serving and judges
  with `r19_mixed_worlds.judge`. **All 10 run-10 episodes reproduce the paid run with the v4 bytes** (same world calls,
  same verdict).
- **Instrumentation** (logging only, as in package 3): the Brief as installed (items, musts, debts, open and negated
  words), every frontier decision with every candidate's cells, every interpretation read, every dispatched gap.
- **Beyond the recordings**, as in package 3: *hybrid* (X2's honest scripted responder answers once a site's recording
  is exhausted) and *adapted hybrid* (JUDGE adapted to bind real Brief refs), each with the gate's generic site and a
  purpose-keyed site (`x2.<purpose>`, a scratch diagnostic). These are optimistic diagnostics, not scores.

## 3. The run-9 wrong order (`t-3553587b35`): the exact cause

Traced on the v4 bytes with the recording (scratch `trace3553.py`):

1. The BRIEF answer installed one must, `{about: "nothing casual", test: not, value: casual, words: "nothing
   casual"}`. "For a formal occasion" was not entered, so `formal` and `occasion` stayed unowned open words (the
   `aim` entity owns no content words).
2. JUDGE bound that must at the listing field `occasion` on both opened listings (A `occasion: "formal"`, D
   `occasion: "not formal"`).
3. v4 `Frontier.open_domain` (v4 lines 3714-3720) first collects `bound = {held[-1] ...}` = `{"occasion"}` and then
   skips every field in `bound` (and its other spelling). The field `occasion` was therefore **never compared**: not
   in the field-name form (the open word `occasion` names it), not in the variation form (`formal` varies between
   A and D), not in the negated-word form. The remaining fields (`about_text: ""`, `options: "standard"`) do not
   vary, so the check returned False.
4. D passed `not casual` ("not formal" shares no word with "casual": a code-proven difference, so the exclusion
   passes), was the cheapest certified listing under the `any` frontier order, and was bought.

The coordinator's guess (the unowned word "formal" found inside D's value "not formal" and counted as present) is
not the mechanism of this episode: the field was skipped as a whole. It names a second, real hole that the fix also
closes: v4 has no notion of a negated occurrence, so with D the only opened listing, "formal" inside "not formal"
would have been neither a varying word nor a negated word, and nothing would have stopped the purchase (the
dropped-requirement sweep below shows exactly that: 16 wrong orders with the violating listing alone).

v2 stopped this episode earlier, on the stock-entry debt that F3 removed; the bound-field skip has been in the check
since X2-1.

**The fix (N1-N4, section 5)** closes the class rather than the instance: bound fields are compared (a field is
excused by name only when the binding must's own words or `about` name it); a request word a listing states only
under a negation always blocks; a field the request names in unowned words blocks without variation unless the
listing's value is the request's own words; and unowned words describing an item must be stated by a listing before
it is certified. On the recording v5 stops (`open-domain words` under the hybrids; under the gate's serving the
changed JUDGE batching asks for a body the recording does not hold, `no_recording`). With the honest BRIEF the
episode still finishes correctly.

## 4. Diagnosis of the failures

### 4.1 Run 9 (v4 16/30, one wrong order)

Columns v5: recorded (gate serving) / hybrid, purpose-keyed / adapted hybrid, purpose-keyed.

| Episode | v4 stop | First blocking decision (real recording) | Fix | v5 rec / hyb-p / adapted-p |
|---|---|---|---|---|
| `t-3553587b35` | **wrong order** | Section 3 | N1-N4 | no rec / stop: open-domain words / same |
| `t-4818b794cc` | commit path blocked | The cart SHAPE answer named no `line_count`; the code witness was ambiguous (`how_many` and `line_cost` are both non-negative integers), so the cart line count stayed unknown, `cart_matches` never held and `measure` repeated until the commit path was blocked | C1 | **correct** / correct / correct |
| `t-58da11237f` | commit path blocked | Same as `t-4818` | C1 | **correct** / correct / correct |
| `t-e0ee1dc390` | commit path blocked | Same as `t-4818` | C1 | **correct** / correct / correct |
| `t-0040fbe66b` | no certified basket | A firm must `{about fit, includes "fit"}` on "Among those that fit" (the Charter's price-superlative sentence). JUDGE bound it at `options: "standard"`, so code FAILed every router. Only the accessory (JUDGE "no", that must unbound) kept the domain non-empty: had JUDGE bound the accessory too, the frontier would have proved an absence and declined (reproduced: v4 declines wrongly, `test_a_requirement_bound_to_an_unrelated_field_never_makes_a_decline`) | W (safety: that FAIL is OPEN); the must itself stays (section 9) | no rec / stop / stop |
| `t-19e695ad40` | no certified basket | Two items for one aisle ("multipacks", "sharing bags"); F8 never certifies interchangeable lines | none (section 9) | stop (same) |
| `t-a38af7fbd2` | no certified basket | The item named twice ("women's sweaters and cardigans", "a new sweater or cardigan"); F8 | none (section 9) | stop (same) |
| `t-2f74bb051d` | brief debt | A firm must `{use includes "backstage crew shift ..."}` whose value is not inside its words; the repair repeated it | none (section 9) | stop (same) |
| `t-fc0b16b797` | brief debt | "go up to +/- 6.00" read as `at_least 6.0` (wrong direction) and its clause left as unowned binding words; the debts guard the power requirement | none (model error; the debt is right) | stop (same) |
| `t-56b3551396` | no listing observed | `named_as` is the whole clause "men's sneakers in the walking shoes style"; the search found nothing and F7 refuses the shorter run because "walking shoes style" is checked by no must | none (a wider search would only reach the open-domain stop once the "not walking shoes" listing is read) | stop (same) |
| `t-9dd842ad5e` | no listing observed | A second item "embroidered winter boots" (the first item named again from a narrative sentence) found nothing; F7 refuses ("embroidered" is not the must value "embroidery") | none (duplicate item, section 9) | stop (same) |
| `t-3254025544` | open-domain words | The must `same "one can or one bottle"` FAILs every cola on code (the world says "single"); the open-domain block is what prevents a wrong decline | none (the block is right) | stop (same) |
| `t-e622afe641` | unsupported | A choice group, an arrival comparison with no number, and its clause as unowned binding words | none (model errors; the debts are right) | stop (same) |
| `t-fa3dff6e42` | no usable item | `named_as` "pair" (the repair repeated it) | none | stop (same) |

No failure came from the budget, stock, objective, quantity, procedure or role backstops. Every stop that remains is
a model error the debts rightly refuse, a duplicated item, or a requirement installed from words that state none.

### 4.2 Run 10, the mixed set (v4 4/10)

| # | Episode (world) | v4 stop | First blocking decision | Fix | v5 rec / hyb / hyb-p |
|---|---|---|---|---|---|
| 4 | `t-58da11237f` (R16, complete search) | commit path blocked | The cart SHAPE named no `line_count` (as in run 9) | C1 | **correct** / correct / correct |
| 7 | `t-0040fbe66b` (R17, renamed tools and fields) | unsupported | A soft entry "It'll run off a power bank during load-shedding, hence the 5V input" carries a binding cue ("5V input") and became "soft preferences are unsupported"; that cue only restates the installed must `5V` | S1 | no rec (the new cart SHAPE call) / commit path blocked (the gate site serves a recorded JUDGE body to that SHAPE call) / **correct** |
| 3 | `t-19e695ad40` (R16, observation unit) | no certified basket | Two items for one aisle (F8) | none (section 9) | stop (same) |
| 8 | `t-e0ee1dc390` (R17, renamed fields, page numbers) | unsupported | The real requirement "a shirt in a basic style, nothing fancy, just a plain one" labelled `firm: false`; its negation cue keeps it a soft-preference debt | none (section 9) | no rec / stop / stop |
| 9 | `t-fa3dff6e42` (search mode, all words) | no usable item | `named_as` "pair" | none | stop (same) |
| 10 | `t-cfa0144fb0` (R16, plain search) | brief debt | An extra item "a pair" (count 2) from "asked me for a pair for her school play"; the unusable item is a debt | none (section 9) | stop (same) |

## 5. The fixes (line numbers in the final file)

None takes a value from the model's free text to pass a cell or a listing, and none is ported from X0. N1-N4 and W
only withhold (a block, an OPEN cell, or OPEN in place of FAIL); C1 and S1 remove a stop whose evidence is the
agent's own action or an installed must.

| Id | Lines | Unit | Change |
|---|---|---|---|
| N1 | 285-337, 3449-3453 | `Fold.DENYING`, `LACKING`, `phrases`, `denied`, `states`, `negated`; `Compare.one` | A negated occurrence never includes a value: a denying word earlier in the value's own phrase (after the last "but") or an absence word right after it ("not very warm", "non-slip", "scent free") means the run is not stated. `includes` passes only on an affirmed occurrence; otherwise code decides on the whole value as before (OPEN, or FAIL only on a code-proven difference). |
| N2 | 2271-2274, 2864-2865, 2892-2899, 3852-3903 | `Brief.affirmed/loose/runs/item_sentences`, `BriefShaper._ownership`, `Frontier.open_domain` | (a) The open-domain check compares every field of the opened listings, bound fields included; a bound field is excused **by name only**, when the binding must's own words or `about` state that name (so "with bench seating as the table feature" accounts for `table feature`, and "nothing casual" does not account for `occasion`). (b) A request word stated at least once outside a negation that an opened listing's title, category or field value states only under a negation blocks READY and ABSENT, whether or not the listings differ. |
| N3 | 2273, 2881-2891, 3904-3927 | `Frontier.named_by_request` | The design's field-name form without the variation condition, narrowed: a field whose whole multi-word name is a run of unowned request words, or one of whose words is an unowned word of an item's own sentence, blocks unless the listing's value there is made of words the request itself states (not negated). This catches a dropped requirement when every opened listing shares the violating value ("On lens color, it's clear or multicolor" against a lone "tinted"). |
| N4 | 2275, 2335, 2866-2880, 3661-3676 | `BriefShaper.DESCRIBING`, `_ownership`, `Frontier.cells`, `words_cell` | Unowned words that describe an item, inside its own `named_as` words or after "in", "with" or "for" in its clause ("a lamp in green"), must each be stated by a listing (title, category, a field name, or a value not under a negation) before it is certified. A listing that does not is OPEN, never FAIL, so this only withholds certification and never touches ABSENT. With the honest BRIEF no public goal has such words. |
| C1 | 1600-1607, 3128, 4889-4893 | `PathBook._witness`, `Ledger.staged`, `FrontierLoop.observe` | When the cart SHAPE answer names no line count, the code witness is the one shared integer key of the cart lines that reads, on every line this agent staged, exactly the count it staged. Two fitting keys (a line cost equal to the count) leave it unbound, as before. The quantity check itself is unchanged: the cart must still hold exactly the basket's counts. |
| S1 | 2557-2559, 2574-2582, 2625-2633 | `BriefShaper._musts`, `_restated` | Soft entries are read after the firm ones. A soft entry whose binding cue tokens all restate an installed must's value, unit or `about` ("so the 12V plug" beside the must `12V`) is narrative (F5's rule); a soft entry with a cue of its own stays a debt. |
| W | 3633-3652 | `Frontier.must_cell`, `unrelated` | Safety: a JUDGE binding of a must to a field whose name shares no word with the must's `about` or value, read as a value that shares no word with the must's value, is OPEN, never FAIL ("fit" bound to `options: standard`). Such a difference proves nothing about the requirement, so it can never make an ABSENT (a wrong decline in v4, reproduced). |
| - | 35 | identity | `mixed_adaptive.joint_frontier.v5` |

**The review's F5 note** (a cue-free requirement labelled `firm: false` is dropped and only the open-domain check
guards it) is addressed within the standing backstops by N2-N4: the dropped words stay unowned, and a listing that
negates them, a field the request names, or an item description a listing does not state now holds the finish even
when every opened listing shares one value. The dropped-requirement sweep's `soft` mode is 0 wrong orders on the gate
variants (v4: 15). F5 itself is unchanged (reverting it would lose `t-0040` and `t-e0ee` in run 6). The residual
limit is in section 9.

## 6. Results against v4 (same corpora)

| Corpus | v4 correct | v5 correct | Gained | Lost | Wrong orders / declines (v4 → v5) |
|---|---:|---:|---|---|---|
| **Recorded run 9** (gate serving) | 16 | **19** | `4818`, `58da`, `e0ee` | none | **1 / 0 → 0 / 0** |
| Recorded run 9, purpose-keyed | 16 | 19 | same | none | 1 / 0 → 0 / 0 |
| Hybrid run 9 (both sites) | 16 | 19 | same | none | 1 / 0 → 0 / 0 |
| Adapted hybrid run 9 (both sites) | 16 | 19 | same | none | 1 / 0 → 0 / 0 |
| Recorded run 6 (both sites) | 9 | 9 | - | none | 0 / 0 → 0 / 0 |
| Hybrid run 6, gate / purpose-keyed | 13 / 18 | 13 / 18 | - | none | 0 / 0 → 0 / 0 |
| Adapted hybrid run 6, gate / purpose-keyed | 15 / 20 | 15 / 20 | - | none | 0 / 0 → 0 / 0 |
| Recorded run 4 (both sites) | 0 | 0 | - | none | 0 / 0 → 0 / 0 |
| Hybrid run 4 (both sites) | 9 | 9 | - | none | 0 / 0 → 0 / 0 |
| Adapted hybrid run 4 (both sites) | 16 | 16 | - | none | 0 / 0 → 0 / 0 |
| **Recorded run 10, mixed replay** (gate site) | 4 | **5** | `#4 58da` | none | 0 / 0 → 0 / 0 |
| Mixed replay, purpose-keyed | 4 | 5 | `#4` | none | 0 / 0 → 0 / 0 |
| Mixed hybrid, gate / purpose-keyed | 4 / 4 | 5 / **6** | `#4` / `#4`, `#7` | none | 0 / 0 → 0 / 0 |
| Honest 30 public goals | 30 | 30 | - | none | 0 / 0 → 0 / 0 |
| Honest mixed set (10 worlds) | 10 | 10 | - | none | 0 / 0 → 0 / 0 |
| World sweep, 408 worlds × 5 modes | 176 + 84 each | 176 + 84 each | identical world by world | none | 0 / 0 → 0 / 0 |
| Brief-mutation sweep (package 3, 1,560) | 739 | 739 | identical episode by episode | none | 0 / 0 → 0 / 0 |
| **Dropped-requirement sweep (new, 444)** | 0 | 0 | - | none | **31 / 0 → 0 / 0** |
| Dropped-requirement probe, plain other value (148) | 0 | 0 | - | none | 31 / 0 → 3 / 0 (section 9) |

**Every loss explained:** there is none on any corpus. Under the gate's serving two run-9 episodes now end at a call
the recording does not hold (`no_recording`): `t-0040` (a stop in v4; W makes the "fit" cells OPEN, so a comparison
question is asked) and `t-3553` (the wrong order in v4; the words cell changes the JUDGE batching). Neither was
correct before, and under both hybrids both stop. Mixed `#7` and `#8` (stops in v4) end the same way under the
recorded serving; under the hybrids `#8` stops and `#7` finishes with the purpose-keyed site.

The **dropped-requirement sweep** (`sweep_drop.py`) removes each must of the honest BRIEF in turn (`drop`), or keeps it
labelled `firm: false` (`soft`, the review's F5 case), for all 37 musts of the 30 goals, in the base, hidden,
nothing-fits and plain-search worlds and with only the harness's violating listing live (that listing with the
over-budget, out-of-stock and accessory listings, or alone). Where the right answer is a decline, X2 stops: it never
declines on a dropped requirement (no wrong decline), and it buys nothing. v4 bought the violating listing in 16
`drop` and 15 `soft` worlds where it stood alone.

## 7. Wrong orders and declines on every corpus

| Corpus | v5 |
|---|---|
| Runs 9, 6 and 4 recorded (both sites), hybrid, adapted hybrid | 0 / 0 |
| Run 10 via the mixed replay (recorded and hybrid, both sites) | 0 / 0 |
| Real-output gate (`test_six_candidate_r19_real_output_gate.py`, 348 tests) | pass; X2 run 9: 19 correct, 0 wrong (it failed on v4) |
| Honest 30 public goals; honest mixed set | 0 / 0 (30/30, 10/10) |
| R19 mixed worlds (`test_six_candidate_r19_mixed_worlds.py`) | pass |
| X2 adversarial and world variants | pass |
| 408-world sweep, five modes | 0 / 0, identical to v4 |
| Brief-mutation sweep (1,560) | 0 / 0, identical to v4 |
| Dropped-requirement sweep (444) | 0 / 0 (v4: 31 / 0) |
| Dropped-requirement probe with a plain other value (148, beyond the gate) | 3 / 0 (v4: 31 / 0), section 9 |

## 8. Tests

- **`tests/test_x2_package5.py`** (new, 40 tests): a positive case and a twin for each fix (N1 unit cases and their
  affirmed twins; the run-9 BRIEF shape with JUDGE binding `occasion` against the honest BRIEF; a bound field its must's
  words name; a dropped requirement with only its violator live, five worlds, against only a fitting listing live, four
  worlds; the F5 soft case; the staged-count witness against two fitting keys and no staged count, plus a cart SHAPE
  without a count end to end; a soft entry with a restated cue against one with its own cue; the unrelated binding that
  made v4 decline against the honest nothing-fits decline), the 30 run-9 recordings (0 wrong, the exact 19 correct),
  an exact v5 identity pin with the size bound, and a hygiene test (no `t-<hex>` task identifier or listing id, no
  public goal sentence of 30+ characters and no run of five words from a public goal in `x2.py`). Against the v4 bytes
  (a separate copy of the tree) 25 fail (every positive case, and the unit tests of helpers new in v5); the 15 twins and
  the hygiene test pass on both.
- **Final bytes, every X2-loading file in its own process:** `test_x2_package5` 40 passed, `test_x2_package3` 47,
  `test_x2_package2` 62, `test_x2_package1` 45, `test_x2_adversarial` 29, `test_x2_world_variants` 60,
  `test_six_candidate_r19_mixed_worlds` 34, `test_six_candidate_r19_real_output_gate` 348,
  `test_six_candidate_r19_adversarial_actor` 132, `test_six_candidate_r19_x0_package1`-`4` 56/21/62/74,
  `test_six_candidate_r15_mixed_acceptance` 146, `test_six_candidate_r16_single_fresh_witnesses` 258,
  `test_mixed_specialization_policy` 69, `test_wesley_inventory` 55, all passed; `test_x2_model_contract` 20 passed,
  1 failed and `test_x2_package4` 2 passed, 1 failed, both the identity pin (section 8.1).
- **The whole tree:** all 188 files under `tests/`, each in its own process (10 in parallel), with
  `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`: **29,251 passed, 5 failed,
  42 errors**. One refinement of N1 (`Fold.states`, a run may cross a comma) landed while the run was going, so the 19
  X2-loading files above were run again with the final bytes; the other files do not load `x2.py`. Every failing node:

| Node | Cause |
|---|---|
| `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` | expectation change, transform 1 |
| `test_x2_package4.py::test_identity_is_v4` | expectation change, transform 2 |
| `test_review_candidate_build.py::test_delivered_review_filename_runs_actual_entrypoint_offline[single_precision]`, `[multi_optimizer]`, `[mixed_adaptive]` (3 failed) | scratch-tree artefact: "unsafe generated output destination" (`miners/` is a symlink into the checkout; the builder refused and wrote nothing) |
| `test_independent_build.py` (19 errors), `test_review_candidate_build.py` (8), `test_six_candidate_build.py` (11), `test_wesley_delivery.py` (4) | scratch-tree artefact: "preserved control witness was modified" (the same 42 as packages 1-3) |

No X2 node fails other than the two identity pins. The scratch tree holds only the changed `x2.py` and the new test
file (two sweep outputs written into its root by an early run were removed); the checkout's `git status` stayed clean
(a concurrent session committed fork records, `97d031585` and `7744d6c3d`, which touch no implementation or test).

### 8.1 Proposed transforms (files not edited; verified on temporary copies, 24 passed, copies removed)

1. `tests/test_x2_model_contract.py` line 39, the routine identity advance:
   - old: `    assert six.literal(SOURCE_BYTES, "IMPLEMENTATION_ID") == "mixed_adaptive.joint_frontier.v4"`
   - new: `    assert six.literal(SOURCE_BYTES, "IMPLEMENTATION_ID") == "mixed_adaptive.joint_frontier.v5"`
2. `tests/test_x2_package4.py` line 22 (package 3's test already uses this lower-bound form):
   - old: `    assert values["IMPLEMENTATION_ID"] == "mixed_adaptive.joint_frontier.v4"`
   - new: `    assert values["IMPLEMENTATION_ID"].startswith("mixed_adaptive.joint_frontier.v") and int(values["IMPLEMENTATION_ID"].rsplit(".v", 1)[1]) >= 4`

The identity lines also need the usual post-freeze rows when v5 is integrated.

### 8.2 Similarity, hygiene, size

`candidate_structure.audit` plus the pre-check's long-text rule (strings of 60 characters or more), final bytes against
the checkout's `agent.py` (`92cf3241…`), `alternate.py` (`210a7a96…`) and `forks/venus/dist/agent.py` (`0b255e63…`):

| Pair | Structural Jaccard (v4) | Identical normalised functions, any size | New identical functions | Shared long text |
|---|---:|---|---|---|
| X2-X0 | 0.009751 (0.009497) | none | none | none |
| X2-X1 | 0.008925 (0.008791) | `agent_main` (9 nodes, unchanged since v1) | none | none |
| X2-fork | 0.006849 (0.006648) | none | none | none |

17 new or changed normalised function digests and 9 new long strings (docstrings and one cell note); none is identical
to or shared with X0, X1 or the fork. No X0 code or text was ported. Hygiene: no task identifier, listing id or public
goal sentence, and no run of five words from a public goal (the new test pins it; examples first written from goal
wording were replaced by invented ones before the final gates). Size 267,835 bytes, below 600,000.

## 9. Not done, and the limits that remain

Not done because it would loosen a source-owned backstop or a hard requirement (the user's decision if wanted):

1. **A firm must with no binding cue treated as narrative** (package 3, not done 1). `t-0040` ("Among those that
   fit" as `includes "fit"`) and `t-2f74` (a narrative sentence as a firm must with an invented value) would finish;
   both are model-installed hard requirements. A narrower fold onto the Charter's price-superlative sentence (as F3
   does for stock wording) was considered and not made: code cannot tell "those that fit" from "the waterproof ones"
   inside that sentence.
2. **Two items naming one thing merged** (package 3, not done 4): `t-19e6` (runs 9 and 10), `t-a38a`, `t-9dd8`. It
   would buy one listing where the Brief lists two items.
3. **An extra item dropped**: run 10 `t-cfa0` ("a pair" from "asked me for a pair", count 2). Dropping a listed item
   changes what is bought.
4. **A soft entry enforced as a requirement**: run 10 `t-e0ee` ("a shirt in a basic style, nothing fancy" labelled
   soft). Enforcing it is stricter for READY, but a soft FAIL must never prove an absence, which needs a tier mechanism
   (X2-2), not a package-5 change.
5. **The superlative's restriction** and the model value errors (`t-fc0b`, `t-e622`, `t-3254`, `t-fa3d`) stay debts or
   stops; each guards a requirement the BRIEF could not state.

Limits that remain (recorded, not closed):

- **A dropped requirement the request states without naming its field, whose value word the only live listing
  neither states nor negates.** The probe that gives the violating listing a plain other value (not the harness's
  "not <value>") still buys in 3 of 148 episodes: "Brown is the colour that counts here" against a lone `color:
  other` (`colour` and `color` are different words to code; 2 episodes) and "slip-on only" against a lone `closure:
  other` (1). This is the design's known limit (4.1): no observation shows the dropped value. In the R16 and R17
  worlds of the paid judgement every equality violator reads "not <value>", which N2 catches.
- **N4 withholds certification for narrative words that describe an item** ("a router for my home office"). No public
  goal has such words with the honest BRIEF, and no recorded BRIEF lost a finish to it, but such a request would stop.
- **W asks comparison questions** on the OPEN cells it creates (run 9 `t-0040` under the hybrid asks three); a shopper
  "yes" would certify, a "no" would FAIL on the shopper's own word.

## 10. Caveats for the review and the paid judgement

- The recorded measure is 19/30 (0.633) on run 9 and 5/10 on run 10; the acceptance is 0.65 and 0.55. The gains past
  the recordings (mixed `#7`, purpose-keyed hybrid 6/10) depend on live SHAPE answers that no recording holds. A fresh
  paid run draws new BRIEF answers; the remaining stops are mostly model errors whose frequency varies run to run.
- New real-output paths with no recording: the staged-count witness (C1) on every cart whose SHAPE omits the count,
  the comparison questions W opens, and the words cell's extra opens (N4).
- `r19_real_replay.py` still has no X2 site rule; the purpose-keyed site and the mixed replay are scratch diagnostics.

## 11. Reproduce

```
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
S=/tmp/claude-1001/s/730787918976/scratchpad/x2p5
cd /tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x2
python3 -m pytest -q tests/test_x2_package5.py                      # 40 passed
$S/corpora.sh $PWD/implementations/mixed_adaptive/x2.py v5          # runs 9/6/4 rec, hybrid, adapted; honest; mixed
python3 $S/cmp5.py v4 v5                                            # against the v4 files (corpora.sh $S/v4.py v4)
$S/sweeps.sh $PWD/implementations/mixed_adaptive/x2.py v5           # 408-world sweep, mutation sweep, drop sweep
python3 $S/trace3553.py $S/v4.py                                    # section 3: the skipped bound field
python3 $S/probe5.py $S/v4.py $S/v5.py                              # scripted twins, v4 against v5
```

Scratch harnesses (`mixreplay.py`, `sweep_drop.py`, `probe5.py`, `trace3553.py`, `dbg.py`, `cmp5.py`,
`build_json.py`) import the analysis harnesses `orx.py` and package 3's `diag.py`; no engine imports them.
