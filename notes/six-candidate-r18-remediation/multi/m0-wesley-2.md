# M0 R18 pass 2 (Wesley build): B-M0-R21, completeness from the table's own span ownership

**Scope:** M0 only (`implementations/multi_optimizer/agent.py`, identity `multi_optimizer.constraint_table.v22`, unchanged).
The work fixes the one M0 engine defect of the independent adjudication
([record](../adjudication/r18-wesley-adjudication.md), entry `B-M0-R21`). Plan basis: section 2, common
("Completeness comes from code-side span ownership, never from overriding the model's flag"), and section 9 (M0: constraint
table, rows reconciled row by row).

Nothing was committed or staged. No test, fixture, harness, builder or other engine was edited; the only test change is
new cases in the untracked M0 witness file `tests/test_six_candidate_r18_multi_m0_section6.py`. No paid inference and
no network were used, and no archived winner was run. The two M1-protocol bodies `:16` and `:18` were not attempted; the
user has since decided them (frozen-fixture draft F4: M0 may stop safely).

## Bytes

| | SHA-256 | Strict UTF-8 bytes |
|---|---|---:|
| Start of this pass (pass 1 final) | `b4584780ef045b7fc8a47fc6d9bffad4b362b77353ec27424f0313e7435c0f7c` | 563,168 |
| **Final** | **`fcd81127ba96e72e13a8f2e46c50d02fb285841bcaa0a9183891dd44c641d2ee`** | **566,904** |

- The file is below the 900,000-byte limit.
- **Protected ASTs:** `CandidateTable.acquisition_priority`, `competitive`, `bounded_baskets` and
  `OptimizerEpisode.ordered_proof_priority` are AST-identical to `b4584780` and to the R18 start (`72f759fe`).
- **Model policy:** the `InferenceModelPolicy` AST is identical to `b4584780`. It differs from the R18 start only by the
  section 5 delta recorded in `model-policy-deltas.json`.
- **Prompts:** no prompt text changed.
- **Changed methods:** only `CandidateTable.validate_semantics` and the new `CandidateTable.unowned_clauses`, plus the
  new module function `inert_remark`.

## The defect

- **The node:** `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[M0:recorded/M0/run3:M1:t-fc0b16b797:21]`.
- **What happened:**
  - The recorded body is the real Luna glasses body. The harness serves it to M0's Haiku request, so M0 quarantines it,
    and the Luna fallback receives the scripted minimal fix.
  - That contract has a full clause ledger and `coverage_complete:false`.
  - M0 refused it at the first line of its coverage check (old `agent.py:3237`, "explicit incomplete request coverage
    remains unresolved"), before looking at the ledger.
- **Required behaviour (the ruling):**
  - Completeness comes from M0's own span ownership of its ledger.
  - An explicit false flag blocks only when that ownership finds a gap or an unresolved clause.
  - A flat contract with no ledger stays blocking (draft T3).

## The fix (line numbers of the final bytes)

**1. `inert_remark` (2352–2354).** This is M0's existing narrative-cue test, extracted unchanged from the code-owned
skipped-sentence path. The cues are:
- binding grammar, `BINDING_CONTEXT`, `BINDING_EXCLUSION` and `DECLINE_RULE`;
- count limits and digits;
- the closed cue words (only, budget, spend, pay, price, cost, cheap*, ask, tell, message, before, after, unless, if).

That path now calls it (3326) with the same predicate, so `coverage_complete:true` behaviour is unchanged.

**2. `CandidateTable.unowned_clauses` (3146–3175).** It reconciles the ledger with the table's rows, clause by clause.
- **Owners.** A clause is owned where a row quotes it:
  - a row the clause targets. Targets cover items, predicates, duties, choice groups, relations, fallbacks, `budget`,
    `objective`, `same_seller`, `question_limit`, `money_bounds` and `decline_scope`;
  - any requirement (predicate) or duty row;
  - a row the table owns from the request itself: the count-limit sentences of `source_count_limits` (step and message
    limits) and the terminal decline-rule matches of `DECLINE_RULE`. `normalize_contract_shapes` already removes the
    model's duties for both and their clause targets.
- **What may stay unquoted.** Within a clause, the part no row quotes may contain only punctuation and the closed
  connectives (and, also, then, so, but, plus, too, please). An example is the ", and" between the two decline-rule
  phrases.
- **Context clauses.** A context clause with no targets that no row touches is owned as context only when all of these
  hold:
  - it is an `inert_remark`;
  - it has no negation word (not, no, never, without, nothing, none, nor, except, n't);
  - it has no amount symbol (`$ € £ % + /`).
- **Everything else** is returned as unowned: a clause whose binding text no compiled row quotes, however it is
  labelled or targeted.

**3. `validate_semantics` (3273–3278 and 3331–3339).** Let `doubted` mean `coverage_complete is False` with no discovery
debt.
- **No change in these cases:**
  - A false flag with discovery debts (`complete:false` with sourced `unresolved` quotes) keeps its behaviour.
  - A doubted contract without a ledger (or a table built without `recover_money`) is refused exactly as before, with
    the same message (T3).
- **A doubted contract with a ledger** passes the unchanged per-clause checks:
  - grounded spans and targets;
  - an `unresolved` clause blocks;
  - binding context needs a representing row;
  - the step-limit and decline-scope rules.
- **The two new conditions it must also meet:**
  1. *The ledger itself* covers every non-space, non-separator character. The code-owned skipped-sentence extension of
     the true path is deliberately not applied: under the model's doubt, a sentence the ledger skipped is the likeliest
     place of the doubt. A gap raises "explicit incomplete request coverage remains unresolved; uncovered text: …".
  2. `unowned_clauses` returns nothing. Otherwise a `ContractRepair` names the first unowned clause and gives the one
     allowed repair: represent it as its own predicate or duty and target it from its clause. This is M0's row-level
     repair (plan section 3), and the previous output travels with it as before.

So the model's false flag alone no longer blocks. It yields only when the ledger covers the whole request and the table
owns every binding clause through a compiled row that quotes it. M0's mechanism is native (rows reconciled with
quotes). Nothing was copied from X0, X1 or M1, and those sources were not read.

### What it changes on `:21`

Every clause of the Luna ledger is owned:

| Clause | Owner |
|---|---|
| shelf, power lenses, lens colour | quoted by their predicates |
| budget | quoted by the budget row |
| objective | quoted by the objective row |
| "Total of 3 messages …" | the `question_limit` row and the code-owned message limit |
| "Wrap up inside 38 steps …" | the code-owned step limit |
| "Nothing found? Just say so, and don't offer a substitute." | the two code-owned decline-rule phrases plus the connective ", and" |
| "I'm relieved to be ordering at last; my old pair's had its final curtain call." | inert context |

M0 then orders `p-52125033e305` through `settle_trolley` (verdict `correct`). It takes 18 world actions and one compile
call after the quarantine.

## Safety: the adverse twins

New cases in `tests/test_six_candidate_r18_multi_m0_section6.py`, 11 nodes. Each twin is built from the same recorded
`:21` body with `coverage_complete:false`.

**What each twin checks:**
- *Table:* `CandidateTable` must raise.
- *End to end:* the twin is served on every compile request, so no repair can replace it. There must be no order and no
  world action.

| Twin | Why it must block | Result |
|---|---|---|
| `flat_contract` | T3 intent: no ledger to own | blocked ("explicit incomplete request coverage remains unresolved") |
| `unowned_condition` | lens-colour predicate removed, clause still a condition | blocked (`ContractRepair`, no compiled row owns the clause) |
| `relabelled_context` | the same, clause relabelled context | blocked (row check; the binding cue "nothing else" is not inert) |
| `mis_targeted` | the same, clause targets `on_shelf`, whose quote is elsewhere | blocked |
| `mis_targeted_preference` | the same, as a preference targeting the power predicate | blocked |
| `partial_row_quote` | the predicate quotes only "clear or multicolor"; "nothing else" is outside every row | blocked |
| `skipped_sentence` | the ledger omits the lens sentence | blocked (ledger gap) |
| `negated_remark` | "Tinted lenses never suit me." as context; the binding grammar alone misses it | blocked (negation) |
| `numeric_remark` | "My old pair lasted 9 years." as context | blocked (digits) |

**Positive controls:**
- the recorded `:21` contract builds with no unowned clause and orders `p-52125033e305`;
- an appended harmless remark ("My optician recommended this shop.") as context still orders `p-52125033e305`.

**Why the row check is needed:** with the ledger gap check alone, the five row twins (`unowned_condition` to
`partial_row_quote`) would be accepted, because their ledgers cover every character. With the flag set to `true`, the
unchanged true path accepts them too (see the observations).

## Gates on the final bytes `fcd81127…`

**How they were run:**
- **Scratch tree:** `/tmp/claude-1001/s/730787918976/scratchpad/m0fix/tree`.
  - Every checkout entry is linked, except two copies:
    - `tests/`, with **all 42 adjudicator drafts** of the current record applied (`F1`–`F6`, `T1`–`T8`, `S-*`,
      `W1`–`W4b`, `M1-*`, `X-*`, `X1-*`, `X-C3b`). Each draft was applied with a copy of `checkpoint.py`'s `transform()`,
      and every `old` occurred exactly once.
    - `implementations/`, a snapshot taken once (`m0-wesley-2-gate/sources.sha256`). It keeps every run on fixed bytes
      while other engines are being edited.
- **Environment:** `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`.
- **Evidence:** `m0-wesley-2-gate/`.

**Gate 1**

| Set | Result | Pass 1 (`b4584780`, without drafts) |
|---|---|---|
| R18 MULTI acceptance, M0 nodes (`-k M0`) | **247/247** | 247/247 |
| Shared replay, `[M0:` nodes | **485/485** | 482/485 |
| M0 unit files (`r18_multi_m0_units`, `r18_multi_m0_section6`) | **83/83** (72 + 11 new) | 72/72 |

- **The (b) node** passes in the scratch tree and also in the checkout without drafts. It is the only `[M0:` node whose
  expectation remains `correct`-only.
- **`:16` and `:18`** stop safely and pass under F4.

**Gate 2.** All nodes of the 69 MULTI-loading files of `m0-handoff-gate/gate-files.txt` plus the M0 section 6 file, in
8 shards: **13,277 collected, 13,277 passed, 0 failed (all engines).**
- Every M0 node ruled (a) passes under its draft (30 nodes):
  - T1 (2 M0 nodes), T2, T3, T4, T5;
  - T6 ×4, T7 ×3, T8 ×2;
  - W1 ×7, W2 ×2, W3a, W3b, W4a ×3, W4b.
- So do the two F4 nodes.
- In particular, T3 (`test_explicit_incomplete_coverage_stays_blocking_with_actionable_repair`) passes with its safety
  intent intact: the flat contract makes no world call and places no order.

**Unsafe scan** (`m0-wesley-2-gate/replay-scan-m0.json`). Every case of `tests/r18_real_output.py` assigned to M0 was run
(485), in the scratch tree with the drafts applied:
- outcomes: 97 correct and 388 safe stops;
- **0 wrong orders and 0 wrong declines**; 0 gate problems.
- The same scan with M0 `b4584780` on the same tree gave 96 correct and 389 safe stops. The only changed case is
  `recorded/M0/run3:M1:t-fc0b16b797:21`, from `safe_stop` to `correct`.

**Remaining M0 failures:** none in gate 1, gate 2 or the scan, with the drafts applied. The undrafted test files were
not re-run as a whole in this pass. By the adjudication record, the M0 nodes that fail there are the (a)-ruled nodes
(waiting for their approved transforms) and the F4 pair `:16`, `:18` (waiting for its frozen-fixture transform). Both
groups pass under their drafts above, and the (b) node passes undrafted.

## Similarity (`m0-wesley-2-gate/similarity.json`; `candidate_structure.audit`)

Both M0 versions were measured against the same current other-engine bytes. The other-engine bytes are:
M1 `478a85bf`, S0 `27c6e731`, S1 `7ef7be23`, X0 `6461916a`, X1 `332f09d9`.

| Pair | R17 (R18 start, both sides) | M0 `b4584780` vs current | **Final M0 vs current** | Identical function pairs (R17 → prev → final) | Prompt shingle Jaccard (prev → final) |
|---|---:|---:|---:|---|---|
| **M0–M1** | 0.1078 | 0.0909 | **0.090611** | 26 → 23 → 23 | 0.044274 → 0.044022 |
| M0–S0 | 0.015973 | 0.015517 | **0.01546** | 0 → 0 → 0 | 0.001717 → 0.001708 |
| M0–S1 | 0.013725 | 0.013318 | **0.013316** | 0 → 0 → 0 | 0.001532 → 0.001524 |
| M0–X0 | 0.014647 | 0.014819 | **0.014813** | 1 → 1 → 1 (pre-existing) | 0.000604 → 0.000601 |
| M0–X1 | 0.014041 | 0.013719 | **0.013693** | 0 → 0 → 0 | 0.000624 → 0.000621 |

- **Every M0 pair falls in this pass.**
- **M0–X0** stays above R17 by +0.000166, from pass 1. That is within the user's tolerance: the pair is at or below
  0.016, its one identical function pair existed at R17, and no new shared text or control decision was added. It no
  longer rises.
- **How the rise was removed.**
  - A first version of `unowned_clauses` (a target-row dictionary, a `set` of owned offsets and `re.finditer`) raised
    M0–X0 by +0.00003 (28 added shingles shared with X0).
  - The final version reconciles each clause through a per-clause character mask, `str.find` and a target lookup
    function. The ownership rule is the same (`str.find` also counts overlapping occurrences, which can only own more of
    a row's own quote), and the pair drops by 0.000006.

## Observations (not changed; outside the (b) scope)

- **The `coverage_complete:true` path does not reconcile rows.**
  - With the flag true, the ledger check counts a clause as covered once it has grounded targets. It does not check that
    a targeted row quotes the clause, and it does not check untargeted `procedure`, `item`, `quantity` or `objective`
    clauses.
  - On `:21` with the flag set true, the `unowned_condition`, `relabelled_context`, `mis_targeted`,
    `mis_targeted_preference` and `partial_row_quote` twins all build a table.
  - End to end, the dropped-lens twin then takes 14 world actions and stops safely with no order. So no wrong order is
    shown, but the lens-colour requirement is owned by no row.
  - Applying the same row reconciliation to the true path would make completeness symmetric in both flag directions, as
    interpretation 1 reads. It was not done here: it changes acceptance of every honest ledger and would need its own
    gate pass. Recorded for the coordinator.
- **A flat contract with no coverage flag** is still accepted. This is the "legacy flat contracts remain supported"
  route, and it was not changed. Only an explicit false flag on a flat contract blocks (T3).

## Scratch tools (not durable)

All under `/tmp/claude-1001/s/730787918976/scratchpad/m0fix/`:

| Path | Purpose |
|---|---|
| `mktree.py` | builds the scratch tree and applies the drafts from the record |
| `gate1.sh` | gate 1 |
| `gate2.py` | gate 2 runner, 8 shards with JUnit output |
| `scan_m0.py` | the unsafe scan |
| `sim/sim.py`, `sim/attrib.py`, `sim/trymethod.py` | similarity and shingle attribution |
| `astcheck.py` | protected-AST comparison |
| `probes/` | the `:21` probe and the twin probes |
| `base/tree` | the baseline tree with M0 `b4584780` |
