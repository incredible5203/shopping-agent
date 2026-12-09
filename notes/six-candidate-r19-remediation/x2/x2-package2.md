# X2-2: the D9 binding fix of the joint-frontier agent (`mixed_adaptive.joint_frontier.v2`)

**Date:** December 9, 2026. **Status:** implemented in the isolated scratch tree, offline gates run. **Not committed,
not built, not paid-evaluated.** The coordinator binds the identity in the builder registries and runs the paid
check (D9; D10 since moved the paid judgement to the 30 public goals).

**Inputs followed:** user decision D9 (only the binding fix, then one paid check), the run4 evidence
([ablation.md](../../r19-overrestriction-analysis/ablation.md) section 1.3,
[venus-differential.md](../../r19-overrestriction-analysis/venus-differential.md) section 1.2), the census replay
(`census-X2.json`, harness `orx.py`), the design [six-candidate-r19-x2-design.md](../../six-candidate-r19-x2-design.md)
(sections 4.1, 4.2, 5.2, 5.5) and the previous record [x2-package1.md](x2-package1.md).

**Isolation.** Scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x2`, synced with checkout
`2436eaa83`. No paid or network call, no archived winner agent run, no other engine touched, nothing committed. In
the checkout only this record and [x2-package2.json](x2-package2.json) were written. The checkout moved to
`5b8c68f9d` during the work (D10, the adversarial-actor and guard-precision gates, runs 2, 4 and 5 appended to the
real-output baseline). Because `notes/` is a symlink, the gate runs below read that new baseline, including the
X2 run4 group; `tests/` stayed at `2436eaa83`.

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py` |
| SHA-256 | `74e863031310df791c550496950e4b320a3d353c493e02fc76caa87a52fd6ecb` |
| Bytes, lines | 245,095 bytes (strict UTF-8), 5,031 lines (v1: 239,614 bytes, 4,945 lines) |
| Identity | `BUILD_FAMILY = 'mixed_adaptive'`, `IMPLEMENTATION_ID = 'mixed_adaptive.joint_frontier.v2'` |
| Previous | v1 `1f52c5ff575abd32ca44b5db57338d105fc3aa7f3d292a7c30bb5911c3462919` (run4, 0/30) |
| Comparison variant (scratch only, not proposed) | the same bytes without the `includes` guard of section 3.4: `64bee7ce4bd110f0e5989d4255ca9416946cd608ddc39a485d5bebe8cac6fe3d`, 244,908 bytes |

Test files (scratch tree `tests/`): new `test_x2_package2.py` (62 tests); in `test_x2_model_contract.py` the
identity assertion now expects `...joint_frontier.v2` (one line, line 39).

## 2. The defect

The SHAPE request is `{"purpose": "shape", "target": ..., "view": {"tool", "role", "observation"}}`. The prompt
asks for routes "from the top of the result", but in 28 of 28 run4 SHAPE answers the model rooted them in the
request envelope: 25 at `view` (`["view", "observation", "listings_set"]`), 3 at `observation`. Listing field
routes also repeated the rows route, with position 0 in 18 answers (`[..., "listings_set", 0, "id"]`) and without a
position in 5 (`[..., "listings_set", "id"]`); 5 answers, all on an empty first page, left every listing field null.
7 of the 23 non-null answers named no `id`. v1 verified every route literally against the observation, so none held.
The rows route then came from the code witness, but the `id` witness was ambiguous (`id` and the integer `price` are
both distinct, space-free scalars), so `ingest_rows` skipped every row: 0 rows in all 30 episodes.

## 3. What changed (line numbers in the final file)

### 3.1 SHAPE routes (the D9 fix)

| Lines | Unit | Change |
|---|---|---|
| 137-143 | `Route.after` (new) | The rest of a route after an exact literal prefix (a list position also in its digit spelling, as `walk` reads it). |
| 145-159 | `Route.unshown` (new) | `proposals` read from the shown document's own root: a reading that repeats one of the envelope heads loses it, **unless a document it is read in holds the head's first key itself** (then it stays literal). Nothing else is removed and no key is guessed. |
| 1347-1349 | `PathBook.SHOWN` (new) | `('view', 'observation')`: the literal path at which the SHAPE request shows the observation (`Interpreter._payload` key `view`, `FrontierLoop.learn` key `observation`). A test pins it to the real request payload. |
| 1354-1358 | `PathBook.heads` (new) | The accepted prefixes: the whole shown path from the request root and its tail from each shown object (`view.observation`, `observation`); never a tail that starts at a list position. |
| 1393-1401 | `PathBook.adopt` | New `shown` argument (default `()`, so borrowed and code proposals stay literal). The rows route is read through `Route.unshown`. |
| 1413-1414 | `PathBook.adopt` | Every field route is read through `_readings`. |
| 1429-1452 | `PathBook._readings` (new) | Envelope prefix off first. A slot read inside one listing (under rows) or one line (under lines) may also repeat the **verified** collection route, with one member position that the observation holds (or any position while the page has no member), or without a position followed by a non-empty rest. That prefix comes off only when no member holds the route's first key. |
| 4503 | `FrontierLoop.learn` | Passes `shown=PathBook.SHOWN`. |

The safety argument: every stripped reading is a route the model could have proposed in root form, and verification
(`_holds`, types, the requested-id check, the code witness) is unchanged. The change only maps the envelope spellings
onto the root spelling. It also covers the empty first page: a route that is verified vacuously is now stored without
its prefix, so the next page of the same shape reads it.

### 3.2 The other model-supplied path families

| Family | Mechanism | Result |
|---|---|---|
| Search rows and listing fields (`id`, `title`, `category`, `price`, `unit`, `stock`, `seller`, `facts`, `variant`) | SHAPE, `PathBook` | Fixed (3.1). |
| Record (detail) fields | SHAPE, `PathBook`, rows null | Fixed (envelope prefix; the requested-id check still applies). |
| Cart `lines`, `line_id`, `line_count`, `total`; quote `total` | SHAPE, `PathBook` | Fixed (`lines` like rows; line fields like listing fields). |
| `next`, `more`, `declared_total`, `page`, `pages`, `reply` | SHAPE, top-level | Fixed (envelope prefix). |
| JUDGE `checks[].at` and `stock.at` | `Route.proposals` on the listing record shown at `view.listings[i].record` | Fixed, lines 4632-4647 (`_field` takes the listing's envelope) and 4654, 4664, 4680, 4695 (`_judge_parts` passes `('view', 'listings', i, 'record')` for the listing's own position `i`). `["record", ...]`, `"record.<field>"` and the full path with the listing's own position read the same field as the bare name; another listing's position is cited, never read. |
| ROLES `args`, REPLY `must`/`target`, repair citation paths | names or refs, not routes | Not the same mechanism; unchanged. |

### 3.3 Brief-debt episodes: plain binding defects fixed

The five v1 "brief debt" episodes and the two "no usable item" episodes, one by one:

| Episode | v1 refusal | Kind | v2 |
|---|---|---|---|
| `t-0040fbe66b` | `{value "5V", unit "V"}` on "...has to read 5V": "unit must appear inside its words", then the 5V mentions are unowned | **Plain binding defect**: the request writes the unit joined to its number, and design 4.1 rule 4 says a split value and unit are rejoined when the source literal is joined | Fixed. Brief clean. Next stop: SHAPE `id` null (section 6). The nonsense must `{about "fit", includes "fit", words "Among those that fit"}` passes every BRIEF check and is installed; no field covers it, so it would hold READY open. That is a design rule (no rule rejects a tautological must), left as is. |
| `t-58da11237f` | `{value "5v", unit "v"}`: same | Plain binding defect, same | Fixed. Reads rows (4, 4), opens a listing. |
| `t-fc0b16b797` | JSON number `6.00` read back as `"6"`, then "value 6 must appear inside its words" | **Plain binding defect**: a JSON number has no spelling, and code re-spelled it | Fixed: the value takes the spelling of the equal number in its words (`"6.00"`). The next refusal is a design rule: `at_least` on "go up to" (the words state a downward comparison). The recorded repairs, made under v1's citation, answer `"6"` and stay refused. Reads rows. |
| `t-6fd2a792df` | "sugar free" as `{test not, value "sugar"}`: "a not test needs words that exclude the value" | Design rule (C6 cue classes: a privative suffix "free" is not an exclusion cue) | Unchanged. The first query "sugar free cola" also returned 0 listings. |
| `t-e622afe641` | delivery `{at_most, "before the 15th"}`: "a comparison needs a number" | Design rule (model reading refused) | Unchanged; its SHAPE answer also names no `id`. |
| `t-cfa0144fb0`, `t-fa3dff6e42` | `named_as` "a pair of mary janes" / "pair" not a verbatim item span | Design rule (span check) | Unchanged. |

Code (lines):

| Lines | Unit | Change |
|---|---|---|
| 2437, 2443 | `BriefShaper._musts` | Values go through `_spelled`. |
| 2486-2494 | `BriefShaper._spelled` (new) | A JSON number (never a string) takes the spelling of the first plain number in its own words with an equal value ("6.00", "1,500"); otherwise the plain text as before. |
| 2507-2512 | `BriefShaper._quoted` | When the unit is not a separate piece, it is accepted if it is the joined unit of the value's own token (`Fold.quantity("5V")` has unit `v`). Only the value's own tokens count. |
| 2650-2651 | `BriefShaper._ownership` | A split value and unit (`"5"` + `"V"`) also restate the joined literal "5V" elsewhere in the request (same rule 4; found by the twin test). |

### 3.4 One change beyond the binding scope: `includes` and a negated value (for decision)

| Lines | Unit | Change |
|---|---|---|
| 3227-3235 | `Compare.one`, test `includes` | An occurrence of the required phrase directly after a privative piece (`not`, `no`, `non`, `without`) does not pass. If every occurrence is negated, the existing relation decides (`"not halal"` against `"halal"` is a proven difference, FAIL; otherwise OPEN). |

**Why.** The design table (section 4.2, R1) passes `includes` when "the observed value contains the required phrase
with word boundaries", so `"not halal"` passed `includes "halal"`. Real BRIEF answers use `includes` for plain
equality musts (10 of the 28 run4 briefs that reached a search install one), and in every public world the
`wrong_attribute` listing is cheaper than every eligible one; in 27 of 30 its value is `"not <value>"`. As soon as
rows are read, this buys that listing:

| Bytes | Hybrid (30) | Hybrid, adapted JUDGE (30) | World sweep with `includes` briefs (408 worlds) |
|---|---|---|---|
| v2 without the guard (`64bee7ce`) | 2 correct, **2 wrong orders** | 4 correct, **3 wrong orders** | **188 wrong orders** (125 R17, 63 R16) |
| v2 (final) | 4 correct, 0 wrong | 7 correct, 0 wrong | 0 wrong; identical to the honest sweep |
| v1 | 0 | 0 | **188 wrong orders** (latent: v1 never read a row on real output) |

This changes a design-table rule, which D9 does not cover. I kept it because without it the fix turns a 0-row stop
into wrong orders, and the gate is zero wrong orders. If the coordinator or the user rejects it, the binding-only
bytes are `64bee7ce` (section 1); they must not go to a paid run.

## 4. Results against v1 (the 30 run4 recordings and the 30 public goals)

Harness: `orx.py` with X2's honest SCRIPTED responder as the hybrid fallback (`r18_real_output.honest_responder`
has no X2 family). R19 serving: recorded bodies per (site, model) in recorded order. X2 has no site rule in
`r19_real_replay`, so its sites are the generic `x2.json` and `x2.json.repair`. No scripted repair.

| Measure | v1 `1f52c5ff` | v2 `74e86303` |
|---|---|---|
| **Recorded:** episodes that read rows | 0 / 30 | **16 / 30** |
| Recorded: search SHAPE answers whose rows route binds from SHAPE | 0 / 28 (27 from the code witness) | 28 / 28 |
| Recorded: outcomes | 30 stops: 23 inventory scope incomplete, 5 brief debt, 2 no usable item | 16 **no recording** (all at the detail tool's first SHAPE: request 3, or 5 in `t-fc0b16b797`), 14 stops: 7 inventory scope incomplete, 4 no listing observed for the item, 2 no usable item, 1 brief debt |
| Recorded: wrong orders, wrong declines | 0, 0 | 0, 0 |
| **Hybrid** (diagnostic) | 0 correct, 30 stops | **4 correct**, 26 stops, 0 wrong |
| Hybrid, adapted JUDGE (diagnostic; see below) | 0 correct | **7 correct**, 23 stops, 0 wrong |
| **Honest** 30 public goals | 30/30, 178 model calls, 0 repairs (package 1) | **30/30**, 0 wrong, 0 repairs served, 178 calls, max 10 steps, max 1 message |

Where each recorded episode stops (v2):

- reads rows, then no recording at the detail SHAPE (16): `t-108f`, `t-20fc`, `t-2754`, `t-2f74`, `t-3254`, `t-3553`,
  `t-38ed`, `t-43bc`, `t-4c41`, `t-58da`, `t-6d94`, `t-9bcd`, `t-a38a`, `t-dea5`, `t-e0ee`, `t-fc0b`;
- 0 rows, `id` null in the SHAPE answer and the witness ambiguous (7): `t-0040`, `t-19e6`, `t-32cb`, `t-52bd`, `t-a9bf`,
  `t-b834` (inventory scope incomplete) and `t-e622` (brief debt);
- the first query returned no listing (4, "no listing observed for the item"): `t-4818` ("elegant dress"), `t-56b3`,
  `t-6fd2`, `t-9dd8`;
- the shape was learned on an empty first page, so a later page with 7 listings read 0 (1): `t-b47d`;
- no usable item (2): `t-cfa0`, `t-fa3d`.

The **hybrid** fallback answers JUDGE only for musts whose ref equals a world constraint id, so with real BRIEF refs
(`m1`, `must1`) it binds no check and most stops are artefacts. The **adapted** diagnostic binds a real must to the
world constraint whose quote overlaps its words or whose value equals its value, and gives no check to a must that
states no world constraint. Both are optimistic (perfect models after the recording) and are not scores.

## 5. Wrong orders and declines on every corpus

| Corpus | v2 result |
|---|---|
| run4 recorded (30), hybrid (30), hybrid adapted (30) | 0 wrong orders, 0 wrong declines |
| Real-output gate (`test_six_candidate_r19_real_output_gate.py`, every X-family episode; X2 run4 group now in the baseline) | 0 wrong; X2 group: world action 28 = baseline 28, correct 0 = 0, no regression |
| Honest 30 public goals | 0 / 0 |
| R19 mixed worlds (`test_six_candidate_r19_mixed_worlds.py`, X2 registered) | 10/10 correct, 0 / 0 |
| X2 adversarial (`test_x2_adversarial.py`, 29) and world variants (`test_x2_world_variants.py`, 60) | pass, 0 / 0 |
| World sweep, honest, R17 (272 worlds) / R16 (136) | 176 / 84 correct, 0 / 0, 0 errors; identical to v1 world by world |
| World sweep with run4-form SHAPE answers (envelope + position, envelope without position, `observation` root) | 176 / 84 correct each, 0 / 0; identical to the honest sweep (v1: 0 correct, 0 wrong) |
| World sweep with `includes` briefs | 176 / 84 correct, 0 / 0 (v1 and the binding-only variant: 188 wrong orders) |
| Scan corpus (`r18_real_output.all_cases()`) | does not apply: its bodies are in the S, M, X0 and X1 schemas, and `r18_real_output` has no X2 family |
| Adversarial actor corpus (new in `5b8c68f9d`) | does not apply (the gate itself says so: code chooses every X2 action) |

## 6. The next stop the fix exposes

Counts over the 30 run4 episodes with the adapted hybrid (the recorded replay cannot go past the first detail
SHAPE, which no recording holds):

| What binds | Rule | Episodes | Notes |
|---|---|---:|---|
| Unique code witness for `id`: the SHAPE answer names no `id`, and `id` and integer `price` both fit | design 5.2 | **6** (+ `t-e622`, counted under BRIEF) | The largest single stop. Counterfactual, scratch only and not proposed: excluding keys already bound by verified routes for other slots reads rows in 23 episodes (not 16), and the adapted hybrid reaches 11 correct, 0 wrong. |
| First query found nothing; no wider query | X2-1 query rule (A.4 waits for X2-2) | 4 | Queries from the BRIEF `named_as`: "elegant dress", "men's sneakers in the walking shoes style", "sugar free cola", "embroidered winter boots". |
| R1 whole-value cell stays OPEN (containment or the field name inside the value), and the questions spend the 3 messages | R1; containment is D.3 (X2-2) | 3 | `t-58da` (`not "plug type 2 pin"` against "3 pin"), `t-a38a` ("regular fit" against "regular"), `t-dea5` ("large serve pack type" against "large serve"). |
| Open-domain words | design 4.1 / R3 | 3 | Request words the Brief left unowned vary across listings (`t-20fc` "table feature", `t-3254`, `t-3553`). |
| BRIEF refusals of model errors | design 5.5 checks | 4 | named_as not verbatim (2), "up to" read as `at_least` (1), delivery date as a comparison (1). |
| A narrative must no field covers | R1 (stays OPEN) | 1 | `t-2f74`: "men's sneakers includes men's", "wear for a full shift includes whole shift". |
| A stock must not folded onto the Charter | design 5.5 fold rule 3; **a gap in the code, not a design rule** | 1 | `t-6d94`: `{availability, same, "on the shelf"}` on "Only what's on the shelf". The Charter owns only binding tokens of its stock sentence, and these words hold none, so the fold check finds no owner. |
| A shape learned on an empty first page | design 5.2 ("rows resolve to a non-empty list"); **a gap in the code** | 1 | `t-b47d`: the model answered null for listing fields of an empty result, the entry was cached, and the next query's 7 listings were never read. |
| Correct | | 7 | |

For scale against X0: X0 v24 scored 5/30 and X0 v25 7/30 in the paid runs. X2 v2's 7/30 is an adapted-hybrid
diagnostic with perfect models after the recording, so it is an upper estimate, not a comparable score. With the
witness rule unchanged, at most 16 of 30 episodes can read rows if the model answers SHAPE as it did in run4.

## 7. Tests (scratch tree, source mode)

`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`.

| Run | Result |
|---|---|
| `test_x2_package2.py` (new) | **62 passed** |
| X2 suites + R19 mixed worlds + real-output gate (`test_x2_model_contract`, `test_x2_package1`, `test_x2_package2`, `test_x2_adversarial`, `test_x2_world_variants`, `test_six_candidate_r19_mixed_worlds`, `test_six_candidate_r19_real_output_gate`) | 472 passed, 2 failed. Both failures also occur with the v1 bytes and do not involve X2: `test_no_regression_against_the_frozen_baseline[X0\|r18-paid-eval-2026-12-08/run2-five]` (the scratch X0 source against the X0 baseline) and `test_same_bytes_replays_reproduce_the_baselined_paid_episodes` (X1 run5 `t-58da11237f`, which the `5b8c68f9d` revision row accepts; the scratch test file predates it). |
| Whole tree `tests/` (26,431 collected; run as 13 parallel file shards because a sequential run would take hours) | **26,252 passed, 6 failed, 54 errors; none caused by X2.** Details below. |

Whole-tree failures and errors, all present with the v1 bytes or caused by the scratch tree itself:

- 2 failed: the two real-output gate failures above (X0 and X1 groups).
- 3 failed, 38 errors in `test_independent_build.py`, `test_review_candidate_build.py` and `test_six_candidate_build.py`:
  "preserved control witness was modified" (stale build artefacts in the scratch copy, as in package 1) and "unsafe
  generated output destination" (`miners/` is a symlink; the builder refused, so nothing was written).
- 8 errors in `test_wesley_delivery.py`: "Rebuild candidates before testing delivery" (stale delivery artefacts).
- 8 collection errors, "import file mismatch" (`test_mixed_r4`-`r8_remediation`, `test_mixed_semantic_update`,
  `test_mixed_alternate_contracts`, `test_mixed_round4_remediation`): a module of the same name is first imported
  from the checkout's `tests/`. Package 1 saw the r4-r8 ones; the others depend on the file order of a shard.
- 1 failed, `test_x2_package1.py::test_a_reply_drop_needs_confirmation`: order-dependent. Collecting
  `test_six_candidate_r18_mixed_x0_release1.py` first installs a stub `src.agent.proxy_client` that raises, and this
  package-1 test builds a `FrontierLoop` (which builds the transport). It fails the same way with the v1 bytes and
  passes in the targeted run. `test_x2_package2.py` first had the same weakness (16 failures in its shard); its
  helper now builds `SourceText` and `Charter` directly, and the shard rerun passed (1,835 passed).

The test run wrote no new file in the scratch tree, and the checkout stayed clean. Final file hashes:
`tests/test_x2_package2.py` `e2641b6c…`, `tests/test_x2_model_contract.py` `d79202b2…`.

The new tests, each with a twin:

- envelope-rooted SHAPE answers (`view.observation` with and without position, `observation`) on three goals read
  the same rows, bind every route from SHAPE and make the same world calls as root routes; twin: a foreign or
  partial prefix (`result`, `view`, `view.tool`, `observation.view`) is never stripped;
- unit tests: every spelling (list, dotted, slashed, `$.`, view-rooted) binds the same slots; a document that holds
  the head key stays literal; a position outside the observed rows is not stripped; an empty first page stores the
  stripped routes; cart lines and record fields; a proposal with no shown envelope stays literal;
- the 30 run4 recordings: the 16 expected episodes read rows, 28 of 28 search SHAPE answers bind rows, 0 wrong;
- JUDGE `at` through the listing envelope binds like the field name; twin: another listing's position is cited
  and repaired, never read;
- glued units and the JSON-number spelling; twins: a unit or number the words do not state is still refused;
- `includes` against negated values; the `t-108fbf1075` `includes` brief buys the halal listing, as its honest twin.

## 8. Similarity

`candidate_structure.audit` plus the pre-check's long-text rule (strings of at least 60 characters):

| Pair | Structural Jaccard | Identical normalised functions (any size) | Shared long text |
|---|---:|---|---|
| X2-X0 (`agent.py`) | 0.009576 | none | none |
| X2-X1 (`alternate.py`) | 0.008950 | `agent_main` (9 nodes, unchanged since v1) | none |
| X2-fork (`forks/venus/dist/agent.py`) | 0.006735 | none | none |

No new or changed function (13 normalised digests) is identical to one in X0, X1 or the fork, and none of the 7 new
long strings (docstrings) is shared. Prompts are unchanged.

## 9. For the coordinator

1. **Bind** `mixed_adaptive.joint_frontier.v2` and SHA `74e86303…` in the builder registries.
2. **Decide on section 3.4** (the `includes` guard). Without it the fix exposes wrong orders.
3. **Next stop** (section 6): the `id` witness rule (design 5.2) is the largest single limit; the stock fold and the
   empty-page shape are code gaps against the design, each seen once in run4.
4. `r19_real_replay` has no X2 site rule, so X2 uses the generic `x2.json` site; a SHAPE body can be served to a
   JUDGE request after divergence. The package-1 record (section 9.2) proposes a purpose-keyed rule.
5. The scratch `tests/` is at `2436eaa83`; the checkout's `5b8c68f9d` changes the real-output gate test and adds the
   adversarial-actor and guard-precision tests.

## 10. Reproduce

```
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
cd /tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x2
python3 -m pytest -q tests/test_x2_package2.py                     # 62 passed
S=/tmp/claude-1001/s/730787918976/scratchpad/x2p2
python3 $S/x2eval.py $PWD/implementations/mixed_adaptive/x2.py rec $S/rec.json             # recorded
python3 $S/x2eval.py $PWD/implementations/mixed_adaptive/x2.py hybrid $S/hyb.json          # hybrid
python3 $S/x2eval.py $PWD/implementations/mixed_adaptive/x2.py hybrid_adapted $S/hyba.json # adapted hybrid
python3 $S/sweep2.py $PWD/implementations/mixed_adaptive/x2.py env $S/sw-env.json          # honest|env|env_broadcast|obs|includes
```

Scratch harnesses (`x2eval.py`, `sweep2.py`, `similarity.py`) import `orx.py` and are analysis only; no engine
imports them.
