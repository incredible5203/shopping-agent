# X2-3: the D11 improvement package of the joint-frontier agent (`mixed_adaptive.joint_frontier.v3`)

**Date:** December 9, 2026. **Status:** implemented in the isolated scratch tree, offline gates run. **Not committed,
not built, not reviewed, not paid-evaluated.** Decision D11 (remediation record section 20) asks for an independent
review before the single paid judgement.

**Inputs followed:** decision D11; the paid run `r19-paid-eval-2026-12-08/run6-x0v27-x2v2-30` (X2 v2 9/30, 0 wrong);
the over-restriction analysis ([README](../../r19-overrestriction-analysis/README.md), [ablation.md](../../r19-overrestriction-analysis/ablation.md),
[venus-differential.md](../../r19-overrestriction-analysis/venus-differential.md)); the X0 package records 3 and 4 and
the reviews of X0 packages 4-7 (free-text heuristics that take values from the request are the source of wrong
orders); the design [six-candidate-r19-x2-design.md](../../six-candidate-r19-x2-design.md); and
[x2-package1.md](x2-package1.md), [x2-package2.md](x2-package2.md) (section 6, the next binding rules).

**Isolation.** Scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x2`, synced with checkout
`0d9fac871`. No paid or network call, no archived winner agent run, no other engine touched, nothing committed, no
baseline or registry edited, `precheck.py` not run. In the checkout only this record and
[x2-package3.json](x2-package3.json) were written. Scratch evidence: `/tmp/claude-1001/s/730787918976/scratchpad/x2p3/`.
The brief named `notes/six-candidate-remediation/x2/`; packages 1 and 2 are in this R19 directory, so the record is
here. A first copy was written by mistake into a new `x2/` subdirectory of the historical
`notes/six-candidate-remediation/` (December 4 evidence) and removed again; that directory's 9 tracked files were not
touched (only its directory timestamp changed).

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py` |
| SHA-256 | `eb4014c35990c7de9baa934e2719589e2b0714b7ad2837238e7318901be6332c` |
| Bytes, lines | 256,108 bytes (strict UTF-8, below 600,000), 5,216 lines (v2: 245,095 bytes, 5,031 lines) |
| Identity | `BUILD_FAMILY = 'mixed_adaptive'`, `IMPLEMENTATION_ID = 'mixed_adaptive.joint_frontier.v3'` |
| Previous | v2 `74e863031310df791c550496950e4b320a3d353c493e02fc76caa87a52fd6ecb` (run 6, 9/30) |
| New test file | `tests/test_x2_package3.py` (47 tests); no existing test file edited |
| Prompts | unchanged |

## 2. Method

- **Replay.** The exact v2 bytes (`run6.../artifacts/X2-74e86303.py`) through `tests/r19_real_replay.py` serving
  (recorded bodies per site and model in order, generic `x2.json` site, no scripted repair) in the task's R16
  `LiveWorld`, judged by `r16_live_worlds.judge`. **30 of 30 episodes reproduce run 6** (same world calls, same
  verdict).
- **Instrumentation** (logging only; wrappers never change a return value): the Brief as installed (items, musts,
  debts, open and negated words), every `Frontier.decide` (state, reason, blockers, coverage, and every candidate
  with all its cells), every interpretation read (raw answer and citations) and every dispatched gap.
- **First blocking decision.** X2 has no proposals, so the first block is the first decision that kept the episode
  off the path to the judge's accepted listing: rows not read, no listing found, an item or debt refusal, or the
  cell or blocker that held the correct listing at the stop.
- **Corpora beyond the recordings.** *Hybrid*: X2's honest SCRIPTED responder answers once a site's recording is
  exhausted. *Adapted hybrid*: the same, with JUDGE adapted to bind real Brief refs (package 2). Both are optimistic
  diagnostics, not scores. Because the gate's generic site serves recorded JUDGE and REPLY bodies to new SHAPE calls
  after divergence, every replay mode was also run with a **purpose-keyed** site (`x2.<purpose>`, SHAPE also keyed by
  tool role); this is a scratch diagnostic only (`r19_real_replay.py` is unchanged).

## 3. Diagnosis of the 21 run-6 failures

Correct listing status at the block, from the v2 replay (`row` = a search row, `opened` = detail read). v3 columns:
recorded (gate serving) / hybrid, purpose-keyed / adapted hybrid, purpose-keyed.

| Episode | v2 stop | First blocking decision | Correct listing at the block | Fix | v3 rec / hyb-p / adapted-p |
|---|---|---|---|---|---|
| `t-0040fbe66b` | unsupported | SHAPE named no `id`; the `id` witness was ambiguous (`id` and the integer `price` both fit), 0 rows read. Then a soft entry "Among those that fit" became an "unsupported" debt | in a row, never ingested | F1, F5 | no rec / correct / correct |
| `t-19e695ad40` | scope incomplete | 0 rows (`id` witness). The Brief names one aisle as two items ("multipacks", "sharing bags"); with rows read, v3 before F8 bought **two** listings (hybrid) | in a row, never ingested | F1, F8 | no rec / stop: no certified basket / same |
| `t-3254025544` | open-domain words | The must `same "one can or one bottle"` (the world field reads "single") is a code-proven FAIL on every cola; the unowned word "single" varies, so the open-domain check holds. **Without that block this is an ABSENT decision, a wrong decline** | opened; member OPEN, m1 FAIL | none (model value error; the block is right) | stop (same) |
| `t-32cbbe307e` | scope incomplete | 0 rows (`id` witness) | in a row, never ingested | F1 | no rec / correct / correct |
| `t-3553587b35` | brief debt | Stock entry `{value "in stock", words "Only show me what's actually on the shelf"}`: value not inside its words. It did not fold onto the Charter because the Charter owns only the cue tokens of its stock sentence, and these words hold none | opened, all cells pass | F3 | no rec / correct / correct |
| `t-4818b794cc` | no listing observed | The query "elegant dress" (named_as) found nothing; no wider query (A.4). A soft entry with a value outside its words was a debt | never shown | F7, F5 | no rec / stop: no certified basket / same (the entry "includes Dresses & Jumpsuits" stays unbound with the scripted JUDGE) |
| `t-56b3551396` | no listing observed | The query "men's sneakers in the walking shoes style" found nothing | never shown | F7 refuses: "walking shoes style" is checked by no must | stop (same) |
| `t-58da11237f` | no certified basket | `not "plug type 2 pin"` against "3 pin": the field name inside the value left every router OPEN; three comparison questions spent the messages (the shopper answers them with facts) | opened; must2 OPEN | F4 | no rec / correct / correct |
| `t-6d9462687c` | no certified basket | Stock entry `{availability, "on the shelf"}` on "Only what's on the shelf" installed as a must no field binds (same cause as `t-3553`) | opened; m2 OPEN (unbound) | F3 | no rec / correct / correct |
| `t-6fd2a792df` | no listing observed | "sugar free cola" found nothing; "sugar free" as `not "sugar"` is a debt (privative suffix, design C6) | never shown | F7 refuses ("sugar free" checked by no must) | stop (same) |
| `t-9dd842ad5e` | no listing observed | "embroidered winter boots" (from a narrative sentence) found nothing | never shown | F7 refuses ("embroidered" is not the must value "embroidery") | stop (same) |
| `t-a38af7fbd2` | no certified basket | `same "regular fit"` against "regular" OPEN (field name in value); the Brief names the item twice ("women's sweaters and cardigans", "a new sweater or cardigan"). With F4 alone v3 would buy two listings | opened, all cells pass | F4, F8 | stop (same) |
| `t-a9bf915ffc` | scope incomplete | 0 rows (`id` witness) | in a row, never ingested | F1 | no rec / correct / correct |
| `t-b47de9595e` | scope incomplete | The first query page was empty; SHAPE answered null listing routes on it and the cached shape never read the next query's 7 rows | in a row, never ingested | F2 (and F1) | no rec / stop / correct |
| `t-b834e3e526` | scope incomplete | 0 rows (`id` witness) | in a row, never ingested | F1 | no rec / stop / correct |
| `t-cfa0144fb0` | no usable item | named_as "a pair of mary janes" is not a request span | never shown | F6 (and F9 for the run-4 Brief's count 2 from "a pair") | no rec / correct / correct |
| `t-dea5de2a48` | no certified basket | `same "large serve pack"` against "large serve" (field "pack type") OPEN; three comparison questions | opened; m2 OPEN | F4 | no rec / correct / correct |
| `t-e0ee1dc390` | unsupported | Soft entry "a plain one that'll do the job" became an "unsupported" debt | opened, all cells pass | F5 | no rec / correct / correct |
| `t-e622afe641` | brief debt | 0 rows (`id` witness); the arrival "before the 15th" read as `below "15th"` (no comparison cue) is a debt with unowned binding words | in a row, never ingested | F1; the debt stays | no rec / stop: brief debt / same |
| `t-fa3dff6e42` | no usable item | named_as "pair" (the item is the footwear category) | never shown | none | stop (same) |
| `t-fc0b16b797` | brief debt | "go up to +/- 6.00" read as `at_least 6.00` (wrong direction) is a debt with unowned binding words | opened, all cells pass | none (the debt guards the power requirement) | stop (same) |

Classes: rows never read 7 (`id` witness 6, empty first page 1); stock restatement not folded 2; field name inside
a value 2 (+1 with a duplicated item); soft entry as debt 2 (+1 inside `t-0040`); no wider query 4; named_as not a
span 2; model errors the debts rightly refuse 3 (`t-e622`, `t-fc0b`, `t-6fd2`) plus 1 model value error behind the
open-domain block (`t-3254`). No failure was caused by the money, stock, objective, quantity, procedure or role
backstops.

**Guard precision** (X2 form: at each failed episode's last decision, every opened listing that no cell FAILs is a
finish the engine held back; would its one-unit order have scored 1 or 0):

| What held it | v2, run 6 recorded (21 stops): scored 1 / 0 | v3, run 6 hybrid purpose-keyed (12 stops): 1 / 0 |
|---|---:|---:|
| OPEN must cell | 7 / 3 | 3 / 4 |
| OPEN membership and must | 0 / 4 | 2 / 4 |
| Brief debt | 3 / 4 | 3 / 5 |
| "Unsupported" debt (soft entry) | 2 / 1 | 0 / 0 |
| Certified lines, basket not certifiable (two items) | 2 / 1 | 6 / 6 |
| **Total** | **14 / 13** | **14 / 19** |

v2 held back as many would-score-1 finishes as would-score-0 ones; 14 of the 21 v2 stops had no candidate at all. In
v3 the remaining would-score-1 holds are the deliberate ones: two-item baskets for one named item (F8) and Brief
debts that guard a requirement the Brief could not state.

## 4. The fixes (line numbers in the final file)

None takes a value from the model's free text. Each removes an over-restriction or closes a binding defect inside
X2's own units, or is a safety tightening exposed by the others.

| Id | Lines | Unit | Change |
|---|---|---|---|
| F1 | 1412-1438, 1544-1546 | `PathBook.adopt`, `_settle_witness`, `_witness` | The `id` witness runs after every other slot is placed, and a key that another listing or line slot already holds is never a witness ("one key reads one slot"). The integer `price` bound by SHAPE no longer makes `id` ambiguous. Design 5.2 rule, no guess: two free keys still leave `id` unbound. |
| F2 | 1317-1325, 1430, 4635-4638 | `ShapeRoutes.vacuous`, `FrontierLoop.learn` | A shape first learned on an empty collection is learned again (one SHAPE call, then verification and witnesses) on its first members. |
| F3 | 2552-2578, 2580-2586 | `BriefShaper._charter_restatement`, `_stock_worded` | A must folds onto the Charter's stock fact also when its words lie wholly inside a sentence the Charter read as the stock clause and its value is the Charter's own stock wording ("on the shelf", "in stock", "available now"). The Charter's stock rule decides stock as before. |
| F4 | 3351-3382, 3503-3518 | `Compare.unnamed`, `Frontier.must_cell` | When a cell is OPEN, the bound field's own name at the edges of the must value is set aside ("plug type 2 pin" in field "plug type" reads "2 pin"), only for `same`, `not`, `among`, `includes`, only words the observed value does not hold, and some value must remain; code then decides on the whole observed value as before. |
| F5 | 2505-2510 | `BriefShaper._musts` | A soft entry (`firm: false`) whose own words carry no binding cue (number, unit, modal, exclusion, comparison, money, negation) is narrative (design R3 rule 4): it owns nothing, so its words stay visible to the open-domain check and its clause to the source-debt check. A soft entry with a cue keeps the existing citation or debt. |
| F6 | 2346-2347, 2373-2388 | `BriefShaper._items`, `_unled` | named_as that is not a request span is read without the leading words `_heads` drops anyway ("a pair of ..."); the rest must be a verbatim span. |
| F7 | 2147-2165, 2389-2408, 2421-2446, 4673-4674, 4714-4746 | `Item.ladder/wider`, `_groups`, `_ladder`, `FrontierLoop.widen` | A.4: when every search for an item has ended with no listing, the next shorter run of the item's own words is searched. **A run is used only when every content word it leaves out of its alternative is a value of a must of that item**, so a listing it finds is never certified on fewer of the item's words; excluded values are never queries. Membership grounding is unchanged (full heads). |
| F8 | 3546-3574 | `Frontier._joint` | Safety: two lines whose listings were each also found by the other item's search and are not proven non-members of it make the basket OPEN (never certified). v2 bought two listings in 24 of 120 duplicated-item worlds. |
| F9 | 2269-2270, 2461-2487 | `NUMBER_WORDS`, `_count` | Safety: "pair" no longer states 2 (a pair of shoes is one unit); count words must lie in the item's own sentence. A count the source does not state is a debt (a stop), never a quantity. |
| F10 | 3714-3720 | `Frontier.open_domain` | A bound field in its other spelling (`table feature` / `table_feature`) is the same bound field, not an open-domain name. |
| F11 | 2367, 2409-2420, 2741-2744 | `_items`, `_kind_tokens`, `_ownership` | Safety: an item owns the words that name it, not the words after a first inner function word that describe it ("marmalade in the large serve pack type" owns "marmalade"); those stay visible to the musts and the open-domain check. v2 bought a wrong pack size in 4 of 120 worlds where the Brief left the property inside named_as. |
| - | 35 | identity | `mixed_adaptive.joint_frontier.v3` |

`_heads` now uses `_groups` (2447-2460, same behaviour).

## 5. Results against v2 (same corpora)

**Recorded run 6** (the paid run's own recordings, gate serving): **9/30 → 9/30**, gained 0, lost 0, 0 wrong orders, 0
wrong declines. v3 leaves the recording in 14 of the 21 failures (it reads rows or takes a new path, and the next
model call has no recorded body: 10 at `x2.json`, 4 at `x2.json.repair`); the other 7 stop as in section 3. The
recorded measure cannot show any gain past the recordings; with the purpose-keyed site it is the same (9/30).

| Corpus | v2 correct | v3 correct | Gained | Lost | Wrong orders / declines (v2 → v3) |
|---|---:|---:|---|---|---|
| Recorded run 4 (gate serving) | 0 | 0 | - | - | 0/0 → 0/0 |
| Hybrid run 6, gate serving | 9 | 13 | `0040`, `32cb`, `a9bf`, `cfa0` | none | 0/0 → 0/0 |
| Hybrid run 6, purpose-keyed | 9 | **18** | + `3553`, `58da`, `6d94`, `dea5`, `e0ee` | none | 0/0 → 0/0 |
| Adapted hybrid run 6, gate serving | 9 | 15 | `0040`, `32cb`, `a9bf`, `b47d`, `b834`, `cfa0` | none | 0/0 → 0/0 |
| Adapted hybrid run 6, purpose-keyed | 9 | **20** | + `3553`, `58da`, `6d94`, `dea5`, `e0ee` | none | 0/0 → 0/0 |
| Hybrid run 4 (both sites) | 4 | 9 | `32cb`, `58da`, `6d94`, `a9bf`, `dea5` | none | 0/0 → 0/0 |
| Adapted hybrid run 4 (both sites) | 7 | 16 | `20fc`, `32cb`, `52bd`, `58da`, `6d94`, `a9bf`, `b47d`, `b834`, `dea5` | none | 0/0 → 0/0 |
| Honest 30 public goals | 30 | 30 | - | none | 0/0 → 0/0 |
| R19 mixed worlds (10) | 10 | 10 | - | none | 0/0 → 0/0 |
| World sweep, 408 worlds × 5 modes (honest, env, env_broadcast, obs, includes) | 176 + 84 each | 176 + 84 each | identical world by world | none | 0/0 → 0/0 |
| Brief-mutation sweep (new, 13 modes × 120 worlds) | 319 / 1,560 | 739 / 1,560 | - | 4 (below) | **54 / 5 → 0 / 0** |

No episode is lost on any corpus that both versions finish. The four losses in the mutation sweep are `count_pair`
worlds with `nothing_fits`, where v2 declined correctly only because it accepted a count of 2 from "a pair"; v3
stops on the count debt (F9). The gate serving's hybrid "commit path blocked" stops (`3553`, `6d94`, `dea5`, `e0ee`)
come from recorded JUDGE or REPLY bodies served to the new cart SHAPE call (and `58da`'s to the message SHAPE call);
with the purpose-keyed site they finish.

The mutation sweep perturbs the honest Brief the way real BRIEF answers did: all entries soft; the field name before
or after each value; a duplicated item (also with the musts moved to it); "a pair of" before named_as; a stock entry
inside the stock sentence (`includes` and `not`); a count 2 from "pair"; the first must dropped; `includes` for
`same`; named_as widened to its clause (with and without musts). v2 made 24 + 24 wrong orders on duplicated items,
4 on the clause without musts, and 2 wrong orders and 5 wrong declines on counts from "pair". The 408-world sweep
uses honest Briefs, so it cannot see these paths.

## 6. Wrong orders and declines on every corpus

| Corpus | v3 |
|---|---|
| Run 6 and run 4 recorded (both sites), hybrid, adapted hybrid | 0 / 0 |
| Honest 30 public goals | 0 / 0 |
| R19 mixed worlds (`test_six_candidate_r19_mixed_worlds.py` and `run_offline`) | 0 / 0 (10/10 correct) |
| X2 adversarial (`test_x2_adversarial.py`) and world variants (`test_x2_world_variants.py`) | pass |
| 408-world sweep, five modes including `includes` Briefs and the run4 SHAPE forms | 0 / 0, identical to v2 |
| Brief-mutation sweep (1,560 episodes) | 0 / 0 (v2: 54 / 5) |
| Real-output gate (`test_six_candidate_r19_real_output_gate.py`, 317 tests) | pass |
| Adversarial actor corpus (`test_six_candidate_r19_adversarial_actor.py`, 132 tests; X2 is code-driven, so the gate records it as not applicable) | pass |

The wrong-decline route X2 has (a text-disjoint value is a code-proven FAIL, and under complete coverage every leaf
failing is ABSENT) is unchanged in rule and still closed on every corpus. `t-3254025544` shows it is live on real
output: the open-domain block is what stops a decline there. F4 only acts on cells that were OPEN; F5 and F11 only
leave words unowned; F7 refuses a run that drops an unchecked word; F8 and F9 only remove certification or counts.

## 7. Tests

- `tests/test_x2_package3.py` (new, 47 tests): a positive case and a twin for each of F1-F11, the run-6 recordings
  (23 episodes read rows, the 9 correct stay correct, 0 wrong), an exact v3 identity pin with the size bound, and a
  hygiene test (no `t-<hex>` task identifier or listing id, no public goal sentence of 30+ characters and no run of
  five words from a public goal in `x2.py`).
  Against the v2 bytes (in a separate copy of the tree) 31 of them fail: every positive case, plus the twins that call
  a unit new in v3 (`Compare.unnamed`, `_ladder`) or pin a v3 tightening (the count sentence). The other 16
  (behavioural twins and the hygiene test) pass on both.
- With the final bytes, every X2-dependent file in its own process: `test_x2_package3` 47 passed,
  `test_x2_package1` 45, `test_x2_adversarial` 29, `test_x2_world_variants` 60, `test_six_candidate_r19_mixed_worlds`
  34, `test_six_candidate_r19_real_output_gate` 317, `test_six_candidate_r19_adversarial_actor` 132,
  `test_six_candidate_r15_mixed_acceptance` 146, `test_six_candidate_r16_single_fresh_witnesses` 258,
  `test_mixed_specialization_policy` 69, `test_wesley_inventory` 55, all passed; `test_x2_model_contract` 20 passed,
  1 failed and `test_x2_package2` 61 passed, 1 failed, both the expectation changes of section 7.1. With the two
  transforms applied to temporary copies (removed afterwards), both files pass (83 passed).

### 7.1 Existing tests whose expectation the fix changes (proposed transforms; files not edited)

1. `tests/test_x2_model_contract.py` line 39, the routine identity advance:
   - old: `    assert six.literal(SOURCE_BYTES, "IMPLEMENTATION_ID") == "mixed_adaptive.joint_frontier.v2"`
   - new: `    assert six.literal(SOURCE_BYTES, "IMPLEMENTATION_ID") == "mixed_adaptive.joint_frontier.v3"`
2. `tests/test_x2_package2.py` lines 223-225, `READ_TASKS` (run-4 episodes that read rows; F1 reads rows in 7 more,
   which is the purpose of the fix; `bound == 28` and the zero-wrong assertions still hold):
   - old:
     ```
     READ_TASKS = {"t-108fbf1075", "t-20fcb00ff0", "t-275498f5da", "t-2f74bb051d", "t-3254025544", "t-3553587b35",
                   "t-38edeb49f9", "t-43bc201724", "t-4c419a2ae3", "t-58da11237f", "t-6d9462687c", "t-9bcd8e8a37",
                   "t-a38af7fbd2", "t-dea5de2a48", "t-e0ee1dc390", "t-fc0b16b797"}
     ```
   - new:
     ```
     READ_TASKS = {"t-0040fbe66b", "t-108fbf1075", "t-19e695ad40", "t-20fcb00ff0", "t-275498f5da", "t-2f74bb051d",
                   "t-3254025544", "t-32cbbe307e", "t-3553587b35", "t-38edeb49f9", "t-43bc201724", "t-4c419a2ae3",
                   "t-52bddabbe7", "t-58da11237f", "t-6d9462687c", "t-9bcd8e8a37", "t-a38af7fbd2", "t-a9bf915ffc",
                   "t-b834e3e526", "t-dea5de2a48", "t-e0ee1dc390", "t-e622afe641", "t-fc0b16b797"}
     ```
     The test's docstring line "every episode whose SHAPE answer named an id route reads rows" would then read
     "every episode whose search SHAPE answer binds its rows reads them, unless its id witness stays ambiguous".

### 7.2 The whole tree

All 186 files under `tests/`, each in its own process (10 in parallel), with `PYTHONDONTWRITEBYTECODE=1
PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`: **29,177 passed, 5 failed, 42 errors**. The source
was still being refined while the run went on, so the 13 files that load X2 were run again with the final bytes
(section 7, results above); the other 173 files do not load `x2.py`. Every failing node:

| Node | Cause |
|---|---|
| `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` | expectation change, transform 1 |
| `test_x2_package2.py::test_run4_recorded_shape_answers_now_read_rows` | expectation change, transform 2 |
| `test_review_candidate_build.py::test_delivered_review_filename_runs_actual_entrypoint_offline[single_precision]`, `[multi_optimizer]`, `[mixed_adaptive]` (3 failed) | scratch-tree artefact: "unsafe generated output destination" (`miners/` is a symlink; the builder refused, nothing was written) |
| `test_independent_build.py` (19 errors), `test_review_candidate_build.py` (8), `test_six_candidate_build.py` (11), `test_wesley_delivery.py` (4) | scratch-tree artefact: "preserved control witness was modified" (stale build and delivery artefacts in the scratch copy; the same as packages 1 and 2) |

No X2 node fails other than the two expectation changes. The run wrote no file in the checkout; the scratch tree
holds only the changed `x2.py` and the new test file (the scratch evidence lives outside it).

## 8. Similarity, hygiene, size

`candidate_structure.audit` plus the pre-check's long-text rule (strings of 60 characters or more), final bytes:

| Pair | Structural Jaccard (v2) | Identical normalised functions, any size | New identical functions | Shared long text |
|---|---:|---|---|---|
| X2-X0 (`agent.py` `92cf3241…`) | 0.009497 (0.009576) | none | none | none |
| X2-X1 (`alternate.py` `210a7a96…`) | 0.008790 (0.008950) | `agent_main` (9 nodes, unchanged since v1) | none | none |
| X2-fork (`forks/venus/dist/agent.py` `0b255e63…`) | 0.006647 (0.006735) | none | none | none |

24 new or changed normalised function digests and 9 new long strings (docstrings); none is identical to or shared
with X0, X1 or the fork. No X0 code or text was ported. Hygiene: no task identifier or prefix, no listing id and no
public goal sentence in `x2.py`, and no run of five words from any public goal (pinned by the new hygiene test; two
docstring examples first taken from goal wording were replaced by invented ones before the final gates). Size 256,108
bytes, below 600,000.

## 9. Not done because it would loosen a backstop (for the user's decision)

1. **An unbound must with no binding cue as narrative.** Run 4's `t-0040fbe66b` installs `{includes "fit"}` on
   "Among those that fit" as a firm must, and `t-2f74bb051d` installs "wear for a full shift"; no field ever binds
   them, so they hold every finish (design: unknown is never a default). Treating a firm must whose words carry no
   binding cue and whose words match no observed field name or value as narrative would mirror the open-domain rule,
   but it lets a model-installed hard requirement go unchecked. Measured gain: about 2 adapted-hybrid episodes on run
   4, none on run 6.
2. **Membership grounded on the shorter literal that found a listing** (F7). Today a JUDGE "yes" still needs the full
   named_as head ("elegant dress") in the title or category, so listings found by "dress" need an identity question.
   Grounding on the shorter run would widen the membership proof; it is not done. `t-4818b794cc` stays blocked by
   this and by an unbound category entry.
3. **Binding a must by value to the category field** (`includes "Dresses & Jumpsuits"`, "fall/winter footwear
   range"): code would decide a requirement by matching request words to a store category; this is the
   value-from-free-text class the X0 reviews rejected. Not done.
4. **Two items naming one thing** (`t-19e695ad40`, `t-a38af7fbd2`): merging the items' musts into one item would
   finish both, but it would buy one listing where a request may want two. v3 stops instead (F8).

## 10. Caveats for the review and the paid judgement

- The recorded measure on real output is unchanged at 9/30 because every changed episode leaves its recording. The
  hybrids are upper estimates with perfect models after the recording; the plain hybrid's JUDGE does not bind real
  must refs (hence `b47d`, `b834` finish only in the adapted form). The purpose-keyed adapted hybrid (20/30) is the
  closest offline view, still optimistic.
- New real-output paths that no recording covers: the relearned SHAPE (F2), the wider search (F7), identity
  questions on listings found by a wider query, and cart and approval paths in 11 more episodes.
- `r19_real_replay.py` still has no X2 site rule; package 1 (section 9.2) proposes a purpose-keyed rule, which this
  record used as a scratch diagnostic.

## 11. Reproduce

```
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
S=/tmp/claude-1001/s/730787918976/scratchpad/x2p3
cd /tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x2
python3 -m pytest -q tests/test_x2_package3.py                       # 47 passed
$S/corpora.sh $PWD/implementations/mixed_adaptive/x2.py v3           # recorded/hybrid/adapted, both sites, honest
python3 $S/cmp.py v2 v3                                              # against the v2 files (corpora.sh $S/v2.py v2)
python3 $S/sweep3.py $PWD/implementations/mixed_adaptive/x2.py honest sw-v3-honest.json   # honest|env|env_broadcast|obs|includes
python3 $S/sweep_mut.py $PWD/implementations/mixed_adaptive/x2.py mut-v3.json
python3 $S/precision2.py $S/c-v3-hybrid-6p.json                     # guard precision
```

Scratch harnesses (`diag.py`, `x2eval.py`, `corpora.sh`, `cmp.py`, `sweep3.py`, `sweep_mut.py`, `precision2.py`,
`table21.py`) import the analysis harness `orx.py` and are analysis only; no engine imports them.
