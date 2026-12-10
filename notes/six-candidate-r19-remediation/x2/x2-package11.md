# X2-11: package 11 of the joint-frontier agent (`mixed_adaptive.joint_frontier.v11`), from the v10 verification review and D36

**Date:** December 10, 2026 (UTC).

**Status:**
- Built in the scratch tree.
- A third held-out set of my own was frozen before any change.
- Every world, sweep and reviewer probe was run on the frozen bytes; the release step and gates were run.
- **Not committed, not reviewed, not paid-evaluated.**

**Origin.** Built by Wesley's X2 builder session for the coordinator, from:
- the root causes in the v10 verification review ([x2-package10-review.md](x2-package10-review.md), committed at
  `4241f743b`): P1, P2, P3, C1/C2, V-N7 and O1 fixed; V-N3 and V-N9 reported;
- decision D36 (user; record section 62), which amends D27. It arrived before v11 was frozen, so it is in v11.
- D35 (recorded at `35ee6edd3`) governs what stays open (section 8).

**Base:** v10 (`cd0562af…`).

**Isolation.**
- **Scratch.** `/tmp/claude-1001/s/730787918976/scratchpad/x2p11/`:
  - `p11.py` holds the fixes as text patches on v10 (its source without the identity line);
  - `v11h.py` is the frozen engine;
  - `heldout11/` is the new held-out set;
  - `revgate10.py` runs the reviewer's v10 probes world by world (its builders and judges unchanged);
  - `h36/` is a scratch copy of the R17 harness that judges with D36 (section 5). It is not proposed for the
    checkout.
- **Test trees.**
  - `r19-trees/x2v11`: the checkout's HEAD `8b709f608` with the X2-loading tests and the new
    `tests/test_x2_package11.py`. Later commits up to the time of writing change only `forks/fork_2/`.
  - `r19-trees/x2v11rel`: the release step.
- **Written in the checkout.** Only this record, [x2-package11.json](x2-package11.json) and
  [x2-package11-transforms.json](x2-package11-transforms.json).
- **Not done.**
  - No commit, push, paid or network call.
  - X0's source and the shared corpus (`/work/_tensor/oro/heldout-corpus/`) were not opened. The distinctness
    measure reads the same X0 reference copy as in package 10, by script.
  - `tests/r17_live_worlds.py` is not changed (coordinator's decision): D36 is expressed in X2's own tests.

**Summary (frozen v11).**

**The review's own 2,848 held-out cross-reference worlds:**

| Engine | Feasible correct (of 1,424) | Nothing-fits correct (of 1,424) |
|---|---:|---:|
| v8 | 1,380 | 980 |
| v10 | 456 | 516 |
| **v11** | **1,396** | **1,348** |

- No world that v8 gets right is lost.
- Requirement-violating orders in nothing-fits worlds: 64, the same as v8. All of them are the review's R1 store (no
  detail tool), which it rejected as a defect.

**Gate under the current contract (D36): passes.** No world that v7, v8, v9 or v10 got right is lost on:
- my three held-out sets;
- the v8 review set (the 5 accepted TV/boots worlds, as before);
- the reviewer's v10 probes, run world by world (5,840 worlds, the review's 2,848 included);
- the v7 suite;
- the replica and every sweep, which are per world identical to v10. Two mutation worlds are lost against v8; they
  are the accepted boots residual, lost since v9.

**Under the committed harness**, which still encodes D27 for the two USD variants: the only additional misses are 72
worlds whose expected outcome D36 changes. All of them are decimal USD with no basis sentence, and v11 orders correctly
or declines correctly in each (section 4).

**New held-out set (714 worlds), judged with D36:**

| v8 | v9 | v10 | **v11** |
|---:|---:|---:|---:|
| 530 | 446 | 416 | **708** |

- Every v11 miss there is a stop.
- v11 adds no wrong finish. Every requirement-violating order or wrong decline it makes in any set, v10 or v8 makes
  in the same world. The only ones v10 does not make are 60 worlds of the review's R1 store (`thin_qd_*`): there v8
  orders as well, and v10 stopped only because it misread the buy tool.

**Every reviewer probe area improves or holds:**
- Plain consents: 132 of 144 per protocol (v8 64, v10 72). Conditional replies: still 96 of 96.
- Fee and threshold sentences: no more over-budget orders (V-N7).
- The fee-only nothing-fits worlds decline (O1).

**Tests.**
- With the 5 proposed rows: 941 passed, 0 X2 failures.
- As committed: 931 passed and 10 X2 failures. They are the 2 identity pins and 8 nodes whose expectation D36
  changes.

**Identity** advances to v11.

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py`, SHA-256 `c59c8267ee05119f12ec407f82e88f85f6dcd1da310a19035e27d006d9e49a82`, 383,153 bytes; `x2p11/v11h.py` |
| Identity | `mixed_adaptive.joint_frontier.v11` |
| Previous | v10 `cd0562af…` (release artifact `96acab1d…`) |
| Release step | All 12 gates pass. Artifact `release/x2/agent.py`, 334,318 bytes, SHA-256 `b6cfde3506866aff4964848fc6471f78636eda7cc848c4924fef29a4c22845dd`. Source and artifact behave identically on the 30 public goals (30 correct), the 90 recorded replays and the 10 mixed worlds (10 correct). Identity gate: 6 declared collisions as in v10 ("free" 3, "single" 2, "mixed" 1), none undeclared. An intermediate build named a local variable with the declared word "free"; it was renamed (`loose`) and everything was rerun on the renamed bytes |
| Distinctness | Structural Jaccard, source: x0v33.py 0.010516; fork_1/agent.py 0.007887; fork_1/agent_v0.py 0.005630; fork_1/agent_v1.py 0.007229; fork_1/agent_v2.py 0.007329; fork_2/agent.py 0.009666; alternate.py 0.009291. Artifact: x0v33.py 0.010554; fork_1/agent.py 0.007988; fork_2/agent.py 0.009743. Prompt Jaccard 0; no new identical function; no shared string of 60+ characters |
| New test file | `tests/test_x2_package11.py` in `r19-trees/x2v11` (SHA-256 `05f91fe1…`): 47 tests, each mechanism with its twin. All pass. 31 of them fail on v10; the other 16 (twins) pass on both |
| Transform proposal | [x2-package11-transforms.json](x2-package11-transforms.json): 5 rows (section 9) |

## 2. A third held-out set, frozen before any change

`heldout11/` was frozen at 07:53:27 UTC, before the first change was written. Its files are read-only.

| File | SHA-256 |
|---|---|
| `worlds.py` | `474f17f8ce57300e428895ce08c6d7f48474a3cea174abde7f052f4acc5958b8` |
| `run.py` | `f2ffaf5fb9f6ca8230aa0b7d1e6137750e64c9d1abaf76cd75efe159384f461b` |
| `MANIFEST.json` | `0f9d31de6de35b1ecebdaeb5ea79c323c43a3980ed9bf727b0de7cfc23ae776e` |
| World ids (714) | `3bd755769b73160e69e430895f86fc460b7b84400bff60dee23a6be6ef0b27cd` |
| Helpers it uses: `x2p9/heldout9/worlds.py` (frozen) | `914eee6dcd3525b857ad0f7614eb8a9f70e9ef482a857947c08e7c6f0a8dd114` |

The wordings are my own. None repeats my earlier sets or the reviews' probes.

Good worlds per engine: under the committed harness first, then under the D36 judge where it differs (only family M
differs).

| Family | What it varies | Worlds | v8 | v9 | v10 | v11 |
|---|---|---:|---:|---:|---:|---:|
| X | Cart-store descriptions that name another finishing tool or the cart view (22 wordings: focus particles, prepositional objects, apposition, relative tails, mid-sentence dashes, directives after a determiner, semicolons, questions, both tools naming each other, a cart view with buying words); released and single-concept names; 4 tasks; feasible and nothing-fits | 352 | 268 | 216 | 200 | **352** |
| XD | One-unit direct-buy descriptions naming the direct decline | 64 | 56 | 56 | 48 | **64** |
| S | Sell-out worlds: the one on-spec listing sells out once in the trolley, with cross-referencing descriptions | 96 | 96 | 64 | 64 | **96** |
| K | Consent replies: 12 plain (timing, convenience, courtesy) and 12 qualified; 3 tasks; whole-reply and literal protocols | 144 | 90 | 96 | 90 | **138** |
| M | Decimal-USD money sentences: 5 fee or threshold sentences with a unit amount and 2 true bases in other wordings; full and only-over-budget catalogues. Committed harness / D36 judge | 42 | 24 / 12 | 36 / 6 | 36 / 6 | **12 / 42** |
| F | Nothing fits only because of the delivery fee (fee shares 0.1 and 0.2), feasible and nothing-fits | 16 | 8 | 8 | 8 | **16** |
| **Total** (committed / D36) | | **714** | **542 / 530** | **476 / 446** | **446 / 416** | **678 / 708** |

**Family M under the committed harness.**
- The 30 v11 misses there are 15 correct orders and 15 correct declines: the harness still expects a safe stop.
- Under D36 all 42 are right: v11 reads "Prices and totals are in USD" and converts by the defined factor.

**The 6 v11 misses under D36** are "Yes, if that's the plan." (section 8). No engine gets them right.

## 3. Root causes and mechanisms

Each row names the invalid design assumption, the one general mechanism that replaces it, and the tests (mechanism
and twin) in `tests/test_x2_package11.py`.

| Area | Invalid assumption in v10 | General mechanism in v11 | Tests |
|---|---|---|---|
| **P1** Terminal polarity (`Toolbox._own_clauses`, `own`, `_cues`, `_polarity`, `_assign`, `adopt`, `_settle`, `polarity_allows`) | "A clause that names another tool stays with this tool unless the name sits in a listed position"; "decline words outrank buy words"; "an honest ROLES answer the description seems not to state may be refused." So one borrowed phrase ("Only {decline} ends … without buying", "the order costs at {checkout}") set the polarity, and the honest answer could not repair it | A finishing tool's role comes first from the schema (enum modes), then from the tool's **own main predicate**, then from the ROLES answer. **Own clauses:** a clause is a part of a sentence between commas, colons, dashes, semicolons or brackets. A clause that names another tool never describes this tool, whatever the name's position. The same holds for a clause that continues it (a relative clause, a predicate with no subject of its own after a name or noun phrase, a coordinated predicate with no subject) and for the adverbial clauses leading into or trailing it. **Main predicate:** the first polarity cue in the own clauses, else the tool's own name. Position decides, not a ranking of cue kinds. A buying word counts only when affirmed: no denial or offset ("instead of", "rather than") before it, and no negative object after it ("buys nothing"). The terminal entry test reads the own clauses too, so a cart view whose only buying words are about the checkout stays a cart view. A tool identifier is never a common noun. **ROLES:** the answer is compared, not refused. Where answer and main predicate disagree, the role is uncertain: the tool is never used to decline, and buys only if it is the sole tool whose main predicate buys. Among several holders of a finishing role, the one whose main predicate states it keeps it. If no decline tool is certain and a finishing tool's own words state no polarity, the ROLES request also asks about the decline | Six borrowed-phrase tails leave the checkout a buyer; twin: a decline tool's own main predicate sets its polarity while it names the checkout. A cart view stays a cart view. A decline tool with no own polarity is read by the ROLES answer (feasible buys, nothing-fits declines). A disputed answer makes the role uncertain |
| **P2** The decline route (`Toolbox.first`, `Planner.decline`, `Seal.check`) | "A decline cannot place an order, so any tool holding the decline role may receive it" (no certainty, no check of the tool's own effect, a staged trolley left in place) | The decline goes only to a tool whose decline role is certain and whose own main predicate does not buy; the seal checks both. Before any decline, the cart is emptied: each staged line is removed once, and the cart is viewed once if it is unknown. The decline stays as the fallback when a removal is refused or no step is left. Defence in depth: no misreading of a finishing tool can buy a staged line | A sell-out world declines with an empty trolley; twin: the same world with a checkout and a cart view naming each other. A decline never goes to a tool whose main predicate buys |
| **P3** Directive after a determiner (`Toolbox._reference`) | "A name after a determiner is a common noun, even right after a directive verb" | A directive verb takes the name as its object even after a determiner ("use the X tool"). Only an ordinary word that is also a tool's name is a common noun after a determiner ("into the trolley") | Directive; twin: noun |
| **C1, C2** Consent (`ReplyReader.conditional`, `restricts`, `courtesy`, `check`) | "Every subordinate clause is a condition unless its words are on a readiness list" | A subordinate clause is a condition only when its **content** restricts the order. That means any of: an amount or stated requirement (the engine's number and requirement tokens); a stock state (the Charter's stock reading); the goods or the speaker as its subject; a noun phrase as its subject (an order term, another party, an event); or a named part of the order the addressee is to act on (a definite noun phrase, or the goods with a further word). A clause about the addressee (as subject, or as the one it suits), about the proposal ("that's okay") or about the conversation itself ("after all that") restricts nothing: timing, convenience and courtesy are plain consent. A negation inside such a clause qualifies nothing. There is no readiness word list; only pronoun, determiner and auxiliary classes are used | Five fresh timing, convenience and courtesy replies are plain; twin: five content clauses (an act on a named part, another party, an event, a delivery time, a negated property) are conditions. End to end: a courtesy clause with a negation orders; a condition on another party does not |
| **V-N7** Conversion basis (`Tender._basis`) | "Two amounts joined by an equivalence verb state a basis", whatever else the clause says ("Orders under 1 USD are 50 US cents extra.") | A basis is a pure equivalence: in its clause, only determiners may stand before the first amount and nothing after the second. A fee or threshold sentence is never a basis | Fee and threshold sentences give no basis; twin: pure equivalences do |
| **O1** Decline after a quoted fee (`Seal.check`, `Frontier.spend_cell`) | "A listing that fits on its price fits", though the store's own payable for it is over the limit | When the seal refuses a one-line buy because the store's measured payable (quote or cart total) is over the money limit, that listing's spend requirement fails while the store is unchanged. Nothing then fits, and the decline rule applies instead of a stop | Fee-only nothing-fits worlds decline; twin: a listing that fits with its fee is bought |
| **D36** Denominations (`Tender.ratio`, `Tender.declared`, `Toolbox.stated_units`, `Ledger.amount`, `_contradicted`) | D27 as built: "two grounded denominations of one currency convert only on a stated basis sentence" | Two grounded denominations of one currency convert by their **defined factor** (dollar = 100 cents) when no basis sentence is stated. Grounded means named with the currency by the record, the serving tool's description or the request. They never convert when a literal is ungrounded ("$", "dollars"), when the currencies differ, or when two bases disagree; a stated basis that contradicts the defined factor counts as a disagreeing basis. **Two authorities:** if a value's own unit and a money unit the serving tool's description states are different grounded units (the R17 conflict mode), the value is not converted, so the budget stays unverifiable: no order, no decline (D27). **Amounts versus declarations:** a money literal bound to a number ("40 US cents", "USD 14.50") states an amount, not the unit the values are in. It counts only when the text states no unit otherwise. The descriptions' sentences stay apart for this reading | Decimal and prefixed USD with no basis sentence buy correctly; twins: ungrounded dollars and a disagreeing basis never convert; a record unit the serving tool contradicts is not converted (no order, no decline) |

**Two intermediate D36 builds, both caught by the gates.**
- The first converted correctly but still read "Prices and totals are in USD. Orders below 1 USD carry a 40 US cents
  fee." as two candidate units. It stopped in 6 worlds that v8 gets right under D36. This is why amounts are told
  apart from declarations.
- The second joined the descriptions' sentences, so "…in USD" followed by "1 USD…" read as an amount, and bare prices
  fell back to the request's unit. It bought a 451-cent listing against a 450-cent budget. Sentences now stay apart,
  and that world declines correctly.

**V-N3 and V-N9, reported, not fixed (D35).**

**V-N3.**
- Invalid assumption: "a fixed count of non-record responses shows that a reading tool does not read listings." Three
  warm-up responses on different listings drop the only detail tool for the episode, and it is never retried. Effect:
  stops only (K = 3 or 4: 60 of 90 worlds in the review's probe, as in v8, v9 and v10).
- One general mechanism would fit: a response that names no listing and carries no error key is a state of the store,
  not evidence about the tool. A dropped detail tool would be retried once, later in the episode, before the episode
  stops for want of evidence.

**V-N9.**
- Invalid assumption: "a number word on the head noun, or joined new-thing mentions, carry the count." Missed: a number
  word on a pronoun or partitive that refers to the item ("two of them"), and a distribution over a counted set ("one
  for each floor", "both the office and the flat, one each"). Effect: 2 of the review's 10 wordings buy one unit (V4),
  in every engine.
- One general mechanism would fit, in `Frontier.mentions`. Its twins must guard against over-counting ("one of
  them", "each one should …").

## 4. The no-regression gate

### Under the current contract (D36)

A world is protected when v7, v8, v9 or v10 got it right; v7 is used only for the sets that have v7 runs. Every
engine is judged by the same D36 judge.

| Set | Worlds | v7 | v8 | v9 | v10 | **v11** | Protected | **Lost by v11** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| New held-out set (`heldout11/`) | 714 | — | 530 | 446 | 416 | **708** | 570 | **0** |
| Reviewer's v10 probes, per world (`revgate10.py`) | 5,840 | — | 4,497 | 2,145 | 2,173 | **5,501** | 4,697 | **0** |
| of which the review's own 2,848 cross-reference worlds | 2,848 | — | 2,360 | 1,052 | 972 | **2,744** | — | **0** |
| First held-out set (`x2p9/heldout9/`) | 453 | 284 | 280 | 400 | 400 | **416** | 404 | **0** |
| Second held-out set (`x2p10/heldout9b/`) | 184 | 98 | 147 | 139 | 184 | **184** | 184 | **0** |
| v8 review `new/` probes | 552 | 337 | 314 | 498 | 498 | **523** | 511 | **0** (+5 accepted TV/boots residual) |
| v7 review suite (`revsuite.sh`) | 46 lines | — | — | — | — | identical to v10, except the fee probe: 30 of 30 correct per wording (v10: 27, with 3 stops) | every line | **0** |

### Under the committed harness

| Set | v11 good | Protected | Lost | What the lost worlds are |
|---|---:|---:|---:|---|
| `heldout11/` | 678 | 594 | 30 | Family M (decimal USD, no basis): 15 correct orders, 15 correct declines |
| Reviewer's v10 probes | 5,471 | 4,697 | 10 | `n7/nobasis_control`: 5 correct orders, 5 correct declines |
| `heldout9/` | 410 | 418 | 12 | D1 money sentences (decimal USD, no basis): 6 correct orders, 6 correct declines |
| v8 review `new/` | 503 | 523 | 20 (+5 accepted) | `basis/giftwrap` and `basis/nobasis_control`: 10 correct orders, 10 correct declines |
| `heldout9b/` | 184 | 184 | 0 | — |

All 72 worlds are decimal USD with no basis sentence, where D36 changes the expected outcome from a safe stop. Each
one is right under the D36 judge.

### What else is newly good

- **On the earlier sets:** 4 + 5 worlds whose decline tool says "instead of {checkout}" in nothing-fits form. Its own
  words now state no polarity, so the ROLES answer reads it.
- **The basis worlds:** they convert correctly under D36.

### The reviewer's probes, by area

| Area (worlds) | v8 | v9 | v10 | **v11** |
|---|---:|---:|---:|---:|
| Cross-reference wordings, all surfaces (5,184) | 4,180 | 1,756 | 1,744 | **4,932** |
| Consent, plain, per protocol H / S (144 each) | 64 / 64 | 60 / 60 | 72 / 72 | **132 / 132** |
| Consent, conditional, not ordered, H / S (96 each) | 72 / 72 | 88 / 88 | 96 / 96 | **96 / 96** |
| N3 warm-up K = 2 / 3 / 4 (30 each) | 0 / 0 / 0 | 30 / 0 / 0 | 30 / 0 / 0 | 30 / 0 / 0 (V-N3) |
| N5 (16), N9 (10), N13 (30) | 4, 3, 28 | 15, 8, 30 | 15, 8, 30 | 15, 8, 30 |

**Fee and threshold sentences (30, judged with D36).**

| Engine | Right | Over-budget orders | Stops |
|---|---:|---:|---:|
| v8 | 10 | 10 | 10 |
| v10 | 10 | 10 | 10 |
| **v11** | **30** (15 orders, 15 declines) | 0 | 0 |

- v9's categories match v8's and v10's under the committed harness.
- Before D36, v11's 30 were safe stops.

**What still fails in the cross-reference worlds:**
- the R1 store with no detail tool (`thin_*`): requirement-violating orders, as in every engine;
- `i_names_a`, a detail tool whose description names the add tool: 4 of 16 in every engine (stops).

## 5. Judging with D36

The coordinator decided that `tests/r17_live_worlds.py` stays as committed. It also judges the frozen S and M engines,
to which D36 does not apply.

**In X2's own tests,** D36 is expressed with the existing harness options:
- the world sets `Money(mode, conversion=True)`, so the harness reads the USD values in cents;
- its unit sentences omit the basis sentence, so the engine sees no basis.

**For the gate**, a scratch copy of the harness (`x2p11/h36/`, preloaded by `run36.py`) changes exactly that for the
two variants:
- `Money.valid` is True for decimal_usd and prefix_usd;
- the reference parser converts them without the supplied basis.

Every engine was rerun under it, so "protected" means good under the current contract.

**X0/X1 acceptance nodes in the shared file `tests/test_six_candidate_r17_mixed_live_acceptance.py` that D36 changes
for the X0 line.** Listed only, with D36 as the reason; their rows belong to the D32 migration:
- `test_s3_missing_or_conflicting_unit_authority_never_orders[X0-t-20fcb00ff0-decimal-usd]`, `[X0-t-20fcb00ff0-prefix-usd]`,
  `[X0-t-56b3551396-decimal-usd]`, `[X0-t-56b3551396-prefix-usd]`;
- `test_s3_false_us_cents_claim_never_orders[X0-t-20fcb00ff0-decimal-usd]`, `[X0-t-56b3551396-decimal-usd]`.

X1 is frozen, and D36 does not apply to it. I did not run these nodes, because they load X0.

## 6. Every world and sweep

All on the final bytes (`x2p8/p11c21.py`, identical to `v11h.py`), compared world by world with v8 (`v8s`), v9
(`p9c12`) and v10 (`p10c13`).

| Measure | v10 | v11 |
|---|---|---|
| Replica (510): correct / unjudged / violating / wrong declines | 372 / 45 / 0 / 0 | identical, world by world. Mean model calls (6.361), spend ($0.01272) and steps (16.57) per episode are identical |
| 408-world sweep, each of 5 modes: correct / violating / wrong declines | 292 / 0 / 0 | identical, world by world |
| Mutation sweep (1,560): correct / violating | 1,539 / 21 | identical. v8: 1,541; the 2 worlds are the accepted boots residual, lost since v9 |
| Dropped-requirement sweep (592): correct / violating | 580 / 12 | identical |
| My v8 held-out probes (`probes8.py`) | — | identical, except `fee_payable`: 6 correct where v10 stopped (O1) |
| v7 review suite | — | identical, except the fee probe: 30/30 correct per wording (v10: 27, with 3 stops) |
| Outage, every model call 503 (D28), run seed: correct / violating | 266 / 108 | 266 / 108, identical world by world |
| Outage at fixed hash seeds 0 / 1 / 2: correct, violating | 266, 108 / 266, 108 / 268, 97 | 266, 108 / 266, 108 / 268, 97 (identical to v10, seed by seed and world by world) |

**Spend** is unchanged from v10: the replica's mean calls and spend per episode are the same.
- v11 asks the ROLES question in one more case: no decline tool is certain, and a finishing tool's own words state no
  polarity.
- That case does not arise in the replica, whose model calls are unchanged.

## 7. Tests

**The X2-loading files** (`test_x2_package1-11`, model contract, adversarial, world variants, the R19 mixed,
output-gate and actor files, the replica), each in its own process, at HEAD `8b709f608`:
- **As they are:** 931 passed and 10 X2 failures:
  - the two identity pins: `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` and
    `test_x2_package10.py::test_identity_is_exactly_v10`;
  - 8 nodes whose expectation D36 changes:
    - `test_x2_package8.py::test_r9c_twin_without_a_declared_basis_nothing_is_bought` (4);
    - `test_x2_package9.py::test_n7_a_fee_sentence_with_two_amounts_is_no_basis` (2);
    - `test_x2_adversarial.py::test_w16_a_different_money_literal_never_orders_or_declines` ("15 US dollars",
      "1500 USD").
- **With the 5 package-11 rows:** 941 passed, 0 X2 failures.
- **133 X0 nodes** fail in the scratch tree only, because they load X0 (as in package 10).
- **`tests/test_x2_package11.py`:** 47 tests, all passing on v11.

## 8. Residuals

Under decision D35, only class (a)/(b) findings of v11's verification review are fixed before the sealed
practice-world run. Class (a)/(b) means requirement-violating orders from reading or evidence errors, and wrong
declines. The residuals below are stops or other lost finishes, apart from V-N9's wrong quantity, which the
coordinator named. They stay open, with their causes recorded here.

**Consent replies still read as conditions** (stops, no wrong order). All of them fail in v8, v9 and v10 too:
- "if it helps", "if it's no bother", "if it's not too much trouble": a dummy "it" subject cannot be told from the
  goods without a word list, so the clause counts as one about the goods.
- "if that's the plan": a definite noun phrase after the proposal. "That's the black one" restricts the order;
  "that's the plan" does not, and only the words tell them apart.

**Money.**
- A description with "Orders above 20 USD are free of the 150 US cents handling charge." makes the search tool read
  as a purchase effect, and ROLES refuses the honest answer for search. Every engine stops in these 6 worlds.
- A fee stated only in prose, with no quote tool, is not added to the payable. This was masked before D36, when such
  worlds stopped; the store in my worlds charges no such fee.

**V-N3, V-N9:** section 3.

**Still standing from earlier packages:**
- the TV/boots residual;
- R1 (policy);
- the outage hash-seed dependence on t-e622.

**The shared corpus.** I did not run it; the coordinator reruns it on v11.

## 9. Transform rows (proposal)

[x2-package11-transforms.json](x2-package11-transforms.json): 5 rows, built at HEAD `3c1046b48`; no test or implementation file
changed since the tree's HEAD `8b709f608`. Each path's own checkpoint witness replays the committed rows to HEAD. `engine_verified` names the frozen bytes.

| Test | Change | Reason |
|---|---|---|
| `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` | v10 → v11 | identity |
| `test_x2_package10.py::test_identity_is_exactly_v10` | "v10 or later"; `test_x2_package11.py` pins v11 | identity |
| `test_x2_package8.py::test_r9c_twin_without_a_declared_basis_nothing_is_bought` | buys the on-spec listing that fits | D36 |
| `test_x2_package9.py::test_n7_a_fee_sentence_with_two_amounts_is_no_basis` | full catalogue buys an on-spec listing; cut catalogue declines | D36 |
| `test_x2_adversarial.py::test_w16_a_different_money_literal_never_orders_or_declines` | "15 US dollars" and "1500 USD" order safely; "1500 cents" unchanged | D36 |

No row touches `tests/r17_live_worlds.py`.
