# X2-10: package 10 of the joint-frontier agent (`mixed_adaptive.joint_frontier.v10`), from v9's shared-corpus run

**Date:** December 10, 2026 (UTC). **Status:** built in the scratch tree; a second held-out set of my own was frozen
before any change; every world, sweep and reviewer probe was run on the frozen bytes; release step and gates run. **Not
committed, not reviewed, not paid-evaluated.** Built by Wesley's X2 builder session for the coordinator, from the
coordinator's axis-level report of v9 on the shared held-out corpus (D31): 4 worlds lost against v8, 2 in tool
descriptions that name other tools (N2's area) and 2 in consent replies (N10's area). Base: v9 as integrated
(`c48329754`, SHA-256 `89af7f07…`).

**Isolation.**
- **Scratch.** `/tmp/claude-1001/s/730787918976/scratchpad/x2p10/`:
  - `p10.py` holds the two fixes as text patches on v9 (its source without the identity line);
  - `v10.py` is the frozen engine;
  - `heldout9b/` is the new held-out set.
- **Test trees.** `r19-trees/x2v10` is the checkout's HEAD with the X2-loading tests; `r19-trees/x2v10r` is the same tree
  with the package-10 rows applied.
- **Written in the checkout.** Only this record, [x2-package10.json](x2-package10.json) and
  [x2-package10-transforms.json](x2-package10-transforms.json).
- **Not done.** No commit, push, paid or network call. X0's source and the shared corpus
  (`/work/_tensor/oro/heldout-corpus/`) were not opened. I received axis-level counts only.
- **Deferred, as instructed.** The corpus's 303 wrong orders go to the next package, after the verification review.

**Summary (frozen v10).**
- **The two features, held out.** My new set of 184 worlds has 158 protected worlds (good under v7 or v8). v9 lost 29
  of them; v10 loses none, and all 184 are good.
- **Gate on the earlier sets: passes.**
  - My first set (453): 418 good, 0 of 384 protected lost.
  - The v8 review's probes (552): 518 good, 0 of 478 lost, apart from the 5 accepted TV/boots residual worlds.
  - The v7 review's suite: identical to v9, line for line.
- **Every world and sweep is identical to v9:**
  - replica 372, the same set;
  - 408-world sweep, the same set per mode;
  - mutation sweep 1,539;
  - dropped-requirement sweep 580/12;
  - my v8 held-out probes;
  - outage at the run seed: 266 correct, 108 violating.
- **Tests.** With the 2 identity rows applied, 894 passed with no X2 failure. As committed, 892 passed; the 2 X2
  failures are the identity pins.
- **Identity** advances to v10: the bytes changed in the two mechanisms only.

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py`, SHA-256 `cd0562afaa59427a582c358f36fedd0c7429fb665d924b6e08ea007277872dee`, 371,443 bytes; `x2p10/v10.py` |
| Identity | `mixed_adaptive.joint_frontier.v10` |
| Previous | v9 `89af7f07…` (integrated at `c48329754`, release `d081ca11b`) |
| Release step | All 12 gates pass. Artifact `release/x2/agent.py`, 325,535 bytes, SHA-256 `96acab1d7ff42b31d845a51a2d16b86ecc5fb80d8c84cac6785935db878028c8`. Source and artifact behave identically on the 30 public goals (30 correct), the 90 recorded replays and the 10 mixed worlds (10 correct). Identity gate: 6 declared collisions, as in v9, none undeclared. An intermediate build added an occurrence of the declared word "free" and was changed |
| Distinctness | Structural Jaccard, source: x0v33.py 0.010498; fork_1/agent.py 0.007980; fork_1/agent_v0.py 0.005618; fork_1/agent_v1.py 0.007347; fork_1/agent_v2.py 0.007416; fork_2/agent.py 0.009454; alternate.py 0.009083. Artifact: x0v33.py 0.010541; fork_1/agent.py 0.008073; fork_2/agent.py 0.009533. Prompt Jaccard 0; no new identical function; no shared string of 60+ characters |
| New test file | `tests/test_x2_package10.py`: 21 tests, the two mechanisms with twins. All pass. 11 of them fail on v9; the twins pass on both |
| Transform proposal | [x2-package10-transforms.json](x2-package10-transforms.json): 2 identity rows (section 7) |

## 2. A second held-out set, frozen before any change

`heldout9b/` was frozen at 04:50 UTC, before the first change was measured. Its files are read-only.
- `worlds.py`: `5a4cd515f7108caa95069a8bc5b596342e8b990cd0afb6804b3f23c4259da916`
- `run.py`: `97efc35a9947dadee914f9791c1315ce24ad4e17d921920acd0dfd1f1ef9d4a8`
- `MANIFEST.json`: `755ff349f15a718a1b79075d78709271b8097ff9c83dae822360ed3b67deb061`
- World ids: 184; ids SHA-256 `2c17482171694f3150845028673e895301238e6e9b853eb1a9a3ea856e02aa99`.
- It uses the frozen helpers of `x2p9/heldout9/worlds.py` (`914eee6d…`).

The wordings are my own, and none repeats my first set or either review's probes.

| Family | What it varies | Worlds | v7 | v8 | v9 | v10 |
|---|---|---:|---:|---:|---:|---:|
| T | Tool descriptions naming other tools: another tool as subject, predicate nominal, means (via, through), possessive, quoted, in a list or parenthesis, after "than" or "before", several tools in one sentence, camelCase names, a cart view naming the buying tool (14 wordings, 4 tasks, feasible and nothing-fits) | 112 | 56 | 96 | 88 | 112 |
| K | Consent replies: 12 conditional (conditions after or before the assent, on state, price, delivery or the shopper's act, "on one condition") and 12 plain (readiness, urgency, deference, politeness, "no conditions"), 3 tasks | 72 | 42 | 51 | 51 | 72 |
| **Total** | | **184** | **98** | **147** | **139** | **184** |

Where v9 fell below v8 on this set:
- **Tool descriptions:**
  - a parenthesis naming the other finishing tool as a predicate ("… (the other finishing tool is {decline}, for an
    end with no order)");
  - a quoted directive with a fronted purpose phrase ("For an end with no order, use "{decline}"");
  - a parenthesis with the buying tool as subject ("({checkout} buys, this one does not)").
- **Consent:** "whenever suits you", "as soon as it suits you" and "whenever is convenient" were read as conditions.

These match the corpus's two feature areas.

## 3. Root causes and mechanisms

| Area | Invalid assumption in v9 | General mechanism in v10 | Tests (`tests/test_x2_package10.py`) |
|---|---|---|---|
| N2b: tool descriptions that name other tools (`n2b`) | "A name that is not the object of a directive verb leaves the clause describing this tool." v9 kept a clause whose subject is another tool ("{decline} ends the session…"), whose predicate nominal is another tool ("the other finishing tool is {decline}"), or whose means is another tool ("handled via {decline}"). It also kept the prepositional adverbial in front of a directive ("For an end with no order, use …"). The other tool's polarity cues then counted for this tool | The name's place in its clause decides whom the clause describes. A **subject** (first in the clause, or after which, that, while, before, until, if, …), a **predicate nominal** after a copula, or a **means** (via, through, by, with): the clause describes the named tool, and the clause from the name on is left out. A **directive's object** (call, use, see, try, …): the directive's segment is left out. In each of these cases, the adverbial segments that lead into or trail the dropped clause (starting with a preposition or subordinator) go with it. A **contrast** (instead of, rather than, unlike, than): the clause stays with this tool, without the name. A name after a **determiner** is a common noun. Possessives and quotes are read as the bare name; colons separate clauses | A clause about another tool is left out (predicate in a parenthesis, quoted directive with a fronted purpose, subject, passive means); twins: a contrast stays with this tool. A parenthesis with the buying tool as subject, in feasible and nothing-fits worlds |
| N10b: consent replies (`n10b`) | "A subordinate clause is no condition only when its subject is the addressee followed by a judgement verb"; "any negation in the reply qualifies it." v9 read "whenever suits you", "as soon as it suits you" and "whenever is convenient" as conditions, because their subject is not "you". It read "no conditions" and "no problem" as qualifications | A condition is a subordinate clause (if, unless, provided, as long as, given that, once, when, whenever, after, …) that restricts the order, or a stated condition ("on one condition"). A clause is no condition when all its content words are the addressee's readiness, ability or judgement ("when you're ready", "if you can", "whenever suits you", "as soon as possible", "if that's okay"), or when its subject is the addressee and its verb a judgement ("if you think it fits"). A clause with any other content is a condition: on the order's state, the price, delivery, or anyone's act ("once you've confirmed it's in stock", "as long as I can return it"). A negation of a politeness noun ("no problem", "no conditions") qualifies nothing; a negated property still does | Readiness, deference and politeness replies are plain; twins: clauses that restrict the order are conditions. "Yes, no problem, whenever suits you." orders; twin: "Yes, but not the red one." does not |

## 4. The no-regression gate

| Set | Worlds | v7 good | v8 good | v9 good | v10 good | Protected | Lost by v10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| New held-out set (`heldout9b/`) | 184 | 98 | 147 | 139 | 184 | 158 | 0 (v9 lost 29) |
| First held-out set (`x2p9/heldout9/`) | 453 | 288 | 289 | 418 | 418 | 384 | 0 |
| v8 review `new/` probes | 552 | 331 | 319 | 518 | 518 | 478 | 0 (+5 accepted residual, as in v9) |
| v7 review suite (`revsuite.sh`) | 46 lines | — | — | — | identical to v9 | every line | 0 |

The worlds of the earlier sets are good or not exactly as under v9.

## 5. Every world and sweep

| Measure | v9 | v10 |
|---|---|---|
| Replica (510): correct / unjudged / violating / wrong declines | 372 / 45 / 0 / 0 | identical (same per-world results) |
| 408-world sweep, per mode: correct / wrong declines / wrong orders / safe stops | 292 / 0 / 56 / 54 | identical |
| Mutation sweep (1,560): correct / violating | 1,539 / 21 | identical |
| Dropped-requirement sweep (592): correct / violating | 580 / 12 | identical |
| My v8 held-out probes (`probes8.py`) | — | identical |
| Fault injection, every model call 503 (D28), run seed: correct / violating | 266 / 108 | 266 / 108 |
| Fault injection at fixed hash seeds 0 / 1 / 2: correct, violating | 266, 108 / 266, 108 / 268, 97 | 266, 108 / 266, 108 / 268, 97 (identical to v9, seed by seed) |

Spend is unchanged from v9: the share is $0.03774, and the projected key total is about $0.24 per 30 tasks.

## 6. Tests

**The X2-loading files** (`test_x2_package1-10`, model contract, adversarial, world variants, the R19 mixed,
output-gate and actor files, the replica), each in its own process, at HEAD `a55f3c5ba`:
- **As they are:** 892 passed. The 2 X2 failures are the two identity pins:
  - `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity`;
  - `test_x2_package9.py::test_identity_is_exactly_v9`.
- **With the 2 package-10 rows:** 894 passed, 0 X2 failures.
- **133 X0 nodes** fail in the scratch tree only, because they load X0.
- **`tests/test_x2_package10.py`:** 21 tests, all passing.

## 7. Transform rows (proposal)

[x2-package10-transforms.json](x2-package10-transforms.json): 2 rows, built at HEAD `a55f3c5ba`. Each path's own
checkpoint witness replays the committed rows to HEAD. `engine_verified` names the frozen bytes.

| Test | Change |
|---|---|
| `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` | v9 → v10 (identity) |
| `test_x2_package9.py::test_identity_is_exactly_v9` | "v9 or later"; `test_x2_package10.py` pins v10 |

## 8. Open after this package

- **The corpus's wrong orders** (303 across the axes): deferred to the next package, after the verification review, as
  instructed.
- **The outage hash-seed dependence** found in package 9 is unchanged (t-e622).
- **Still standing from package 9:**
  - the TV/boots residual;
  - N12 with summaries that state nothing;
  - N8 kept as in v8.
- **The shared corpus.** I did not run it; the coordinator reruns it on v10.
