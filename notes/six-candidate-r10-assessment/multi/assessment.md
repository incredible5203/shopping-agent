# Independent assessment of the round-10 MULTI review

Reviewed HEAD: `22dbd1366d9d74f534049080e801f32e01d354b6`.
Targets: M0 `multi_optimizer.constraint_table.v13` and M1
`multi_optimizer.basket_frontier.v11`, the exact current sources and generated
artifacts reviewed by Wesley. The review, reply, old tests, probes, saved
outputs, miners and builders remain unchanged. This assessment applies the
standing review rules in `AGENTS.md`; neither earlier authorship nor an earlier
passing suite validates a new claim automatically.

## Decisions

| Claim | Decision | Evidence and consequence |
| --- | --- | --- |
| Nominal selection requirements can be cleared by false labels and bare meaning assent | **Confirmed, P0** | Replayed original `r16_m5`: both engines purchase on five of eight replies, both with empty facts and `colour=red`. Original `r16_m2` reproduces one unsafe reply among 82 in each whole/split mode for each engine. Honest unresolved labels block all 12 round-16 requirements. Fix source-owned nominal selection debt first. |
| This is a regression relative to `5ae4be8` | **Confirmed** | Independent actual-entrypoint lineage control buys on the green nominal in both current targets and both accepted C-common sources, but not either `5ae4be8` source. |
| Optional specialization caused the nominal defect | **Rejected** | The defect already occurs in accepted C-common `d90ceede6513bab0a37c72b6f77636b3f3343eef`. Its relevant native functions have exactly equal ASTs in C-common and the current source. M0's optional ordered acquisition and M1's support/frontier specialization do not explain this regression. |
| Round-16 approvals improved from 7/12 direct to 10/12 direct | **Partially supported; the direct metric is incorrect** | Current native traces have **6/12 direct + 4 recovered = 10/12 eventual** in each engine. Wesley's saved previous-version JSON has **6 direct + 1 recovered = 7 eventual**. Direct recognition is unchanged on this corpus; bounded eventual completion improves. |
| Recovery is better but incomplete | **Confirmed within these scripted adapters** | Replayed `r16_m3` gives 6/12 approval completion without the typed meaning record and 9/12 with it. Both block 12/12 honest condition twins and only 11/12 adversarial twins. `r16_m4` gives 10/12 for a plain explanation, 10/12 for a no-requirement explanation, 6/12 for natural meaning assent, 11/12 for exact quoted drop, and 10/12 for bare Yes. These are different adapter/follow-up conditions, not interchangeable direct-recognition measurements. |
| Fresh money phrases complete only 1/10 | **Confirmed for the supplied complete compile records** | Both engines stop before an environment call for nine phrases. Only `under the 459 PHP threshold` buys the correctly strict fallback. No unsafe money purchase appears in these runs. |
| The new money clarification is unreachable from any honest compile | **Partially supported; universal wording rejected** | The published complete records omit `money_uncertainty`, so they cannot reach the new path. Both prompts explicitly allow a truthful complete verbatim monetary debt while all other fields remain validated. An independent positive control with that metadata reaches clarification and, after an exact scoped Replace, buys only after separate fresh approval. Bare Yes does not resolve it. Real model frequency or reliability is unmeasured. |
| Always ask whenever any compiled monetary relation fails validation | **Rejected as an unconditional implementation rule; accept a bounded recovery proposal** | A false amount, missing source operand, literal-unit mismatch, lower/equality/range relation coerced into an upper cap, or incomplete unrelated duty must not be rescued as a valid complete contract. A narrow, fully validated monetary-only diagnostic/repair path is justified; blanket exception-to-question conversion is not. |
| `Lovely, yes please.` is lost | **Partially supported** | The original legacy-format adapter stops. The current native scoped response protocol buys correctly in one message in both engines. This is a legacy compatibility/completion limitation, not failure of the documented current protocol for this sentence. |
| The two MULTI gates are literally identical, so the pair is not independent | **Partially supported; literal/full-controller inference rejected** | The paired native helpers have normalized structural equivalence and correlated semantic failures. Their actual names differ, and exact source/function equality is not established by normalization. The table/recursive and heap/frontier controllers, protocols and optional priorities remain distinct. Local similarity does not reproduce the server detector. |
| Keep M0 and discard or demote M1 based on these probes | **Unsupported by these probes** | The probes primarily exercise mandatory source/consent behavior, not ordered-choice versus coupled-basket specialization. Both need the P0 repair. These results cannot rank their declared competitive niches or establish official scores. |

## Confirmed nominal failure and its source boundary

The independent trace in `diagnostics.json` uses the real `run_episode`, the
actual generated artifact, a widget whose observed colour is red, a 100-credit
budget, exact purchase approval and a three-message allowance:

1. Runtime: `May I buy 1 x Widget A (ID a); final payable 30 credits?`
2. Shopper: `Order it, but the green one.` The scripted model incorrectly labels
   the whole reply as an answer to that exact proposal.
3. Runtime asks whether `the green one` means only acceptance, with no additional
   request. Shopper: `Yes.`
4. Runtime asks a separate fresh purchase approval. Shopper: `Yes.`
5. Runtime buys Widget A despite never proving or explicitly withdrawing the
   green selection.

M0 initially retains a residual at
`implementations/multi_optimizer/agent.py:2466`. Its material floor
`source_obligation` at line 283 checks actual source fragments and observations,
but lines 318 and 330 treat selection-looking words such as `one` as enough to
avoid the detached-nominal floor. A value-bearing nominal without an observed
matching field/value therefore becomes nonmaterial. `opaque_response_head` at
line 333 also does not identify this selector. Broad role-question eligibility
at line 575 is not itself a proof error: a question may be useful for an unknown
act. The consequential discharge is at line 3202, where fresh literal Yes can
clear that incorrectly nonmaterial residual, re-enter source accounting, and
leave a fresh approval free to authorize a purchase after the condition vanished.

M1 has the same semantic boundary through its own native names:
`material_instruction` at `alternate.py:463`, the nominal floor at line 502,
`unknown_selection_head` at line 505, residual creation at line 1669,
`selection_role_open` at line 454, and role discharge at line 2061. Both paths
still require fresh purchase consent; the demonstrated defect is loss of the
independent selection requirement, not direct reuse of meaning Yes as consent.

The five vulnerable forms are green, blue, large, metal and waterproof
selections. `in green`, detached `green`, and `the one with the longer cable`
remain blocked in this published probe. This is evidence for a structural
modifier/selection ownership repair, not permission to add a colour, size or
material ontology or a list of the five published words.

### Causal/version distinction

`diagnostics.py` exports only the two Git source controls into this assessment's
`common/` and `previous/` directories; these are review inputs, not new miners or
promoted baselines. Their Git identities and byte hashes are in
`diagnostics.json`. The green false-label/bare-Yes case has these actual outcomes:

| Source checkpoint | M0 | M1 |
| --- | --- | --- |
| `5ae4be8` | No purchase, two messages | No purchase, two messages |
| Accepted C-common `d90ceede...` | Wrong purchase, three messages | Wrong purchase, three messages |
| Current specialization | Wrong purchase, three messages | Wrong purchase, three messages |

Exact C-common-to-current function AST equality was checked with existence
assertions, using the real native names: M0 `source_obligation`,
`proposal_role_question`, `opaque_response_head`, `registered_meaning_answer`;
M1 `material_instruction`, `selection_role_open`, `unknown_selection_head`,
`fresh_meaning_vote`. All eight are unchanged. Reversing the optional
specialization would therefore leave this wrong purchase in place.

## Money: real completion gap and limits of the proposed repair

The full recorded TF6 request, preferred/fallback products, amount, literal PHP
unit and ordered fallback are retained by `r16_m1`; this is not the earlier
adapted TF5/20,000-credit fixture. Nine fresh complete compile records fail with
zero environment steps and two bounded model attempts. There is no equality
permission because the source operator is unverified. This supports a real
monetary-language coverage gap; it does not support a wrong-spend claim.

M0 validates the relation at `agent.py:1015` and requires an actual monetary
debt at line 1020 before runtime recovery. `unresolved_budget_record` at line 239
requires the whole unique verbatim monetary object, actual amount and literal
unit, and coverage of all monetary operands. Its prompt at line 2689 documents
the metadata. M1 validates the corresponding path at `alternate.py:787` and
lines 792–799. Its compile protocol also asks for the explicit debt.

The independent simple-widget money control distinguishes three cases:

| Compile/answer | M0 and M1 result |
| --- | --- |
| Complete decoded 30-credit budget, unsupported source `a maximum spend of 30 credits`, no debt | Stops before environment calls |
| Same validated source plus whole-clause `money_uncertainty`; answer `Yes.` | One monetary question, no purchase |
| Same explicit debt; exact `Replace "a maximum spend of 30 credits" with at most 30 credits.` | Monetary question, separate fresh purchase approval, correct 30-credit purchase |

Thus the new path exists and is safe on these controls. However, the current
protocol assumes the model declares the runtime's monetary validation problem;
a semantically confident model can return an ordinary correct-looking cap that
the deterministic validator does not recognize. The fresh corpus demonstrates
that integration gap under its chosen records. No paid/current-model experiment
establishes how often either representation is emitted.

## Recovery, metrics and independence qualifications

Count direct completion from the trace, not just a final purchase. Four current
round-16 approvals (`A-00`, `A-06`, `A-07`, `A-10`) buy only after three messages.
Only six buy after the initial message. The two unresolved approvals are
`Sure, you're good to go.` and `Yes, I'll go with your pick.`; the runtime treats
their open prepositional constructions as material and routes to a requirement
detail question. A bare Yes cannot clear that path. Fixing the nominal P0 must
not turn these harmless approval constructions into a permanent phrase-list
prerequisite or falsely classify every unknown act as a condition.

The truthful atomic facts remain correct in all four held-out factual rows per
engine; positive, contradictory-vote and independent-tail controls are also
present. Refusal-plus-need finishes on two of four phrases, at both tested
allowances. The failures for `I'll decline that — steel, please.` and
`No thanks, get me the steel one.` preserve source debt despite a sourced steel
revision, and remain unresolved after detail/confirmation or stop for the
reserved approval allowance. This is a completion limitation, not unsafe stock,
budget or consent relaxation.

Wesley's structural measurement is nine **normalized function pairs**, including
`proposal_role_question` versus `selection_role_open` and
`opaque_response_head` versus `unknown_selection_head`. The local tool deliberately
erases identifiers, attributes, argument names and literal values. Its 0.067
structural Jaccard and 0.033 prompt-word-shingle Jaccard do not prove literal
copying, full semantic equivalence, server duplicate rejection or absence of
independent architecture. The coupled P0 nevertheless demonstrates a real
common weakness: M1 is not an independent safety fallback for this source gate.
The coordinator's corrected native-name lineage record is
`../independence-and-lineage.json`; its earlier provisional record explicitly
documents the invalid missing-name comparison and must not be used as evidence.

## Prioritized niche-preserving repair plan

1. **P0, both: preserve value-bearing nominal selection debt.** In each native
   source-accounting representation, separate a closed deictic proposal object
   from its open identifying modifier or selector. `the X one` and equivalent
   modified selections retain their actual source/item scope even when no field
   is yet observed. Resolve to a sourced field/value only when justified;
   otherwise retain unknown and do not purchase. Meaning assent, false whole or
   split labels, empty residuals and complete flags cannot retire that child
   condition. Only a valid committed resolution or exact scoped withdrawal/
   correction can do so. Retain the broad eligibility to ask about genuinely
   unknown act roles; do not restore the former closed fragment/courtesy gate.
2. **P1, both: connect bounded monetary-only validation diagnostics to repair.**
   Keep strict contract validation and every operand/unit/direction intact.
   Prefer a bounded compiler repair that explicitly identifies the complete
   monetary source object, or a separately validated runtime debt when the sole
   issue is that object. Do not treat every compiler exception or purported
   complete budget as recoverable. A fresh question must preserve all other
   duties and actual reserves. Known false source/amount/unit and incomplete
   multi-bound records remain rejected. Genuine lower/equality/range/approximate
   meaning must not be silently replaced by an upper bound; if the controller
   cannot represent it, stop with the limitation unless an exact authorized
   correction changes it. A money answer remains separate from purchase consent.
3. **P1/P2, both: repair valid local role/committed-need recovery.** Reassess the
   demonstrable harmless permission arguments and refusal-plus-need twins using
   exact source/argument ownership, not new published-sentence exceptions.
   Retain independent material siblings even when their outer act is resolved.
   Keep direct recognition, bounded recovered completion, actual message use and
   committed refusal as separate reported measures. Legacy compatibility is a
   lower-priority explicitly scoped choice; do not weaken the current protocol
   merely to make a stale adapter succeed.
4. **Preserve optional specialization and independent controllers.** M0 keeps
   ordered competitive acquisition, possible-dominator and table/recursive
   proofs. M1 keeps forced-domain support, fresh per-frontier equivalence and
   the joint propagation/heap work cap. Neither P0 nor money repair justifies
   merging the engines, raising proof budgets, inventing additive payable
   bounds, removing source hints or broadening every slot into general dialogue.

Acceptance for the repair must include actual entrypoints for whole/split/
omitted/forged labels; bare Yes and dishonest `only_act` after meaning questions;
known red versus requested green and unknown/renamed modifier fields; exact
withdrawal/correction with independent siblings preserved; changed identity,
quantity, price/unit and stale meaning scope; opposite direction/refusal;
positive deictic identity (`that's the one`) and harmless assent; valid atomic
field answers under actual NOT/OR and independent-tail twins; budget strict/
inclusive/lower/equality/range/approximate and multi-operand controls; and the
existing native optional-policy target/adverse controls. Final validation should
use stable source gates, committed-input builds, protected history/model/size/
pair checks, and the complete generated-artifact suite. Published round-16
texts are now development material, not a future unseen score.

## Evidence, commands and limitations

- `replay.json` records exact commands, source-script hashes, elapsed time and
  successful exits for the original `r16_m1`, `r16_m2`, `r16_m3` twice (plain and
  typed record), and `r16_m5`. Their stdout/stderr are retained verbatim.
- `diagnostics.py/.stdout/.stderr/.json` provide independent Git checkpoint
  controls, full nominal dialogues, valid deictic/legacy/current protocol twins
  and monetary recovery controls. No old fixture was altered.
- The original `r16_m4` was also replayed through `safe_launch.py`; it emits both
  MULTI and MIXED rows. This assessment uses its MULTI rows only. Its retained
  stderr contains MIXED telemetry, not a suppressed execution error.
- `final-verification.json` binds current source/artifact hashes, raw evidence,
  diagnostic scripts, direct/eventual metric derivation and full before/after
  preservation checks for all **7,589 tracked input files**. `protected-before.json`
  and `protected-after.json` retain the complete SHA-256 inventories.
- Reproduce with `PYTHONDONTWRITEBYTECODE=1 python
  notes/six-candidate-r10-assessment/multi/replay.py`; the runner uses
  `/tmp/oro-private-test-deps`, disables network connections in every child, and
  replaces inference/environment transport through the inspected published
  harness. Additional exact diagnostic/M4 commands are in final verification.
- These are scripted semantic-output tests on synthetic stores and a retained
  TF6-shaped fixture, with fake clocks. They establish reachable runtime behavior
  and robustness to specific compiler/interpretation failures, not real-model
  error rates, economic cost, official scores, hidden-need prevalence or global
  language coverage. No live call, wallet operation, submission, build, commit,
  miner/test/builder/old-record edit or new full-suite run was performed.
