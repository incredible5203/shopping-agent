# S1 R18 similarity restructuring (Wesley, round 1)

Task 3 of the SINGLE build: S1's R18 changes had raised its cross-family structural Jaccard
slightly ([s1-handoff.md](s1-handoff.md), similarity section). Plan §9 says the build must not
raise these values. S1 was restructured with its behaviour unchanged until every S1 pair is at or
below its R17 value, measured the same way.

Nothing is committed or staged. Only `implementations/single_precision/alternate.py` changed. No
test, fixture, harness, builder or other engine was edited, and no test case was added: behaviour
is unchanged, and that is proved by the equivalence evidence below.

## Bytes

| Field | Value |
|---|---|
| Source | `implementations/single_precision/alternate.py` |
| Identity | `single_precision.obligation_graph.v22` (unchanged) |
| Before | `297ef512387dc11368fb25071ae006b47aec79e35acb5233b268eb911665b632`, 464955 bytes |
| After | `7ef7be233c76a6d94b4f6d463593e394daf347951eafba84a6a63c33a1b0acd6`, 463972 bytes (strict UTF-8, below 900000) |
| `InferenceModelPolicy` AST | `b9891d51…` before and after; the class is untouched |
| Protected native ASTs | Unchanged, before and after: `plan` `b58b58e6…`, `optional_question` `e46b74e9…`, `decisive_question` `39fddf4f…`, `proof_outcomes` `7ae9b707…`, `cart_work` `7b5bc03b…` |
| Checkpoint | `checkpoint.py source` passes (rc 0). It reports S1 at 463972 bytes with SHA-256 `7ef7be23…` and policy AST `b9891d51…`, and no native-method delta. |

## Method

**Measurement.** Each S1 version is compared with the five other R17 artifacts at `b7662893`,
using the shingles of `candidate_structure.py`: windows of 12 AST node types in `ast.walk` order,
after name and literal normalisation, compared by Jaccard. The comparison uses the tool's own
`canonical`/`shingles`/`audit`; the scratch scripts are listed at the end. The R17 values are those
of the R17 S1 artifact against the same five artifacts.

**Why the proposal alone was not enough.** `ast.walk` is breadth-first, so a shingle is a slice of
one depth level that runs across neighbouring statements and methods. Moving code changes the
windows at its edges, and what that does to a given pair is close to random. The four
restructuring steps proposed in the hand-off were therefore applied one candidate at a time and
measured. A step was kept only where it did not raise a cross-family pair.

Applied in full and in order, the proposal **raised** every cross-family pair further (×10⁻⁶,
relative to R17):

| State | S1–M0 | S1–M1 | S1–X0 | S1–X1 |
|---|---:|---:|---:|---:|
| `297ef512` (before) | +84 | +121 | +292 | +33 |
| Proposal step 1: node reader at every site | +139 | +170 | +287 | +127 |
| + step 2: `node_shapes` split into passes from a table | +202 | +240 | +295 | +110 |
| + step 3: `bare_appraisal` folded | +209 | +228 | +290 | +104 |
| + step 4: one word-folding method | +224 | +255 | +292 | +106 |
| **Adopted (below)** | **−86** | **−17** | **−29** | **−78** |

The adopted set takes:
- steps 1, 3 and 4 where they measure well;
- step 2 in a different form;
- six further behaviour-neutral restructurings, each a deduplication or a named node predicate.

## Changes (line numbers at `7ef7be23`)

### Step 1: one dict-node reader

`nodes_of(bag, key)` (:548) yields only the dict nodes of a compiled list. It replaces the
list-and-dict guard loops in these places:
- `node_shapes`: the placeholder slots (:633), the tool slots (:637), constraint value and unit
  (:678), and money-debt clauses (:694);
- the two retired-duty filters of `configure` (:865, :870).

It is **not** used at four other sites, for these reasons:
- **`unowned_sentences`.** The old `raw.get("money_debts", [])` raises on a non-list value, so the
  reader would change behaviour. The four list-validated groups also measured worse there.
- **`source_nodes` `represented` and `literal_searches`.** Both raised S1–M1 (+0.000045 and
  +0.000018).
- **`schema_roles`.** That loop was rewritten instead; see "Further restructurings".

### Step 2: `node_shapes` as node passes, in a different form

Splitting `node_shapes` into four passes dispatched from a table of node kinds raised S1–M0 and
S1–M1 by about +0.00006 to +0.00007 at every stage it was tried, so it was not adopted. Instead,
`node_shapes` (:620) now names its inline node predicates:
- **`settled_debt(debt)`** (:717): a money debt whose own quote the comparison parser reads.
- **`budget_edge(edge)`** (:725): an upper-bound edge onto the rules budget node. It is folded into
  that node at :704.
- **Ranks in one pass** (:656–665): sort by distinct integer ranks, then drop used and null ranks.
- **Tool slots in one pass** (:637–645): empty slots are unbound and a declared parameter name
  becomes a one-step path, rebuilt as one mapping.

### Step 3: the bare appraisal head inside the appraisal grammar

`bare_appraisal` is gone. `appraisal_edge(phrase, bare=True)` (:3721) carries the subjectless
head as one head-word grammar: a single `re.fullmatch` over the folded head words, covering
interjections, then "okay then", or an optional perception verb, intensifiers and one evaluative
word. The only caller is :4274.

The old function and the new path were compared on 1,425,765 generated phrases. They are built
from every sequence of up to four words over a 26-word vocabulary that covers all the head sets
plus distractors, each in plain, title-case-with-"!" and comma-separated form. There were zero
differences.

### Step 4: one word-folding method

`folded_words(text, keep_ss=True)` (:1108) is now the only word key used by:
- `literal_in_quote` (:1121), with `keep_ss=False`, so it keeps its own fold of "ss" words;
- `contains_words` (:2288);
- `source_literal` (:1183);
- `item_scoped` (:1213).

The four local `words`/`tokens` helpers are gone. `literal_jobs` (:1189) builds its literal set
once (`values`, :1203).

### Further restructurings (behaviour-neutral, measured)

- **The optional decline scope is verified once (plan §9, rule 4).** R18 had added
  `limited_decline_authority` and still kept the R17 block, which re-verified the same conditions
  and could no longer fail. The method is removed. `configure` (:921–940) now decides the grant
  where R17 verified the scope. An unauthorised scope is dropped with `decline_scope_not_granted`;
  an authorised one adds its listed queries. No query is added unless all of them pass, as before.
- **`schema_roles`** (:553):
  - the contract's slot names form one first-wins mapping (:561–564);
  - `terminal_node(description)` (:579) names the terminal node a store description declares:
    decline on a no-fit or without-buying effect, buy on one unnegated purchase verb.
- **`unowned_sentences`** (:590):
  - the objective and decline-scope quotes are read by key (:600);
  - the compiled literals are listed once (:605).
- **`source_nodes`** (:1036): `message_duties()` (:1113) yields the unnegated "before/first, ask
  me" sentences, and the node check is at :1095.
- **`ask`**: `indifferent_duty_answer(question, interpretation)` (:4554) is the predicate behind
  "an indifferent answer performs the asked duty" (:4655).
- **`repair_route()`** (:507): one method for the author-first repair route that `extract` (:491)
  and `execute` (:6016) had each computed inline.

## Similarity (`s1-structure-2.json`)

Jaccard values, with the intersection in brackets. "Before" is `297ef512`; "after" is `7ef7be23`.

| Pair | R17 | Before | After | After − R17 |
|---|---|---|---|---:|
| S1–S0 | 0.047624 (7126) | 0.045576 (7178) | 0.045600 (7162) | −0.002024 |
| S1–M0 | 0.013725 (2186) | 0.013809 (2307) | 0.013639 (2273) | −0.000086 |
| S1–M1 | 0.012584 (1978) | 0.012705 (2096) | 0.012567 (2068) | −0.000017 |
| S1–X0 | 0.012127 (2221) | 0.012419 (2371) | 0.012098 (2305) | −0.000029 |
| S1–X1 | 0.012152 (1738) | 0.012185 (1838) | 0.012074 (1816) | −0.000078 |

- **Every S1 pair is at or below R17.**
- **`candidate_structure.audit` on S1 with the five R17 artifacts:**
  - 6 distinct normalised architectures;
  - 0 identical normalised functions in every pair;
  - prompt-word Jaccard unchanged (no prompt text was touched).
- **For information, against the current working-tree sources of the other engines:**
  - S1–M0 0.013327, S1–M1 0.012516, S1–X0 0.011824 and S1–X1 0.012157, all lower than with
    `297ef512`;
  - S1–S0 0.043835 against S0 `db55f5d3`, against 0.043766 with `297ef512`. That is still well
    below R17's 0.047624; S0 is being changed in parallel.

## Behaviour equivalence and gates

**Trace equality** (`s1-unsafe-scan-r18-2.json`):
- every S1 case of `tests/r18_real_output.py`, 461 runs, on both `7ef7be23` and `297ef512`;
- each run compared on world actions, orders, declines, verdict, first stage, outcome and
  inference-call count;
- **0 differences**;
- a baseline-against-baseline rerun also gave 0 differences.

**Unsafe scan** (same file):
- 86 correct, 375 safe stops;
- **0 wrong orders, 0 wrong declines**;
- by corpus: recorded 6/19, kevin 45/61, anthony 16/0, wesley 19/295, identical to
  `s1-unsafe-scan-r18-1.json`;
- the gate problems are only the two conflict-A prose bodies.

**Unit-level fuzz** (scratch `fuzzeq.py`):
- the 1019 raw contracts that reached `node_shapes` or `configure` while the baseline ran those
  461 cases, 216 of them unique;
- each replayed with 12 seeded shape mutations of the slots, selectors, placeholders, objective
  synonyms and ranks, count quantities, split value and unit, money debts, budget relations, unit
  spellings, decline scopes, retired duties, generic qualifiers, invented queries and tool lists;
- run through both sources on fresh instances;
- compared on output, exception, emitted events and graph state (`contract`, `items`, `roles`,
  `compile_diagnostic`, money nodes, opening claims, limit);
- 5616 comparisons, **0 differences**.

**Gate 1** (`s1-wesley-1-gates.json`):
- 622 nodes: S1 acceptance 125, `[S1:` replay 461, `test_six_candidate_r18_single_s1_backstops.py`
  36;
- **620 passed, 2 failed**;
- inputs stable (S1 `7ef7be23` and S0 `db55f5d3` before and after);
- both failures are conflict A, unchanged from `297ef512`:
  - `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S1:recorded/S1/run3:S1:t-20fcb00ff0:6]`
  - `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S1:recorded/S1/run3:S1:t-fc0b16b797:10]`

**Gate 2** (the 64 single-loading files of `s0-gate2-3.json`, 8 shards):
- 9232 nodes: 9213 passed, 19 failed; inputs stable;
- **S1 (alternate) failures: exactly the 10 recorded conflicts B–D of s1-handoff.md, and no new
  one:**
  - B: `tests/test_single_r11_remediation.py::test_outer_json_fence_is_only_a_format_adapter[alternate-whole_fence]`
  - C: `tests/test_single_r11_remediation.py::test_small_budget_completion_is_a_same_input_native_gain[alternate]`
  - C: `tests/test_single_r12_remediation.py::test_model_policy_ast_remains_exactly_the_previous_delivery[alternate]`
  - D: `tests/test_six_candidate_r17_single_s1_guards.py::test_unreachable_coverage_stops_the_traversal_early`
  - D: `tests/test_six_candidate_r17_single_s1_round2.py::test_unproved_optimum_is_never_bought_at_tight_limits[{False,True}-{10,8,6}]` (6 nodes)
- The other 9 failures load S0 or M0 and are not judged here:
  - the `primary`, `[single_precision]` and `single_precision.agent.py` nodes;
  - the `multi_optimizer` nodes;
  - `test_real_body_d1_boundary_finishes_with_the_best_verified_candidate[S0]`.

## Limits

- **Small margins.** S1–M1 is 0.000017 below R17, about 3 shared shingles, and S1–X0 is 0.000029
  below, about 6. Any later S1 edit must be measured again with the same method.
- **Pair-specific effects.** The breadth-first shingles make the effect of an edit specific to each
  pair. The kept steps were chosen by measurement among behaviour-neutral restructurings.
  Proposal step 2, as written (passes from a table), and step 1 at four sites raised the values and
  were not adopted.
- **S1–S0 rises slightly against the current S0 source**: 0.043766 → 0.043835 against `db55f5d3`.
  It is still below R17's 0.047624, and against the R17 S0 artifact it is 0.045600, down from
  0.047624. The final 15-pair gate must be rerun on the final S0 bytes.
- **Gates 3–5 are not run.** These are the paired historical gate, the reviewers' probe folders
  and the final 15-pair structure run on built artifacts. No artifact was built or staged.
- **The conflicts A–D remain open for adjudication**, unchanged.

## Scratch tools

All are in `/tmp/claude-1001/s/730787918976/scratchpad/single/s1/`, plus `../sim/`:
- `sim.py` and `meas.py`: Jaccard against the R17 artifacts;
- `locate.py`, `hot1.py` and `density.py`: where the shared windows sit;
- `patches.py` and `combine.py`: the candidate restructurings, measured one at a time and combined;
- `diffscan.py`: trace equality and the unsafe scan;
- `fuzzeq.py`: unit-level equivalence;
- `gate.py`: the gate shards;
- `protect.py`: the protected AST hashes.

## Addendum: rerun with the final S0 bytes (`27c6e731`)

S0 changed in parallel ([s0-wesley-1.md](s0-wesley-1.md)). With S1 still at `7ef7be23`:

- **Gate 2 rerun** (the same 64 files, `s0-wesley-1-gates.json`): 9232 nodes, 9213 passed, 19
  failed, inputs stable (S0 `27c6e731`, S1 `7ef7be23`). The S1 failures are again exactly the 10
  recorded conflicts B–D listed above; no new S1 failure.
- **S1–S0 at the final bytes**: 0.043040 with both final (the four other engines at R17), below
  R17's 0.047624 and below the 0.043835 measured against `db55f5d3`. The S1 cross-family values
  above are unchanged by the S0 edit (they compare S1 with the R17 artifacts).
- With all six current working-tree sources: S1–M0 0.013318, S1–M1 0.012455, S1–X0 0.011824,
  S1–X1 0.012083, all below R17 (M0, M1, X0 and X1 are other operators' in-progress bytes; their
  hashes are in [s0-structure-2.json](s0-structure-2.json)).
