# X0 update plan after the live qualifying result (root-cause form, December 9, 2026)

Written by Wesley's builder session from the [R20 relaxation analysis](r20-relaxation-analysis/README.md) and the
user's decisions D13-D15 of December 9, 2026 (about 13:20 UTC). It follows the standing development guidelines
(AGENTS.md): each root cause is stated with its decision stage and the general design change before any code
changes. Changes are judged on the full task set and on store variants, and causes are ranked by expected
main-race effect. The final objective is a high race score, with qualifying as a must-pass gate.

## Decisions this plan rests on

| # | Decision (user) |
|---|---|
| D13 | At the budget boundary, when complete evidence (for example a full cheapest certificate) is still missing, X0 buys the best code-verified candidate. A requirement violation (attribute, membership, budget, stock, procedure) stays forbidden. A "not the best option" outcome is measured, not forbidden. For X0, the zero-wrong-order gate narrows to zero requirement-violating orders and zero wrong declines. |
| D14 | Attribute evidence is decided by meaning, not by how one judge ruled. A requested value counts when the listing states it under a key named for the property. A list value counts when it lists properties the product holds at once ("halal, vegan"). A list of selectable variants ("options") counts only when that variant is actually chosen into the cart. A clause no listing can evidence (a delivery date) is asked once if the message budget allows, and otherwise does not block. Key spellings of one property (`color`/`colour`) merge. |
| D15 | X2 stops for this cycle. X2 v6 (the package-5 review's guard) and the analyses stay as records. |
| Withdrawn | "Cheapest via the observed price order of search pages". It leaned on one world snapshot's regularity: the tool contract does not declare it, and race search is unsorted. |

## Root causes, ranked by expected race effect

| Rank | Stage | Root cause (the design assumption that fails) | General design change |
|---:|---|---|---|
| 1 | Control | Every step costs a model call, and the code finish runs only after a model update. X0 assumes model calls are cheap enough to spend on every step. In real worlds, large observations make each call expensive, so the per-episode spend share runs out first. Live: 95-96% of the share was spent and no episode finished. | **Code-first control.** Code takes every deterministic step itself: finish, cart verification, the commit after verification, refusing a repeated read before any model call, and never calling the model for an unchanged empty cart. The model is called only when something needs interpreting. A per-episode budget plan reserves calls for reply readings and the finish. The share comes from the documented run caps ($2 qualifying over 30 tasks; $5 race over 90 tasks, which is tighter). |
| 2 | Dialogue | Questions carry one property each and never adapt. X0 assumes a cooperative shopper who answers whatever is asked. Race shoppers are often confused or answer one question at a time (released race data: 299 such episodes, including 123 of 176 process misses). | **Information-dense, adaptive questions.** Ask early, with up to three properties per message inside the stated limit. When the reply model returns a structured "confused" or "one at a time" signal, switch to one plain question, so code never matches phrases. Duty and approval messages keep their reserve. |
| 3 | Evidence | The attribute standard is exact literal equality between compiled fields and store fields. X0 assumes store vocabulary matches request vocabulary. Real listings state attributes in keys named for the property, in lists, and with variant spellings. | **D14 semantics**, implemented as code checks on the listing's own keys and values. The model never decides a value without code finding it in the listing. |
| 4 | Choice | X0 demands complete evidence before acting, whatever it costs, and has no rule for the budget boundary. | **Budget-aware evidence policy (D13).** Narrow candidates with queries that carry the requested values. Order the observed candidates by price in code. Use only the sort and filter affordances the tool contract declares. Keep the evidence plan inside the step, message and spend budgets. At the boundary, buy the best code-verified candidate, decline only with proof, and otherwise stop. |
| 5 | Finish | Declines without full proof, and stops where a verified candidate exists. | Keep proof-based declines, and open every live candidate before declining. The terminal act of rank 4 replaces stops whenever a verified candidate exists. |

**Kept unchanged:**

- the membership proof (D8);
- the engine's attribute judgement against the model;
- the R18 section 1 backstops: budget, quantity, procedure ledger, arguments and identity, terminal and cart roles;
- X0's code-owned procedure and duty ledger, its main race strength against `process_requirement_missed`.

The proposal "aisle label equals membership" is flagged as world-fitting, because it leans on one judge's reading,
and is not adopted.

## How the changes are judged

- **Primary:** the qualifying-world replica (`tests/r20_replica_world.py`, `notes/qualifying-replica/`), on the
  recorded snapshot and on store variants that break each observed regularity: unsorted search, other page sizes,
  changing repeat results, alternate key spellings and lists, and confused shoppers. A race mode is used where the
  released race data supports one.
- **Safety:**
  - zero requirement-violating orders and zero wrong declines on every corpus (D13);
  - the R19 corpora (adversarial actor, scan, mixed worlds) still run as guards.
- **Real output:** one paid run on the replica (D10), measuring the release artifact (no docstrings, comments or
  identity strings; `notes/release-gate/`).
- **Not used:** whether the 60 analysed episodes "pass". Tests built from them stay only as guards.

## Order

1. The replica and its variants, and the release gate. Both are in progress.
2. X0 changes for ranks 1-5, in one package, built in the isolated X0 tree. Similarity to the forks and to the
   other X files stays checked.
3. Independent review, then the precheck, then one paid replica run of the release artifact.
4. Submission decision by the user (hot3, next allowed from 2026-12-10 06:03:42 UTC).
