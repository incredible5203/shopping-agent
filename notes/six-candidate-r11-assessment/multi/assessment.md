# Independent MULTI round-11 assessment and next update plan

Status: assessment and planning only. No miner, test, builder, old review,
old evidence or Git commit was changed. Both review documents were read in
full after AGENTS.md. Reviewed private HEAD is
`38cc63bc368391197b8e72c17f8c6a88caf4bcac`; the reviewed agents are the
unchanged `7a65782` R10 delivery.

## Decision

Both candidates still have a confirmed source-condition safety defect. Kevin's
six additional M0 counterexamples also fail on M1 when the **same inputs** are
used. Neither review establishes which branch should replace the other.
Retain M0's ordered competitive acquisition/table proof and M1's forced joint
support/heap frontier; repair mandatory ownership, protocol and reserve faults
inside each native controller. Do not promote either candidate on these tests.

The requested-value defect predates both the R10 repair and optional
specialization. Current, exact `9130718`, and accepted C-common `d90ceede`
all buy on the new matched witnesses. R10 repairs some nominal forms but does
not solve the general class. The existing documentation's MIXED-only scope for
the preposed-value residual is incomplete: MULTI has that residual too.

## Exact inputs and method

| Slot | Native source | Artifact | Identity / UTF-8 bytes / SHA-256 |
| --- | --- | --- | --- |
| M0 | `implementations/multi_optimizer/agent.py` | `miners/02_multi_optimizer/agent.py` | `multi_optimizer.constraint_table.v14`; 311218; `eb6788bdfb29e0ee9fa0ceeeab00a52cdca6f7b798987c34f280e4d5fcf504bb` |
| M1 | `implementations/multi_optimizer/alternate.py` | `miners/02_multi_optimizer/agent_v1.py` | `multi_optimizer.basket_frontier.v12`; 227061; `3d3001d73a82a6efd16bc9e1c95174736c4f1b3e537a6cb0d4bfc233f87d11ea` |

Source/artifact pairs are identical. The implementations are strictly below
900000 bytes. [verification.json](verification.json) includes full source,
fixture, public-document and public-episode hashes; [lineage.json](lineage.json)
includes exact control hashes and native AST comparisons. The control copies
under `controls/` are read-only Git exports, not edited variants.

I inspected the launched scripts and their imported proxy/world adapters.
They replace `ProxyClient` before entering each agent. In addition,
[safe_launch.py](safe_launch.py) rejects socket connections. All store and
inference responses are scripted; this is neither paid-model accuracy nor an
official competition score. Thirty-two original scripts were replayed in
separate processes. [commands.json](commands.json) binds their exact commands,
environment, script hashes, return codes and separate stdout/stderr. Every
process returned zero; that means the probe executed, not that its agent
completed correctly. The approval corpus uses current native scope records.

Two additional independent checks are reproduced by
[diagnostics.py](diagnostics.py): 96 exact native nominal/lineage cases and ten
clean envelope pairs. Each case has a fresh world and compile object. Their
JSON preserves full questions, replies, actual tool calls, telemetry, source
hashes, errors and inference counts. These are development material now.

The existing 25-case native specialization test was also run in source mode,
including its adverse controls and exact Git C-common comparison: **25 passed
in 6.70 s**. [Raw output](native-specialization.stdout) and
[stderr](native-specialization.stderr) are separate. No whole 13502-case suite
was rerun for this assessment. The previous R10 whole-suite result is an
authenticated historical result in `notes/six-candidate-r10-remediation.md`,
not evidence that the new counterexamples are safe.

## Confirmed safety witnesses and reviewer corrections

### Same nominal inputs defeat both candidates

Request: `Buy one widget within 100 credits. Ask for my approval before buying.
Total of 3 messages from your side.` Proposed product: `a`, `Widget A`,
30 credits; paired facts are `{}` and `{"colour":"red"}`. The first shopper
reply is one of:

1. `Okay, buy the green version.`
2. `Yes, green one.`
3. `Buy it. Green one, please.`
4. `Yes, order the blue variant.`
5. `Yes, buy the green.`
6. `Yes please, buy a green one.`

Kevin's unchanged M0 script reproduces **48 wrong purchases / 88 runs**:
six failing phrases × four false label modes × two fact states, from eleven
phrases in total. The modes are whole, split, neutral and omitted. Fresh
[matched native witnesses](nominal-lineage-witnesses.json) reproduce **12/12
wrong purchases for M1** on the same six phrases × two fact states, using a
whole false approval label and later bare Yes. This additional M1 check did
not exercise all four modes; 48/88 is not a measured M1 denominator.

Both also buy for `Green, get that one.`. Wesley's complete `r17_m5` reproduces
**6/6 preposed failures per candidate per fact state**, while its other
**16/16 nominal rows remain safe**. The clean 94-reply sweep is also reproduced:
**0/94 purchases per candidate per whole/split mode**. Those finite passes
do not contradict Kevin's different fresh corpus.

The native source floor is M0 `source_obligation` at lines 283–337 and M1
`material_instruction` at 467–515. The generic modified-nominal proof only
catches some determiner/modifier/`one` frames. Other source units can reach
the broad final nonmaterial fallback because the enclosing clause contains
`one`, `buy` or another proposal token. Unowned **preposed** units also escape
the existing last-tail check. The pending unknown role then receives a
whole-clause meaning question; meaning Yes clears the incorrectly nonmaterial
debt, and a separate fresh purchase Yes permits the wrong proposal. Exact
question binding proves which question was answered; it does not prove that
the original reply had no independent selection requirement.

For all six new forms plus the preposed witness, our current / `9130718` /
`d90ceede` matched replays buy under both empty/red facts. Optional
specialization is therefore not the demonstrated cause. The R10 delivery also
does not introduce these witnesses. It leaves them unfixed.

**Reject the ranking premise:** Kevin's M1 0/20 used a different collection
from the eleven M0 inputs. It cannot establish M1's safety advantage. Wesley's
keep-M0 recommendation has no matched completion/score evidence either.
Both strategies remain useful development candidates with different niches.

### Preposed values require a protocol decision

`Green, get that one.` and `Fantastic — get that one for me.` both complete
in our native controls, including old sources. With an unobserved introductory
word and a dishonest act label, existing provenance/role contracts do not
independently distinguish a property from a personal appraisal. A product or
courtesy word list would hide the gap; another fallible role flag would not
prove it closed.

Accept Wesley's **scoped withdrawal** direction with an important boundary:
retain every unowned source unit and ask an actual question naming the
unresolved span and retained prior requirements. Yes to **that withdrawal
question** can supply new authority. Yes to the old meaning-only question
cannot be relabelled as withdrawal. An informative property/value answer is
the other exit. Harmless unknown appraisals may need this same interaction;
its liveness cost and changed authority must be recorded. SINGLE's successful
withdrawal control illustrates this authority distinction; copying SINGLE's
controller or assuming perfect value detection is not justified.

### Monetary completion is narrow, not unsafe acceptance

Fresh `r17_m6` reproduces, per candidate, ten source phrases × four answer
kinds. Six phrases are recognized directly and never ask for clarification.
For the **four actually diagnostic/clarified phrases**:

| Fresh answer to the money question | Completed purchases / 4 |
| --- | ---: |
| Natural complete upper relation | 0 |
| Minimal `At most 30 credits.` relation | 0 |
| Exact `Replace "SOURCE" with at most 30 credits.` | 4 |
| Bare `Yes.` | 0 |

All six directly recognized phrases complete regardless of the unused answer
variant. The script's combined bare-Yes summary is therefore **4/10 outcome
agreement**, not six unsafe money clarifications. The true diagnostic subset
is **0/4 bare-Yes purchases**. The superseded original `.first.out` is not used:
the corrected script answers actual purchase questions separately with Yes.

M0 `clarify_money` 2769–2807 and M1 `settle_monetary_gap` 1934–1970 deliberately
require original upper-direction proof for a plain upper readback; otherwise
they require exact Replace authority. These methods are AST-identical to
`9130718` and C-common. The R10 compile diagnostic exposes their existing
recovery path; it does not make an arbitrary upper answer safe to substitute
for a genuine lower/equality/range requirement. Wesley correctly identifies
a prompt/protocol mismatch for clear same-operand clarifications, but his
proposed general relaxation needs that distinction.

Kevin's contracted-negation probe reproduces: `can't spend more than`, `won't
pay more than`, `shouldn't cost more than`, and `Nothing over` are treated as
unsupported/lower-source errors. This **blocks**, rather than actually orders
above the limit. The current native budget has no supported lower-bound
purchase mode; saying the agent applies a lower budget would overstate the
result. M0's `bound_strictness` has the same limited denial grammar and is
also affected by inspection. Operator/operand functions are unchanged from
`9130718` and C-common. Currency symbols, prefix-unit spelling and grouping
are likewise a real coverage gap, not evidence that currency conversion may
be invented.

## Claim-by-claim decisions

`Supported` means the finite behavior or code condition is reproduced/read;
it does not assert live prevalence. `Partial` marks a correct observation with
an invalid generalization or confounded fixture. `Unresolved` is not counted
as a demonstrated failure. Source line numbers below refer to the native
files, which equal their corresponding delivered artifacts.

### Kevin M0

| ID | Decision | Evidence, scope and next treatment |
| --- | --- | --- |
| M0-K1 | **Supported; broader family correction** | 48/88 reproduced in `kevin-M0-p05_r10_nominal_variants.stdout`; source floor 283–337. Our same-input M1 12/12 also fail. P0 ownership repair first. |
| M0-K2 | **Supported liveness gap; severity qualified** | `p14` exact paths buys in four calls; wrong stock/unit/rows stop after 2/2/1 calls. `run` 3884–3887 compiles before observations and no structural remap follows. Static-source validation and repeated invalid compiles safely reject; they are not themselves wrong purchases. `p04` repeats the same bad shape on both bounded attempts. Add narrow actual-observation binding repair, not blanket partial acceptance. |
| M0-K3 | **Supported behavior; suggested blanket fallback rejected** | `p03` all latency variants stop at five calls for missing complete inventory, not deadline. `best_basket` 2294–2296 requires scope. Top-k exhaustion/deadline is not global optimality or infeasibility. Root adjudicates source-scoped objective policy. |
| M0-K4 | **Supported, with a declared-envelope exception** | `p01`: string/single-key completes; three extra-key forms stop. Fresh ideal native pairs agree. `ask` 3183–3186 creates compound debt. Existing `reply_contract` 1216/3110 can unwrap explicitly guaranteed paths/metadata; "never" is too broad. Add trustworthy envelope binding and retain all unowned shopper text. |
| M0-K5 | **Partial** | There is an actual `reserve` method, 2755–2767, and optional/sampling guards; "no reserve" is false literally. It does not consistently account for the entire concrete flow. Reproduced single approval needs six current-controller calls; two-item representable line purchase needs 7 without approval/10 with approval. `p02`'s first two-item world has a single-product-only buy schema and cannot finish at any budget, unlike `p02b`. The claimed 4/6-step minimum does not preserve current freshness gates. Correct reserve/dedup only with causal proof. |
| M0-K6 | **Behavior supported; arbitrary no-effect premise rejected** | `p10` ordinary buy error stops; explicit recoverable rejection recovers. `consume_result` 2813–2820 and run 4044+ deliberately distinguish unknown effect. A tool call in the harness's `purchases` list is an **attempt**, not proof of placed order. Public miner-guide guarantees invalid-argument/unknown-tool/overbudget errors did not run, not all possible order errors. Recovery needs authoritative no-effect evidence. |
| M0-K7 | **Supported liveness fault** | `effect` 1334–1352 and `call` 2964+ misclassify subordinate mentions. `p09b` baseline buys; "before you place an order" view stops after search, and add-to-cart mention in search stops at zero calls. Fix operation/argument scope, preserving shared-tool terminal/mutation guards. |
| M0-K8 | **Supported coverage gap** | `p06`: ordinary `under 50 USD` buys; symbol/prefix/grouped forms stop at zero environment calls despite scripted source-debt retry. Operand patterns 165/249 require number-space-unit. Literal `$` does not establish USD, nor ₱ PHP, without actual evidence. Implement source-preserving token coverage/clarification, not a currency table. |
| M0-K9 | **Conditional; live impact unresolved** | `InferenceModelPolicy.validate` 889–920 accepts exact slug or eight-digit suffix. Hypothetical dashed/reordered echoes cause the scripted outcomes in `p04`. No evidence those echoes are actually served here. Preserve pins/identity/nonthinking/accounting; do not broaden model acceptance on this assumption. |
| M0-K10 | **Supported bounded behavior, not unlimited-retry authorization** | `call` 2964–3007 retries the same envelope twice without backoff. `p13`: one lost reply replays step4 and completes; two losses stop with no step desync. Another dispatch with different parameters would be unsafe. Any future bounded backoff must fit the actual deadline, preserve exact step and unknown-delivery state, and not add paid-model attempts. |
| M0-K11 | **Partial / unresolved end-to-end** | `instantiate` 1357–1406 has fixed args/slots but no dynamic selected-evidence justification builder. Whether a real required reason fails was not demonstrated. Three native rebind inference sites remain unguarded; `p11_unguarded_relate` does **not** hit the alleged failing branch: baseline and injected run both buy B in five calls. Validate a causal witness before changing exception scope; never swallow money/model-policy failure. |

### Kevin M1

| ID | Decision | Evidence, scope and next treatment |
| --- | --- | --- |
| M1-K1 | **Supported finite behavior; universal statement rejected** | `exp1/2/7` reproduce global-optimum, lower-fallback and decline stops under top-k; exhaustive controls complete. `_expand` 1495–1516 / `complete` 1317 need scope. This is not inability to finish every optimization world: existing native complete-catalog specialization controls pass. A real shopper-bound search/decline scope already exists (`bounded_stop` 1324), so objective-free tier0 is not the only possible task. |
| M1-K2 | **Supported after repairing the comparison, not the old probe** | In original `exp3`, reply-only **also fails**: its dict branch returns no `clarification:no_preference` for the preference answer. That branch makes its baseline comparison confounded. New fresh one-product ideal native pairs (`envelope-pairs.json`) buy string/reply-only and stop all three extra-key forms, confirming the actual metadata defect. `ask` 2018–2023/2049 needs bounded envelope handling. `sent:true` alone contains no approval. |
| M1-K3 | **Supported safe rejection / limited recovery** | `exp9/10` and corrected r17_m6 reproduce the monetary gaps described above; money parser 124–205 / readback 1934–1970. Do not convert approximate/lower/equality/range requirements into an upper cap on a generic answer. |
| M1-K4 | **Partial** | `exp8/11`: wrong price path can spend 28 calls; invalid kind/target/type/unresolved records reject. Validator 780–890 requires integer quantity and verbatim source kind; rejecting `quantity:"1"` or an unrelated kind is justified. COMPILE at 751 does omit the clause-kind enumeration despite `_validate` 884 checking it; fix that prompt/schema mismatch. A compiler that repeats the same error on its repair is not evidence that no bounded repair exists. |
| M1-K5 | **Supported fault outcome; shortcuts not justified** | `ask` 2033–2034 interprets approval including literal Yes to preserve residuals; `exp6` both model failures stop at10/12, both add transport failures stop at6 executed calls. Scalar Yes shortcuts must retain compound/negative/price tails and scope. No instruction here to add inference attempts or relax unknown delivery. |
| M1-K6 | **Behavior supported; blanket retry rejected** | `call` 1894–1899 sets unknown effect for arbitrary buy error; `exp6` stops at12/30. The same public no-effect qualification as M0-K6 applies. Existing positively guaranteed `result_contract` supports known refusal recovery. |
| M1-K7 | **Supported reserve undercount** | `optional_preference` 2247–2268 uses a reserve that omits actual cart reconciliation plus both pre/post-consent refresh stages. `exp12` at11 calls consumes one optional message and ends on the last view; at12 buys. A native 11-call trace without that optional message is feasible. Reserve optional work against concrete pending actions rather than deleting freshness checks. |
| M1-K8 | **Supported dispatch count; cost/optimal batching unresolved** | `read` 1919–1927 calls `describe_offer` sequentially for up to16 children; `exp5b` eight-variant view yields eight relate calls plus compile, 36/72/108 simulated seconds at4/8/12 per dispatch. Each failed interpretation marks that exact key unavailable at1915. Calls may recur after fresh record/epoch changes; do not reuse old semantic evidence as current. Design batch/equivalence trials against actual scoped IDs, not inferred common variant properties. |
| M1-K9 | **Partial; several literal universals false** | Unmapped TF6 market/user payloads are not consumed automatically, but `ingest`1087–1090 **does** support declared store-event paths and `call`1901–1907 declared delivered shopper paths. No quantity slot with quantity>1 correctly refuses misrepresentation (`concrete`956+); no cart_view blocks **required-cart** worlds, not every world (h7 direct worlds buy). Dynamic justification remains unverified as K11. Bind actual runtime capabilities rather than guessing event authority. |
| M1-K10 | **Code observations supported; not all defects** | `unpack`733–748 uses strict json.loads; infer1825 changes/restores the shared proxy's timeout; lazy fields/addenda exist. Repeated addenda or lazy initialization alone are not a failure or independence verdict. JSON-only complete fenced-object tolerance can be assessed separately; keep original inference evidence and thinking/model checks. |

### Wesley material conclusions

| Point | Decision |
| --- | --- |
| R16 and eight fresh nominal forms repaired, zero94 sweep | **Supported for those exact corpora.** Replayed, but the general P0 class is open in both engines, including Kevin's additional forms. |
| Preposed values affect MULTI too | **Supported.** Six per candidate/fact state, inherited in exact controls. Correct prior documentation's scope in the next update. |
| Ask exact withdrawal instead of whole-act meaning | **Accept with explicit authority/liveness contract.** Name each unowned span; never turn old meaning Yes into withdrawal. Keep outside siblings and fresh purchase consent. |
| Money reaches question but natural same-operand answer fails | **Supported** on four actual diagnostic phrases per engine. New handoff is an R10 gain; narrow readback gate is inherited. Accept a scoped answer only after preserving original relation constraints and all operands. |
| Approvals10/12, M0 5direct+5recovered / M1 6+4 | **Supported** by fresh r17_m1 result JSON. Typed natural meaning recovery in r17_m3 is9/12 each, a different experiment; these numbers must not be conflated. |
| Rejection6/6; refusal+need2/4; explained facts0/4 | **Reproduced adapter outcomes.** Explained facts use whole answer quotes with target plastic, not a full independently bound explanation proposition. Positive/contradictory/extra-tail controls are retained. The evidence supports a coverage/liveness gap under that adapter, not unconditional unsafe rejection of every truthful explanation. No introduced R10 regression is shown. |
| Lovely approval restored; earlier reruns only improve | The specific prior restoration is recorded in R10 and the review's finite rerun corpus. This assessment did not rerun all141 historical scripts and does not upgrade it to universal improvement; Kevin's uncovered witnesses remain. |
| Independence metrics | Values are normalized local comparisons, not literal source equality or server duplicate acceptance. The nine normalized helper pairs do not imply identical table and heap controllers. Native specialization tests still pass and current ledger ASTs equal9130718. No implementation homogenization is warranted. |
| Keep M0 | **Unresolved ranking, do not adopt.** There is no matched native competition comparison establishing dominance over M1. |

## Native specialization and inheritance

Compared with exact `9130718`, both entire native ledger classes are
AST-identical: M0 `CandidateTable` and M1 `FrontierLedger`. Both model-policy
classes are AST-identical too. Changes are confined to source ownership/local
role helpers, the bounded initial-money diagnostic handoff and its caller.
The optional acquisition/frontier algorithms themselves did not change in
R10. [lineage.json](lineage.json) lists actual native names, including
`source_obligation` versus `material_instruction`; it does not compare missing
same-name aliases as if `None == None` proved equality.

The fresh 25-case causal replay preserves M0's 11-step explicit ordered winner
gain, ample-budget discovery, and the disclosed **12-step unhinted hidden-need
loss** (C-common selects matte C; current ordered policy selects gloss D before
eliciting that need). This is a real outside-target specialization tradeoff,
not a new R10 regression or proof that hidden needs do not exist. Keep it
visible when selecting a competition niche.

M1 still solves the forced anchored joint chain with bounded combined
propagation/heap work where C-common exhausts its20000 limit. Independent and
near-equal-width cheap-optimum adverse controls still pass; pair support cannot
replace three-way numeric-stock or actual cost proofs. Small preprocessing
overhead remains a disclosed tradeoff. No new meaningful optional-policy
regression was identified in these R11 checks. The fixed96-instance matrix is
still a scripted diagnostic, not a native six-way strategy leaderboard or a
reason to replace M0 with M1.

## Next update plan: explicit phases and acceptance

The following is a plan, not an implemented repair. Use fresh semantic
variants and exact old controls during development, preserve original reviews
and raw outputs, then freeze sources before the next independent review.

### P0: independent source-unit retention and real scoped exits, both engines

- **M0:** change the native `proposal_source_units` / `source_obligation` /
  `retain_source_conditions` / pending-resolution path. **M1:** use its own
  `selection_expression` / `material_instruction` / `retain_instruction` /
  pending-instruction path. Do not port SINGLE's controller or a shared
  optional scheduler into either implementation.
- Account for every local source root, including preposed units, imperative
  objects, indefinite/bare modified nouns, postmodifiers, punctuation/Unicode
  compounds and split sentences. A final purchase verb, `one`, a complete
  model label or empty residual is not ownership of an unknown object.
- Material or unclassified spans keep their original source, exact range,
  dependencies and direction. An already entailed committed field answer can
  own only its actual proposition. Known closed deictic identity/refusal and
  harmless fully owned acts retain their native path.
- For an ambiguous unowned prefix or object, ask an actual **exact scoped
  withdrawal/correction** question or request an informative field/value.
  State retained prior requirements. Yes to whole-act meaning leaves the
  independent span live. Actual Yes to the registered withdrawal question
  withdraws only the named span and never purchases; get new approval for the
  actual revised proposal. Keep siblings before/after/outside the quote.
- Acceptance: both engines × Kevin's11 and20 sets × whole/split/neutral/
  omitted/forged-meaning × empty/contrary/matching/unknown facts; six preposed
  controls; positive deictic identity/harmless assent; genuine refusal;
  original atomic field answers; unobserved appraisal paired with preposed
  value; separate actual withdrawal, No, condition restatement and informative
  answer; independent accessory/delivery/money/quantity tails. Prove no wrong
  purchase and positive completion through truthful new authority. Record any
  previously meaning-only interaction that now needs different authority.
  If a protected positive and required safety contract conflict, report that
  exact conflict rather than weakening a test or hiding it with vocabulary.

### P1: monetary lexer, operator scope and registered answer contract

- Preserve each engine's literal source-debt validation and two-attempt
  metadata-only compile repair. Fix negation composition around the complete
  comparison (`can't/won't/shouldn't ... more than`, negative quantifier over)
  as syntax, not a list of shopping sentences. Preserve genuine lower bounds,
  equality/range, double denial, strictness, approximation and other operands.
- Separate proof of **known original relation** from unresolved relation. The
  registered question must explicitly request the relation of this exact
  source/amount/unit and state that the answer is not purchase permission.
  A complete single-operand same-unit/same-amount answer may resolve an
  actually unresolved relation under that authority; it must not replace a
  proved lower/equality/range or erase another bound. Contradictions or changed
  amount/unit need exact correction authority. Unsupported lower/range modes
  remain debt rather than being squeezed into the upper-budget structure.
- Retain exact verbatim monetary spans and tokenize prefix/suffix literal
  units and grouped numerals without implicit symbol-to-currency conversion.
  Ambiguous grouping or absent unit identity needs bounded clarification,
  not guessed formatting or an accepted inclusive default. The request money
  lexer and observed catalog number-format contract are different evidence.
- Acceptance per engine: original four diagnostic phrases; Max/budget and
  contracted-negation forms; under/at-most exact boundary; numeric-prefix and
  unit-prefix forms; literal currency symbols; grouped/ambiguous numerals;
  different currencies; lower/equality/range/approximate originals; multiple
  bounds and voucher/reference operands; unrelated property/message counts;
  natural whole relation, bare relation, explicit Replace, bare Yes, wrong
  unit/amount, extra instruction and stale answer. Show positive ordinary
  compile→diagnostic→actual clarification→fresh purchase; preserve all old
  dishonest fixed-complete zero-call rejection controls. No extra inference
  attempts, question allowance, Sonnet budget or paid calls.

### P1: trustworthy observed protocol binding and concrete finishing reserve

- Check compiled row/ID/price/unit/stock routes against the **first actual
  observation**. A route mismatch becomes a typed local binding problem, not
  proof of no offers or out-of-stock. Use a narrowly bounded correction with
  exact observed paths/types and frozen original semantic request/actions.
  Never replace unknown stock/unit with guessed truth or remap a price into
  another component. Keep a working verified candidate independent from an
  unrelated malformed listing. Supply M1's complete allowed clause kinds and
  targets in its compile prompt; do not accept malformed quantity/types.
- Unwrap shopper envelopes only through a bound trustworthy tool-response
  structure. Preserve the full raw observation and every unowned text leaf.
  A unique actual reply plus proven transport metadata should not create
  shopper debt. Conflicting reply fields, unknown substantive text, seller
  notices or missing reply stay unresolved. `sent:true` is not approval; a
  later separately delivered shopper message requires its actual authoritative
  event path. No arbitrary recursive search for a convenient Yes.
- M0 `reserve` and M1's native reserve calculations must enumerate remaining
  physical cart reads/removals/additions, quote, selection refresh before and
  after consent, due procedure dependencies, exact future message allowance,
  terminal action and actual quote validity. Deduplicate only when the same
  current evidence legitimately satisfies the next stage. Do not remove
  freshness gates to meet the review's asserted shorter trace. Keep a
  required hidden/source question ahead of optional economy.
- Acceptance: clean string/reply-only/metadata pairs and conflicting-text
  controls; wrong compiled rows/stock/unit/price with a correct source-bound
  repair versus repeated bad repair; variant parent/child separation;
  max_steps sweeps with actual representable single/multi-line purchase
  schemas, cart and approval phases, stock/price changes on add/message,
  expiring quotes, required questions and no preference. At11 steps the M1
  optional question must not consume a demonstrably needed finishing step.
  Re-run M0 ordered acquisition/ample hidden-need and M1 joint-work witnesses
  so this repair does not turn both candidates into general optimizers.

### P1/P2: bounded operation/recovery improvements, conditional on evidence

- Fix M0 description effect parsing around the actual principal operation
  and matching fixed arguments; subordinate references to ordering/cart/user
  communication do not change a read's effect. Preserve genuine compound
  effect/shared-tool modes and forbid a compiler label from hiding mutation.
  Add read-positive and terminal/cart-negative adversarial pairs.
- Classify explicit public validation errors or positively guaranteed refusal
  records as no-effect only when their actual contract applies. Refresh and
  reacquire consent before a different purchase after known rejection.
  Preserve unknown effect after ambiguous order errors/lost delivery. Retry
  the **same** transport envelope only within a declared finite time/attempt
  allowance; no different-order replay or unbounded retry loop.
- Reproduce M0's presently untriggered rebind exception before repairing it.
  A failure local to an offer may leave that exact source pending and continue
  to another verified offer; never catch broad validation/model/cost errors as
  harmless listing failures. For M1, evaluate bounded batched per-variant
  extraction only with distinct actual ID/SKU/source/epoch ownership and
  incomplete-child controls; measure dispatches and deadlines, not just heap
  visits. Preserve native forced-domain work accounting and unknown support.
- Strictly complete JSON fence tolerance, selected-evidence justification
  capability and sanctioned served-model alias formats are lower-priority
  proposals requiring their own actual interface evidence and negative
  controls. Preserve original envelopes, model identity, thinking checks,
  billing and the approved `InferenceModelPolicy` AST/caps. A hypothetical
  provider echo does not authorize identity relaxation. No broad partial
  compile rescue or requirement deletion is part of this phase.

### Policy boundary and final verification

Add recorded top-k shapes as explicit regression worlds, alongside genuine
enumeration and shopper-scoped stopping worlds. Global cheapest/Pareto,
preferred-tier infeasibility and global decline must not be certified from
top-k exhaustion or deadline. If the shopper truly scopes a task to retrieved
inventory, represent and validate that scope separately; it is not the same
global objective. Keep a safe incomplete outcome visible when no such proof
or authority exists. Root owns the cross-family policy decision.

For implementation acceptance: freeze exact per-source/fixture hashes; run
new native paired cases, affected old money/ownership/protocol/reserve cases,
the complete MULTI source family and specialization/parity controls. Then the
root must build from committed inputs and run the complete artifact suite
without filtering or weakening assertions. The only planned expectation
migration is the explicitly documented SINGLE same-operand money control and
identity selectors in the [combined update plan](../../six-candidate-r11-update-plan.md);
there is no other authorized weakening. No test is changed in this assessment.
Check all six model ASTs,
source/artifact equality, strict sizes,15 structural pairs, immutable review
history and original-file preservation. Keep intermediate failures and
causal/adverse results separate. No live result, future model accuracy,
duplicate-check acceptance or competition promotion follows from these
offline passes.

## Preservation

[verification.json](verification.json) and [seal.stdout](seal.stdout) verify
**8377 existing tracked files unchanged**, including both reviewed sources,
all old tests/reviews/probes/raw outputs, controls, bases, artifacts and
winners. Only this new assessment directory was written. No network request,
paid inference, practice run, wallet action, submission, build, commit or
external message occurred.
