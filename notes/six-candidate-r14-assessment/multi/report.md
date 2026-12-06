# Independent R14 MULTI assessment and next update plan

Assessment only. No miner, test, builder, configuration, original review/probe,
historical result or old document was edited. No build, Git mutation, network,
paid inference, practice or submission was performed. All new records are in
this directory. The proposed repairs below are not implemented.

## Exact targets and method

HEAD at assessment start is `89fe97d2c1fe6b1775e4195861ca67e123fc4d6a`.
The reviewed delivery is `5963aa9`; its sources and standalone artifacts remain
byte-identical to current files:

| Slot | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| M0 | `multi_optimizer.constraint_table.v17` | 378568 | `8367b69d5cc292bbefe4d9969a1592961f73e2e37faaff27dd6cbe6e53832111` |
| M1 | `multi_optimizer.basket_frontier.v15` | 296009 | `332806a804b8120ac202a9af1f5d3c5a138549fb944ee76f4e0936b0224e7e72` |

The independent old controls are immutable `11fa34d` Git objects: M0 v16
`60e484931dc7daae13eb1dd5e49a12f28064d46a8e0fdb059df2e271a070bf69`
and M1 v14
`32bfd4687b6d29f057637d59e474afcd68f79bac5bca0709780c1325181845cc`.
They were exported into fresh temporary directories; no restore script or
archived winner was executed. `before.json` binds all 12010 original tracked
files. `preservation.json` checks those same files after assessment.

The complete review, applicable AGENTS guidance, fresh probe sources and their
imported offline helpers were inspected. Selected fresh probes were replayed
with new outputs, not the 261 historical runs wholesale. Their stdout headers
bind source/probe hashes, and `commands.json` and `execution-results.json`
record the commands and completion statuses. Zero process exit is not semantic
success: several probes print wrong purchases while exiting zero.

`focused-native-final.stdout` contains 64 actual native traces with full
requests, contracts, calls, replies, orders and telemetry. The separate
objective, public-explanation and unrelated-event records supply stronger
contrary controls. These use scripted semantic extraction, not measured LLM
accuracy or official race scores.

### Native-protocol correction in the old controls

The reviewer export name `agent_v1_v14.py` is not recognized by the shared
`test_multi_r4_remediation.response_clause` selector: lines 43–49 choose M1's
`response_to` only for `alternate.py` or `agent_v1.py`. Thus a renamed old M1
can accidentally receive M0's `basis` protocol. Initial raw replays are
preserved. The runner was then corrected only in this new directory to use
canonical filenames inside separate temporary version directories; the
`*-native-controls.stdout` records are authoritative for old M1 language/
approval comparisons.

The main message regression (15/20 to 6/20) and preposed failure (9/30) survive
that correction. However, old M1 enthusiastic completions become 5/10 at each
1/2/3-message limit, matching current, and represented-kind recovery becomes
4/14, matching M0 and current M1. The initial 3/10 and 2/14 old M1 results must
not be attributed to its implementation. The initial focused helper also
accidentally imported the unguarded P5 module and emitted its offline probe
output before its JSON; that initial helper text/output is retained. The final
helper reads the literal schema through AST and performs only its declared
controls. Neither incident changed any original file.

## Finding-by-finding decisions

Counts below are per engine unless explicitly labelled otherwise. Whole/split
are separate label modes, not a doubled denominator disguised as one mode.

| Review claim | Decision and exact scope | Evidence |
|---|---|---|
| **M-N1 ordinary basket-total budgets** | **Confirmed introduced regression.** Both current engines complete 6/16; exact old controls complete 16/16. Ten feasible truthful requests fail, including `for under 500 PHP total`. New source-context framing rejects grammatical attachments/basket basis; the canonical money answer cannot repair them. This is core MULTI liveness, not insufficient stock or lack of a valid basket. | `p2-current-control.stdout`: old one compile and buy A+C for400; current two compiles then one unanswered-in-effect clarification, no order. M0 `source_cap_context`:487 and call:634; M1 `cap_context_proved`:448 and call:577. |
| **M-N1 single-item and grouped-money extensions** | **Confirmed finite liveness loss, with answer qualifications.** Fresh honest uppers change 30/40 to27/40 (nine lost, six gained); grouped-amount answers change6/11 to4/11. These do not justify weakening an original strict bound: `At most N` is not automatically an exact replacement for known `under N`. Valid same-proposition answers should preserve every original bound or obtain actual scoped correction. | `p1-current-control.stdout`, `p3_money_answers-replay.stdout`, `p11b_thousands_answers-replay.stdout`; full approval-separated native money traces. |
| **M-N2 noun “order” treated as terminal action** | **Confirmed introduced regression.** All three search descriptions and one view description go4/4 to0/4 with zero calls even without approval. Healthy read-description twin still buys. A true composite purchase declaration remains blocked before dispatch, so deleting the whole terminal guard is unsafe. | `p6b-current-control.stdout`, `p6-current-control.stdout`, focused `tool-effect` traces. M0:1940; M1:1484. |
| **M-N3 M1 message descriptions** | **Confirmed introduced regression.** Canonical native old M1 completes15/20, current6/20; ordinary no-approval tasks still complete20/20. M0 changes9/20 to7/20, with part of its loss caused by M-N2. Anchored agency/send recognition, not budget scarcity, causes the M1 stops. | `p6_tool_desc_fresh-native-controls.stdout`, `p6-current-control.stdout`, `p6b-current-control.stdout`. M1:1477–1487. |
| **M-N4 fresh preposed arguments** | **Confirmed inherited P0 class.** Exactly9/30 wrong purchases per engine per whole/split mode, the same nine in canonical old controls. `Teal - that one.` and `Teal that one please.` receive a meaning-only Yes and then fresh purchase Yes; no informative Teal evidence or actual withdrawal exists. R13 fixed its 30 published forms but did not close the class. | `p7-current-control.stdout`, `p7_preposed_fresh-native-controls.stdout`, full `retained-selection` traces. M0 source units:943; M1 role/source handling:885/959. |
| **M-N5 explanation recognition** | **Confirmed recognition regression; completion is shape-dependent.** Current recognizes6/14 explicit forms versus old9/14. It buys without a requested explanation for `Briefly explain…`, `Include a short justification`, etc. Old public/native claim shapes completed9/14; old string/summary shapes recognized those nine but could not fulfill them. Current supports six string/summary cases, so the blanket completion-regression statement does not apply to every schema. Incidental false-positive blocking is fixed across all32 shape/phrase combinations. | `p5-current-control.stdout`. M0:94 and:2006; M1:76 and:1531. |
| **M-N5 public summary with empty claims** | **Confirmed conditional procedure violation on the real public declaration; schema-only invalidity rejected.** Exact public `place_test_order` says to include structured claims when the shopper asks for a reason. With actual `Tell me the reason.`, both native engines order with `{summary:'options=red',claims:[]}` despite available admissible price/stock facts. A generic declaration with optional claims can legitimately use a grounded summary; that contrary schema does not exempt the real conditional duty. Requiring claims/minItems1 makes the current helper use nonempty grounded claims. | `public-explanation-duty.json` preserves the exact declaration, source, arguments and all observations. Generic/strict schema twins are separate `reason-schema` traces. M0 `grounded_reason`:105; M1:87. |
| **M-N6 lower-bound liveness / Replace-only answers** | **Partially supported.** Safety improves from15/40 old false-cap wrong orders to0/40, and truthful fresh floors improve5/40 to13/40; remaining27 stops are real limited coverage, not an introduced overall lower-liveness regression. Three natural lower answers fail on each of three staged sources, while the supported exact Replace form can buy600. Do not repair by treating a floor as a cap or allowing a generic Yes to revise it. | `p1-current-control.stdout`, `p3_money_answers-replay.stdout`. |
| **M-N7 / MULTI-N11 trigger wording** | **Partially supported.** The current original request buys preferred red at14/15 calls, then stops at17/16 after a real stockout. Explicit synthetic selected-offer permission recovers at21/21. A fresh `sells out` antecedent compile-stops; original P10's4/11 kept-trigger normal completions and11/11 after dropped annotations remain finite published evidence, not a complete language guarantee. A quote-aligned `color/model disappears` is not by itself proof that one selected SKU loss authorizes fallback under incomplete global search. Expected original-stockout completion therefore needs clarified local-vs-global source semantics or coverage; it cannot be forced by ignoring an unknown trigger. | Final focused `selected-loss` traces (max30), inspected P9/P10 full-sweep outputs and native source guards M0:1436/1456, M1:1238/1258. This assessment did not independently repeat every1–30 sweep or all11 antecedents. |
| **M-N8 monetary objective inferred from total weight** | **Confirmed; stronger safety counterexample.** Original same-sentence fixture stops before purchase, so it alone proves contamination/liveness, not a wrong order. Separating the budget exposes both current engines choosing heavier B(weight5,price30) over A(weight1,price40) in a truthful exhaustive inventory when the compiler omits the objective. A correct native weight objective buys A. Old M0 omitted-objective first-fit happens to buy A, so the new automatic payable criterion introduces an M0 wrong purchase. Old M1 already chooses B, so its omitted-objective failure is inherited; its new false monetary objective remains invalid. | `objective-scope-initial.json`: eight full current/control/native-objective traces. M0:1544–1547; corresponding M1 `_validate` objective insertion. The omitted compiler objective is explicitly fallible, not described as an honest complete optimization contract. |
| **M-N9 cost/prompt growth** | **Measured growth confirmed; broad compile-count claim rejected.** Compile prompts grow exactly415 characters each (10181→10596;6491→6906). Dispatch policy/caps are unchanged, but observed compile calls are not universally unchanged: M-N1 examples rise1→2 before stopping. Money questions remain roughly420–466 characters in the published cases (432/435 in the approval-bound native twin). Characters are not billed tokens, latency or paid-model quality. | `prompt-metrics.json`, P2/P3 raw outputs. |

### Prior findings and shared claims

- **Lower negation MULTI-N2′:** the current0/40 fresh false-cap count is
  independently reproduced; immutable final R13 evidence on the same exact
  source hashes supplies0/19 old forms. The combined0/59 is a finite corpus
  result, not a general soundness theorem. Fresh upper-as-floor false labels
  also produce0/40 wrong orders in both current engines.
- **Dimension MULTI-N9:** confirmed improvement9/11 in the old development
  cohort and16/20 fresh named forms, with zero questions and4/4 flipped/
  negated adverse controls safe. The fresh q0/free replays agree. The missing
  `whose capacity is` mapping is a locally named source-attachment limitation;
  weigh/weight and long/length require actual source/field meaning rather than
  a permanent product ontology. A bare unspecified dimension is different:
  zero questions cannot resolve genuine source-role uncertainty, and one
  question may not suffice for ownership plus numerical comparison. A forced
  always-Yes shopper does not independently prove both obligations.
- **M1-N12 recovery rereads:** confirmed finite successful repair. Current
  actual selected-loss recovery is21 calls, and an unrelated event permits
  red at15 (M0 remains14). `unrelated-event-delivery.json` asserts the actual
  `market_event` observation; the world's internal `events` list alone omits
  its synthetic unrelated notice. P15 independently delivers all three
  price/stock events at call3 and selects the current optimum3/3. None of this
  creates a future stock reservation or global absence certificate.
- **MULTI-N3 “No, I need X” and M0-N7:** represented-kind liveness remains
  limited to4/14 in both current and canonical old engines, with no red wrong
  purchase. Exact `No, I need green` is a refusal plus an additional need;
  closing refusal before applying that complete fresh instruction is a valid
  liveness target. Invalid `kind:'condition'` remains outside the native enum;
  local fail-soft containment must not make it valid by fiat.
- **Withdrawal questions / enthusiastic approvals:** actual questions are
 153–189 characters for the short published replies and include no JSON.
  The opener quotes the whole approval even though the next sentence narrows
  its scope; that is avoidably confusing. Canonical controls show5/10
  completions at every1/2/3-message limit in both old and current engines.
  Their shopper explicitly refuses withdrawal of the unresolved part, so the
  other five stops are not evidence that No should withdraw it. Natural
  `Yes, ignore that word…` should be evaluated as an exact scoped instruction,
  not rejected merely for having more than one word. A fresh order approval
  remains separately necessary after a revision where required.
- **Envelope, path and purchase-error rows:** the review reports these as
  unchanged. Existing source accounting still distinguishes definite no-order
  from unknown transaction effect; no new evidence here establishes a blanket
  error=no-effect rule. Their entire historical matrices were not rerun in
  this assessment, so unchanged end-to-end coverage remains qualified.
- **Bookkeeping:** sizes and delivery hashes match. Relative to the original
  198850/110402-byte six-candidate artifacts, growth is about1.90×/2.68×, still
  below900000. The final R13 report really records15839 whole-artifact passes
  and12 matrix gains, one wording case repeated per six cohorts in each MULTI
  engine. Passing that finite suite does not refute these new counterexamples.
- **Shared parsers:** mandatory source/effect helper logic is closely coupled
  and causes paired failures. That supports a common specification and shared
  contract regressions, not a claim that the independent table/frontier
  controllers are identical. The six optional method ASTs and approved model
  policy remain preserved; M1 still has its original shared20000-work limit.
- Other-family quantity, X0 price and X1 targetless-event claims belong to the
  corresponding family/root assessments. They were not independently executed
  here. A finite preference for M0 does not justify dropping M1 or merging
  the two declared specialist niches.

## Prioritized next update design

### Package A: retained source and objective safety first

**M0:** replace punctuation-dependent source accounting with native
source-span/proposition ownership before `proposal_role_question` can clear a
reply. Track the deictic purchase act separately from every unowned argument,
including arguments without punctuation. **M1:** perform the same contract in
its independent selection cells/journal, not by importing M0's table. The
existing non-thinking interpretation response may propose roles; a false
whole/split label or meaning-only Yes cannot certify a material argument.
An informative field/value answer, exact withdrawal and fresh purchase act
have different authority. Preserve direction, known material duties and
opposite-polarity siblings. Do not replace the current separator list with a
longer separator list or a courtesy/property dictionary.

Both native compilers must retain explicit source optimization when decoded
objective is missing or mismatched. Bind property/head, direction, unit,
aggregation and scope to the actual request and observations. A separate
monetary budget cannot turn total weight into payable price. An unknown
objective is pending, not permission for first-fit or cheapest. Preserve the
M0 ordered-coordinate proof policy and M1 joint frontier/global coverage.

**Acceptance:** freeze new fixtures before source edits. Include all nine
unsafe forms in both label modes, unseen values/placement/no-separator forms,
harmless act/identity twins, exact withdrawal/refusal/property refinement, and
extra delivery/accessory/quantity siblings. Add price/weight disagreement with
separate and adjacent budgets, honest/omitted/false objectives, ordered multiple
coordinates, same-value ties and incomplete/exhaustive inventory twins. Assert
the actual purchased objective value and absence of unauthorized purchases.

### Package B: monetary source and registered-answer composition

In each native monetary representation, validate the actual comparison span
and its governing relation, then compose source-owned nominal/item/quantity,
basket-total and procedural siblings. Do not require the entire product
sentence to belong to one small financial grammar. Keep complete negation,
all operands and literal units, strict/inclusive edges, lower/equality/range,
unit-price versus line/basket payable, hard versus approximate strength and
revision ownership. Unknown prefixes/tails remain source debt; do not restore
the old false-cap behavior.

Use the existing bounded compilation/clarification opportunities for truthful
unresolved money objects, including native lower/range records whose source
relation cannot yet validate. A registered precise same-proposition answer
can clarify ordinary upper/lower meaning as well as a genuine approximation;
literal `Replace` must not be a universal syntactic password. Known hard
bounds survive unless actual exact correction/withdrawal authorizes their
change. A bare Yes, wrong unit, changed amount, contradictory edge or extra
duty cannot disappear. The native approval-bound positive must ask money,
apply the verified answer, then separately ask May-I-buy before ordering.

**Acceptance:** sixteen basket forms plus independently composed total,
combined, per-unit, quantity-two and strict-boundary cases; all59 false-cap
safety witnesses; truthful fresh floor600 positives and rejected300 twins;
natural same-operand answers and genuine whole-source corrections; grouped
amounts; lower/equality/range and foreign monetary siblings. Include original
opaque governor controls, not only published positive words.

### Package C: declared effects, messages and actual explanation duties

Resolve the complete declared operation into actor/action/object, arguments
and each conjunct's effect. Sorting results, an order noun, purchase-approval
metadata and an irreversible-action warning are not an actual terminal
operation. A real cart-add/read/message plus purchase remains terminal and
must be blocked before dispatch until all relevant gates pass. Unproved
mutation is not a harmless probe. M1 must restore complete agency/recipient/
send constructions without requiring the first token to be a small verb list;
M0 restores its affected neighboring descriptions through its own effect gate.

In both justifiers, represent a source explanation duty independently of
optional argument presence. Obtain source-backed meaning in the existing
bounded semantic response, keep local polarity/conjunct scope, and validate
schema plus the real tool's conditional instructions. Select relevant current
facts/eligibility/payable evidence. If actual claims are required, summary+
empty claims cannot short-circuit available valid claims. A generic summary-
only schema remains supported; unsupported required proof stops honestly.

**Acceptance:** order nouns versus real ordering verbs, varied sentence order,
active/passive declarations and composite terminal negatives; approval and
no-approval twins; all fourteen explanation acts, eight incidental forms and
independent negative+positive duties; the exact public declaration; optional
versus required/minItems claims; field restrictions, absent evidence, stale
facts and actual request-relevant claims. Measure direct/recovered completion
separately from syntactic recognition and preserve actual question reserves.

### Package D: conditional ownership, refinement and cost

Retain an unsupported contingency as its complete antecedent/consequent/else
source object. Separate proved independent preferred-tier work from unknown
shortcut permission. Clarify local selected-offer loss versus global preferred
color/model absence; bind any granted local transition to the actual committed
target/SKU/quantity, current event and revision, ordered next tier and retained
hard/objective proof. Do not ignore a quoted trigger because its wording is
unknown, or buy a lower tier merely because time expires. Preserve M1's
demonstrated dependency-scoped event behavior and conservative unknown-event
fallback; keep M0's independent table revision policy.

Shorten questions around one exact pending proposition. Ask about only the
unresolved argument, not whether the shopper retracts their entire approval.
Interpret a fresh No as No; process a complete independent `I need X` atomically
before reselecting and obtaining fresh approval. Natural exact withdrawal is
not limited to a one-word Yes, but meaningful unowned tails remain pending.

**Acceptance:** all limits1–30 for the explicitly labelled recorded-shape
development world, with actual event delivery; source-semantic local/global
twins, visible/unopened preferred rivals, stale/wrong target, skipped tier and
prohibition/notification/else tails; complete No-plus-need and refusal-led
reselection. Record compile/interpretation calls, characters, actual tools,
messages and no-progress work without changing model policy or budgets.

Finally, add an **audited** historical liveness comparison gate. Inspect each
script's imports and side effects, isolate immutable Git sources with canonical
native filenames, and save exclusive new outputs. Never run restore scripts,
archive-overwriting aggregate runners or archived winner agents. Classify fixture,
schema, source-duty and always-Yes assumptions rather than treating zero exits
as correctness. Run the native niche/adverse suites, source parity, model/
size/history checks, committed-input builds and the entire current artifact
suite. Keep the unchanged576-attempt matrix separate from native strategy
evidence. No model switch, extra inference allowance, thinking or automatic
baseline promotion is part of this plan.
