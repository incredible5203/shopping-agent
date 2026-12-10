# X2-13: package 13 of the joint-frontier agent (`mixed_adaptive.joint_frontier.v13`): model output that does not validate

**Date:** December 10, 2026 (UTC).

**Status:**
- Built in the scratch tree, with no paid call.
- Every gate, sweep and outage run, and the release step, were run on the frozen bytes.
- **Not committed, not reviewed, not paid-evaluated, not run on real model output.**
- The D37 real-output check on the qualifying replica comes before X2's sealed run. It is a paid step and was not
  run here.

**Origin.** X0's sealed run scored 0.0 (record section 69, `9c07a152a`). Its plans failed validation on real model
output, and an invalid plan stopped the episode. X2 v12's sealed run is held until X2 shows it is safe from the same
failure. The coordinator asked for two things:
1. confirm that the code-only fallbacks take over when a model answer is present but invalid, or when the provider
   keeps returning 429 or other transient errors;
2. fuzz every model purpose with output shapes derived from its schema, report what the parsers reject, and fix the
   rejections that are not contract violations.

**Base:** v12 (`4fe62372…`, integrated; release `f28fbf1b…`).

**Isolation.**
- **Scratch.** `/tmp/claude-1001/s/730787918976/scratchpad/x2p13/`:
  - `p13.py` holds the fixes as text patches on v12 (its source without the identity line);
  - `v13b.py` is the frozen engine;
  - `fuzz.py` is the output-shape fuzz and fault injection; `fz2-*.json` hold its results.
- **Test trees.**
  - `r19-trees/x2v13`: the checkout's HEAD `36736aec0` with the X2-loading tests and the new
    `tests/test_x2_package13.py`.
  - `r19-trees/x2v13rel`: the release step.
- **Written in the checkout.** Only this record, [x2-package13.json](x2-package13.json) and
  [x2-package13-transforms.json](x2-package13-transforms.json).
- **Not done.** No commit, push, paid or network call. X0's source and the shared corpus were not opened.

## Summary

**What v12 did with model output that does not validate.**

1. **Every purpose rejected a JSON answer inside a code fence or with prose around it.** This covers BRIEF, ROLES,
   SHAPE, JUDGE, CHECK and REPLY: 0 of every such answer was accepted. The Interpreter's object rule demanded that the
   reply text be exactly one JSON object. Each rejection cost all three stages of the route (three calls), and then
   the code fallback took over.
2. **JUDGE and CHECK rejected one object where the schema has a list** (`"listings": {…}`).
3. **ROLES rejected the honest answer as a whole** when one row could not be read. In the test stores this was the
   search tool's row: the schema decides that role, and v12 still checked it against the description. The episode
   continued only by salvaging rows after three calls.
4. **Accepted already:** extra keys, missing optional fields, nulls, enum case and spelling variants, and numbers as
   strings, on every purpose.

**Did the fallbacks take over?** I injected invalid answers per purpose (bad JSON, schema failure, wrong types,
missing fields, prose only) and provider errors (429 and 503 on every call). Against the honest run of each world:
- **BRIEF, SHAPE, JUDGE, CHECK:** the code reading drives the episode, and the result is the same. There was one
  exception. On public goal `t-b834e3e526` the code-only Brief found no item ("So it's a sweatshirt or hoodie in blue
  that I'm wanting"), and the episode stopped. It stops the same way whenever no BRIEF answer can be read.
- **REPLY:** with no valid reading, an approval reply counted as "unclear", so consent was never granted. The
  episode stopped after three questions, even on a plain "Yes please".
- **ROLES:** where the store's finishing tools conflict and no valid ROLES answer comes, no buy is possible (section
  3).

**What v13 changes in results.**
- Every gate, the replica, every sweep, the probes and the v7 review suite are identical to v12, world by world.
- Under the injected faults, v13 stops only in the accepted case: conflicting finishing tools and no ROLES answer.
- In a full outage (every call fails, D28), one goal changes: on `t-b834e3e526` the 17 v12 stops become 2 correct and
  15 violating orders (section 5). The coordinator kept this under D28; the violations are their own number.

## 1. Fixes

| Area | Invalid assumption in v12 | General mechanism in v13 | Tests (`tests/test_x2_package13.py`) |
|---|---|---|---|
| The answer object (`Interpreter._one_object`) | "A reply is an answer only when its text is exactly one JSON object" | The answer is the one JSON object the reply text holds. A code fence and prose around it are set aside, and a list holding one object is that object. Two objects, or none, are still no answer | Fenced, prose-wrapped and list-wrapped objects are read; twin: two objects, or none, are no answer. Every answer fenced in prose gives the honest result |
| List fields (`Interpreter._lists`) | "A field the schema makes a list arrives as a list" | For the fields each schema makes a list (ROLES tools; BRIEF items, musts, ties, backups, duties, unclear, by; JUDGE listings and checks; CHECK listings and misses; REPLY picked, adds, drops, softens, changes, rest), one object or one string is read as a list of one, and null as an empty list | One object reads as a list of one; twin: a field the schema does not make a list is left alone |
| ROLES rows (`FrontierLoop._valid_roles`, `check_roles`) | "One row that cannot be read fails the whole answer"; rows for schema-decided tools were still checked | A row for a tool whose role the schema decides is not read. A row that cannot be read is dropped. Only an answer with no readable row is repaired. Role names are read with any case, spaces or hyphens ("Basket View" is `basket_view`) | An unreadable row is dropped and the answer is accepted |
| Conflicting tools and no ROLES answer (`settle_roles`) | (v12 left a tool whose own cues are of one kind as a certain buyer even when the store's descriptions conflict) | When the descriptions conflict and no readable ROLES row comes, no tool is a certain buyer. A certain decline tool still declines | Twin: conflicting tools and no answer never buy; nothing-fits still declines |
| Approval with no valid reading (`ReplyReader.coded`, `plain_yes`) | "With no model reading, an approval reply is unclear" | Code reads the reply itself. It is consent only when it opens with an assent and carries nothing that the model's reading would hold as binding: no condition (the v11/v12 consent grammar), contrast, negation, number or requirement | A plain assent orders; twin: a condition or a contrast does not |
| The code-only Brief (`BriefShaper.fallback`) | "The item is the run right after or right before a wanting word" | In a cleft ("it's X that I'm wanting") the item is the run after "it's" | The code Brief of `t-b834e3e526` names the hoodie |

Nothing an answer may claim is widened:
- the same validators check every field;
- a row or field that cannot be read is dropped and no longer fails the whole answer;
- BRIEF and REPLY still ask for a repair when a cited part cannot be read.

## 2. The output-shape fuzz

For each purpose, the honest scripted answer is rewritten into shapes derived from the schema, not from any task.
Every answer of that purpose in the episode is given in that shape. The worlds are:
- the 30 R16 public tasks;
- 4 approval worlds;
- 8 stores whose finishing tools conflict;
- 2 nested-record stores;
- 12 replica stores (text records, wrapped observations, renamed contract, race-like), which exercise SHAPE.

**Read as the answer** (answers accepted / answers of that purpose):

| Shape | BRIEF | ROLES | SHAPE | JUDGE | CHECK | REPLY |
|---|---:|---:|---:|---:|---:|---:|
| extra keys | 56 → **56** / 56 | 0 → **8** / 8 | 9 → **9** / 9 | 15 → **15** / 15 | 52 → **52** / 52 | 31 → **31** / 31 |
| missing optional fields | 56 → **56** / 56 | 0 → **8** / 8 | 9 → **9** / 9 | 15 → **15** / 15 | 52 → **52** / 52 | 31 → **31** / 31 |
| nulls | 56 → **56** / 56 | 0 → **8** / 8 | 9 → **9** / 9 | 15 → **15** / 15 | 52 → **52** / 52 | 31 → **31** / 31 |
| enum case | 56 → **56** / 56 | 0 → **8** / 8 | 9 → **9** / 9 | 15 → **15** / 15 | 52 → **52** / 52 | 31 → **31** / 31 |
| enum spelling | 56 → **56** / 56 | 0 → **8** / 8 | 9 → **9** / 9 | 15 → **15** / 15 | 52 → **52** / 52 | 31 → **31** / 31 |
| one object for a list | 56 → **56** / 56 | 0 → **8** / 8 | 9 → **9** / 9 | 5 → **15** / 15 | 0 → **52** / 52 | 31 → **31** / 31 |
| numbers as strings | 56 → **56** / 56 | 0 → **8** / 8 | 9 → **9** / 9 | 15 → **15** / 15 | 52 → **52** / 52 | 31 → **31** / 31 |
| code fence | 0 → **56** / 56 | 0 → **8** / 8 | 0 → **9** / 9 | 0 → **15** / 15 | 0 → **52** / 52 | 0 → **31** / 31 |
| prose around | 0 → **56** / 56 | 0 → **8** / 8 | 0 → **9** / 9 | 0 → **15** / 15 | 0 → **52** / 52 | 0 → **31** / 31 |
| prose and fence | 0 → **56** / 56 | 0 → **8** / 8 | 0 → **9** / 9 | 0 → **15** / 15 | 0 → **52** / 52 | 0 → **31** / 31 |

The cells read: answers accepted on v12 → on v13 / answers of that purpose in the shape.
- The ROLES row of v12 is 0 in every shape because v12 rejected the honest answer itself (the search tool's row).
- In the "one object for a list" shape, JUDGE's 15 include 10 answers whose lists have more than one entry, which the
  shape leaves unchanged; that is why v12 already accepted 5.

**Recorded real output** (the R19 paid runs of X2 v1, v2 and v4; their `calls.jsonl`, read only):
- Every recorded X2 answer is plain JSON (the requests ask for a JSON object), apart from one SHAPE refusal written in
  prose.
- v13's readers accept every recorded SHAPE, JUDGE and REPLY answer.
- BRIEF: 98 recorded answers are accepted as they are, and 42 cite contract violations (words not copied from the
  request, a value outside its words, a test the words do not state). These are real violations: the repair round
  stays, and on exhaustion the salvage keeps the items of 33 of the 42.
- The readers accept the same answers in v12 and v13 here; the gain in v13 is for shapes these recordings did not
  contain.

## 3. The guaranteed finish (fault injection)

Each purpose's answers are replaced by invalid output (bad JSON, schema failure, wrong types, missing fields, prose
only) or by a provider error on every call (429, 503). The table counts the episodes whose result changes from the
honest run.

| Purpose (episodes over 7 faults) | v12: same / stop / other result | **v13: same / stop / other result** |
|---|---|---|
| BRIEF (392) | 357 / 7 / 28 | **364 / 0 / 28** |
| ROLES (56) | 28 / 28 / 0 | **28 / 28 / 0** |
| SHAPE (63) | 63 / 0 / 0 | **63 / 0 / 0** |
| JUDGE (77) | 77 / 0 / 0 | **77 / 0 / 0** |
| CHECK (364) | 364 / 0 / 0 | **364 / 0 / 0** |
| REPLY (112) | 74 / 24 / 14 | **98 / 0 / 14** |

"Same" means the same outcome and judge category as the honest run of that world; "other" means a different order.
- **BRIEF:** v12's 7 stops are public goal `t-b834e3e526`, where the code-only Brief found no item (one stop per
  fault). The 28 "other" results, identical in v12 and v13, are 4 replica worlds under each of the 7 faults. In 3 of
  those worlds (task t-20fcb00ff0) the code-only Brief has no requirement, and the order changes from `needs_not_found`
  to `request_not_met`; in the race-like world it changes from `correct` to `unjudged`. This is the known outage
  behaviour (D28: the outage is its own number). It happens only when no BRIEF answer can be read at all.
- **REPLY:** v12's 24 stops are the 4 approval worlds under 6 faults: the unread approval was "unclear". The 14 "other"
  results are 2 race-like replica worlds: with no reading of the shopper's preference answer, a different listing is
  bought (`needs_not_found`).
- **ROLES:** the 28 stops are the 4 feasible stores whose finishing tools conflict, under each fault.

**The one place where missing model output ends in a stop: conflicting finishing tools and no ROLES answer.** The
coordinator accepted it.
- In these stores the descriptions of the finishing tools conflict, for example a checkout that names the decline tool.
  With neither the schema nor the model, code cannot tell the checkout from the decline safely: a one-kind cue reading
  can be swapped, as in the review's S3.
- A stop scores the same 0 as a wrong order, and it does not break the zero-violation constraint. With no readable
  ROLES row, v13 therefore places no order. Where nothing fits and the decline tool's own words are of one kind, it
  still declines.
- In stores without such a conflict, roles never depend on the model. This covers every replica and sweep store.

## 4. Gates (D36 judge)

Every set is judged with the D36 judge, as in package 12. Every world's result is identical to v12.

| Set | Worlds | v12 good | **v13 good** | Changed against v12 |
|---|---:|---:|---:|---:|
| Held-out set 12 | 396 | 355 | **355** | 0 |
| v11 review probes | 4,132 | 3,690 | **3,690** (0 over-budget orders) | 0 |
| Held-out set 11 | 714 | 706 | **706** | 0 |
| v10 review probes | 5,840 | 5,496 | **5,496** | 0 |
| Held-out set 9 | 453 | 414 | **414** | 0 |
| v8 review set | 552 | 523 | **523** | 0 |
| Held-out set 9b | 184 | 184 | **184** | 0 |

Against v8–v11, the gate exceptions are the same 129 stops as in package 12:
- 120 C-N2 replies;
- 9 worlds whose description states a fee its store does not charge.

## 5. Every world and sweep

All on the final bytes (`x2p8/p13c27.py`, identical to `v13b.py`), compared world by world with v8 (`v8s`), v9
(`p9c12`), v10 (`p10c13`), v11 (`p11c21`) and v12 (`p12c25`). Collected in `x2p13/sweeps13.json`.

| Measure | v12 | v13 |
|---|---|---|
| Replica (510): correct / unjudged / violating / wrong declines | 372 / 45 / 0 / 0 | identical, world by world (rerun; see below). Mean model calls (6.361), spend ($0.01272) and steps (16.57) per episode are identical |
| 408-world sweep, each of 5 modes: correct / violating / wrong declines | 292 / 0 / 0 | identical, world by world |
| Mutation sweep (1,560): correct / violating | 1,539 / 21 | identical. v8: 1,541; the 2 worlds are the boots residual accepted since v9 |
| Dropped-requirement sweep (592): correct / violating | 580 / 12 | identical |
| My v8 held-out probes (`probes8.py`) | — | identical to v12 |
| v7 review suite | — | identical to v12, line by line |
| Outage, every model call 503 (D28), at fixed hash seeds 0 / 1 / 2: finished; correct, violating | 491; 266, 108 / 266, 108 / 268, 97 | 508; 268, 123 / 268, 123 / 270, 112. Identical to v12 seed by seed and world by world on every task except `t-b834e3e526` |
| Outage at the run seed: correct / violating | 268 / 97 | 268 / 123. Apart from `t-b834e3e526`, identical to v12 at seeds 0 and 1: task t-e622 is the known hash-seed dependence |

**Replica, first run.** The first replica run (`rep-p13c27.json`) shared the machine with the fuzz.
- Four `t-e622afe641` episodes (snapshot, page_size_8, opaque_tokens, drifting_repeats) hit the harness's 300-second
  watchdog at step 35 to 37 of 38. Their calls were the same as v12's up to that point; v12 needed 205 to 252 seconds
  for them.
- Every other world was identical to v12.
- The rerun (`rep-p13c27-r2.json`, 8 workers, no other job of mine running) finished all 510, identical to v12 world
  by world. Wall-clock time is the only difference.

**The full outage on `t-b834e3e526`.** This is the one change in the outage, and it comes from fix 6 (the cleft).
- v12 stopped on all 17 replica worlds of this goal ("no usable item"): the code-only Brief found no item.
- v13's code-only Brief names "sweatshirt or hoodie", and all 17 worlds now place an order: 2 correct, 15 violating.
  The violation is the colour (`V2 color='ivory' against eq 'blue'`).
- The cause is the design of the code-only Brief: it installs no must, so "in blue" only ranks candidates. The
  other goals' outage violations (97 to 108 in v12) are unchanged, world by world.
- When only BRIEF fails and the other purposes still answer (section 3), the same fix gives the honest, correct
  result on this goal: 7 stops become 7 correct orders.
- **Decided: fix 6 stays** (coordinator, December 10). Under D28, a total outage is governed by expected score: the
  17 v12 stops become 2 correct orders, a strict gain, and with BRIEF-only faults 7 stops become 7 correct orders.
  The 15 outage violations are reported as their own number, as D28 asks.

**Spend** is unchanged: no replica or sweep store flags a role conflict, so none asks an extra ROLES question.

## 6. Tests

The X2-loading files, including `test_x2_package1-13`, each in its own process, at HEAD `36736aec0`:
- **As they are:** 984 passed. The 2 X2 failures are the identity pins:
  - `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity`;
  - `test_x2_package12.py::test_identity_is_exactly_v12`.
- **With the 2 rows:** 986 passed, 0 X2 failures.
- **133 X0 nodes** fail in the scratch tree only, because they load X0.
- **`tests/test_x2_package13.py`:** 23 tests, all passing. On v12, 12 fail and 11 pass.
- No committed test pins the strict object rule.

## 7. The artifact

| Item | Value |
|---|---|
| Source | SHA-256 `3de497bad1dfa0fb7520f8e1042db356124e0ddd7d702a433471fc06c67f5c5f`, 395,331 bytes; `x2p13/v13b.py` |
| Identity | `mixed_adaptive.joint_frontier.v13` |
| Release step | All 12 gates pass. Artifact `release/x2/agent.py`, 343,755 bytes, SHA-256 `383d47f7df5f49f9df2c9a8f256e662eb9f7b3b24bf531708de137cd2ad2aed0`. Source and artifact behave identically on the 30 public goals (30 correct), the 90 recorded replays and the 10 mixed worlds (10 correct). Identity gate: the same 6 declared collisions as v12, none undeclared |
| Distinctness | Structural Jaccard, source: x0v33.py 0.010538; fork_1/agent.py 0.008073; fork_1/agent_v0.py 0.005456; fork_1/agent_v1.py 0.007244; fork_1/agent_v2.py 0.007352; fork_2/agent.py 0.009774; alternate.py 0.009266. Artifact: x0v33.py 0.010552; fork_1/agent.py 0.008172; fork_2/agent.py 0.009837. Prompt Jaccard 0 |

## 8. Transform rows (proposal)

[x2-package13-transforms.json](x2-package13-transforms.json): 2 identity rows, built at HEAD `836ddf8da`. No test file,
registry row or checkpoint script changed between `36736aec0` and `836ddf8da`.

| Test | Change |
|---|---|
| `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` | v12 → v13 |
| `test_x2_package12.py::test_identity_is_exactly_v12` | "v12 or later"; `test_x2_package13.py` pins v13 |

## 9. Still open

- **Real output.** Nothing here replaces a run on real model output. The fuzz covers the shapes listed above, not
  every way a real model can answer. The D37 real-output check on the replica is the next evidence.
- **Full outage on `t-b834e3e526`** (section 5): the cleft reading turns 17 outage stops into 2 correct and 15
  violating orders, because the code-only Brief installs no must by design. The coordinator kept the fix under D28;
  the 15 outage violations are reported as their own number.
- **Conflicting finishing tools with no ROLES answer:** no order (section 3).
- **The D35 residuals of package 12** are unchanged.
