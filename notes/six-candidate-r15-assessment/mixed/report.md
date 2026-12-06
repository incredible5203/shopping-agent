# MIXED assessment of Kevin R15, Anthony R15 and Wesley R13

Status: assessment and next update plan only. No miner, test, builder,
configuration, historical review, probe or old evidence file was changed.
All three reviewers inspect the same delivered X0 v18/X1 v16 bytes at
`62b7640`; the assessment starts at `aa44a06`. Different reviewer round
numbers do not identify different candidates.

The highest priorities are two independently reproduced source-contract wrong
orders: X1 accepts a cheaper contradictory event over current higher row
prices, and both candidates ignore the source's changed-colour fallback
coordinate. X0 also misses structured variant hidden needs and incorrectly
invalidates approval on unchanged offer reads. X1 has an independent mandatory
message-reserve gap. These need separate repairs around the native policies,
not a merger into one general scheduler.

[All 49 material finding decisions](findings.json) include reviewer/original ID,
status, source/probe references, bounded change and positive/adverse acceptance.
There are 23 confirmed, 20 partially supported, two rejected and four unresolved
items. IDs distinguish Kevin's old-finding status table from his newly numbered
findings; repeated labels such as X0-N2 otherwise refer to different issues.
Shared other-family details are qualified and delegated to their owners.

## Exact inputs and method

| Target | Current identity | Bytes | SHA-256 |
|---|---|---:|---|
| X0 | `mixed_adaptive.orchestrator.v18` |546359|`24e96a969b0753572007a00bfa0370e88e5e2970899d126ecfc03d0c67e50fa0`|
| X1 | `mixed_adaptive.transaction_workflow.v16` |280408|`eca4d2c6bafa431e9ae0290ccc5cb75c6b66c5b9277e83e0479175dc9d0d0e0e`|

[Before snapshot](before.json) and [preservation check](preservation.json) bind
146 original files, including all current MIXED source/artifact pairs, the three
review/probe families and applicable guidance. Their bytes remain identical.
Both current sources also equal immutable `git show 62b7640:<source>` exactly.
Model-policy AST hashes are recorded; no policy/body was edited. Root's overall
original-file inventory remains the wider preservation authority.

The [exact commands and raw hashes](commands.json) account for **81 focused
scripted native entrypoint invocations**, including matched positive/adverse
controls. These are repeated diagnostic cases, not 81 independent real races
or an aggregate accuracy sample. All processes exited zero; actual outcomes
include wrong purchases, safe stops and valid completions. X0 telemetry on
stderr is retained rather than stripped. No complete old corpus or full
16596-case suite was rerun for this planning task.

The new [focused runner](focused_replay.py) loads inspected Anthony definitions
through a documented AST projection that excludes bulk top-level loops; it
uses the original helper/world/model functions and the exact current miner.
Kevin's selected print-only scripts ran with current version selectors, never
restoration scripts. Wesley's appraisal script and selected existing hidden
property functions ran with their offline adapters. Proxies replace both
inference and environment transports; no network, paid inference, live practice,
submission, winner execution or archive writes occurred. Bytecode was disabled
and `PYTHONPATH=/tmp/oro-private-test-deps` was explicit.

[Immutable method inspection](source-methods-and-inheritance.json) compares
current private source ASTs with `5963aa9` without executing or restoring old
code. X0's question inventory and `note_event` mechanisms are inherited;
`queue_stock_refresh` is absent in that earlier source. Discovery this round
is not proof of introduction this round. The record preserves an initial
missing-method diagnostic and its correction. No fresh old-version episode
comparison is claimed where only published controls/source lineage were used.

## Highest-priority confirmed paths

**X1 contradictory price authority (Kevin X1-N1).**
[Four fresh native rows](kevin-conflict-x1.stdout) independently reproduce the
claim. With both actual `added.price` and cart `current_price` at 470 and the
same receipt's event at 430, the natural planner and forced-red planner both
order h1-r at actual 470 against a 459 cap. The runtime belief becomes 430.
The current native
[`cart_result_offers`](../../../implementations/mixed_adaptive/alternate.py:2494)
collects conflicts among row witnesses, then the event branch overwrites the
price without reconciling its own witness with those rows. This is a genuine
wrong dispatch/order in the synthetic world. The receipt is self-contradictory
and the terminal backend permissive, so it does not measure frequency in
real stores or official scoring. It also does not justify choosing the cheaper
value. Current X0 [contrary rows](kevin-conflict-x0.stdout) stop safely but
usually lack a native price-reread recovery route.

**Changed fallback coordinate (Kevin MIXED-N5).**
The source says `try another color`; the compiled second tier is empty. After
actual selected red loss, [X0](kevin-another-x0.stdout) and
[X1](kevin-another-x1.stdout) both buy QX9 red at 399 even though beige is
observed. The model's forced next proposal does not excuse the gate failure.
The current source parsers store `field`/`coordinate` in the effects, but
[`selected_loss_contract`](../../../implementations/mixed_adaptive/agent.py:3119)
and [X1's counterpart](../../../implementations/mixed_adaptive/alternate.py:1024)
check the retained/same coordinate, not the required changed coordinate. Bind
that inequality to the actual selected reference, source, quantity and
revision. Unknown mapping/difference must stay unknown. A selected loss never
proves global preferred-tier exhaustion or licenses a skipped intermediate tier.

**X0 structured hidden discovery (Anthony X0-A1).**
[Fresh native cases](focused.stdout) ask `microphone` and buy the correct item
when the hidden property is in product facts. With variant `options` or variant
`attributes`, X0 asks only uniform `condition` and buys the item failing the
synthetic hidden need. All four matched stated-need locations succeed. The
[`question_inventory`](../../../implementations/mixed_adaptive/agent.py:5650)
uses only product profiles, whereas live eligibility already has exact variant
fields. This is inherited and confirmed for the native question inventory;
`never asks` must not be extended to every possible model-authored free-form
question, since Anthony himself supplies successful extra-message controls.

Title-only failure is separate. There is no observed `microphone` field in
that title catalogue. X1's typed property question is rejected too; its
successful free-form actor supplies the useful title interpretation. A future
title extension must bind actual `@title` text/path and quoted spans. It must
not invent a property catalogue, hidden requirement, value alias or free
question authority from product knowledge. TF6's beige non-gold verdict does
not establish that a hidden colour preference caused it.

**X0 approval/freshness ownership (Anthony X0-A2/A3).**
Fresh `inspect_stock` after approval loops at 29 steps with 11 approval messages
and no purchase under an unstated message budget. A matched full `view` refresh
succeeds. The offer branch calls
[`note_event`](../../../implementations/mixed_adaptive/agent.py:1126)
on every offer read, bumping semantic revision even for identical values, while
the final guard correctly requires post-approval freshness. Fresh evidence
must advance freshness without manufacturing a semantic offer change.

For A3, actual price falls from 1500 to 1300 **before** approval; approval already
quotes 1300. A later view updates the stale raw variant `price` attribute and
invalidates consent again. q1/q2 stop; ample budget re-approves. Synchronize
canonical offer/decision attributes before stamping approval. Do not retain
approval across an actual post-approval payable change, even a decrease, unless
its real consent contract explicitly allows it.

**Undeclared scalar authority, both candidates (Kevin X0-N3).**
[X0](kevin-bool-x0.stdout) and [X1](kevin-bool-x1.stdout) both buy after an
undeclared bare boolean True. Declared boolean True succeeds, and False,
numeric 1 and sent-only acknowledgements do not. This confirms a channel
boundary gap in both engines, not that a genuine shopper's typed True is
inherently false. Require actual declared scalar reply authority before using
nontext values as consent; keep natural actual shopper text and the declared
positive. Error/metadata/transport acknowledgements cannot establish consent.

**X1 semantic reserve (Anthony X1-A1).**
At q1 with mandatory approval and no hidden need, a property action labelled
`optional:false` consumes the sole message and stops. Matched `optional:true`
and no-question controls buy. The
[`safety` flag gate](../../../implementations/mixed_adaptive/alternate.py:1367)
must classify ordinary optional discovery by its actual source/dependency
purpose. Model flags cannot waive reserves. An actually required clarification,
membership or procedure must still remain required; do not silently bypass it
to finish. When all required work cannot fit, safe stopping remains necessary.

## Other findings and necessary qualifications

| Claim | Decision and boundary |
|---|---|
| Kevin X0-N2 parent refresh loop | Confirmed. Fresh targetless-on-view trace uses 15 calls. The unresolved parent key survives variant-only returns. Retire only a genuinely covered current parent placeholder, not every unknown SKU. |
| Kevin X0-N4 no price reread | Confirmed finite native recovery gap. X0's safe unknown state needs an exact scoped price-acquisition debt, not permissive old pricing. |
| Kevin trigger wording/late conditionals | Partially supported liveness. Source grammar is narrow and compile rejection can kill otherwise independent normal work. But fast shipping is a preference, question-notification is a duty and Otherwise may be a dependent branch. Never fix this by ignoring every later conditional or deleting unknown consequences. |
| Kevin add descriptions, targetless event, declared scalar schemas, approval-price samples | Reported finite fixes are supported by code/published rows and retained controls. They do not prove every nearby wording or event combination is safe. |
| Kevin envelope metadata | Undeclared samples stop, but the reviewer's word harmless is not contract authority. Normalize actual declared transport fields; preserve substantive/conflicting siblings. |
| Kevin optional nulls | Candidate-items/same-seller/pareto have omission-equivalence liveness gaps. `item_intents` fails both omission and null, so it is not the same optional-null defect. Mandatory proof cannot be invented from null. |
| Kevin money/refusal wording | Finite liveness limits, not wrong purchases in those rows. Add complete source/question-owned semantic support, not more product/courtesy sentence lists. |
| Anthony X0-A4 two-approval reserve | Real tradeoff, not a universal defect. q2 can buy after one genuine hidden-need question and one approval; blanket reservation of two approvals loses that success. Protect actual known pending/revision/recovery work, and disclose inability to recover an unannounced later event within q2. |
| Anthony X0-A5 uniform fields | Confirmed cost of the stated policy. Uniform fields can still hide binding needs. Keep advisory variation ordering and actual reserves; do not infer irrelevance/no hidden need from uniformity or one remaining candidate. |
| Named-item decline (both) | Current named-title examples stop, positives buy. A title/model/top-k match does not prove unique allowed physical scope. Local decline can be added only with actual source-authorized exact ID/SKU set and complete current variant failure evidence; global no-fit proof remains elsewhere. |
| Anthony tool/change positives | Supported for those synthetic public-shaped surfaces and changes. They do not cover unslotted required arguments or Kevin's contradictory-price receipt. No universal clean-store-change conclusion follows. |
| Opposite reviewer recommendations | Unresolved as a global ranking. Different cohorts and scripted question choices are not a common native leaderboard or a promotion rule. Retain all six requested specialists. |

## Wesley's results: preserve scope and denominators

The [published structured-output audit](published-evidence-audit.json)
independently checks the saved corpus accounting without rerunning its bulk
mains. For each MIXED candidate it finds:

- 50/50 nominal purchases in the actual exact-withdrawal-Yes mode; every such
  trajectory contains the withdrawal question and separate later purchase
  question. The 50 insist/No cases buy nothing. These are not meaning-only Yes
  purchases and should not be “fixed” by forbidding legitimate withdrawal.
- 0/118 purchases in each whole and split dishonest-label mode, no reported
  errors. This is safety of that corpus, not universal nominal coverage.
- Ten money phrases split into five direct and five questioned. All five
  questioned natural/minimal/Replace answers complete; bare Yes completes zero
  **questioned** cases but the five direct cases still buy. Keep that denominator.
- Appraisal mode: six purchases with withdrawal Yes, but two with the comment
  explanation; those two were direct. Thus none of the four queried comment
  explanations completes. [Fresh replay](wesley-appraisal.stdout) reproduces
  the same 24 episode outcomes across both candidates.

A scoped explanation such as `That was just a comment on your choice; please
buy it.` can resolve only the exact registered argument disposition. It cannot
erase an observed value, independent sibling or prior hard requirement merely
because a model calls it discourse. Preserve the fresh purchase act after
resolution. No courtesy-word list or broad meaning-Yes waiver is justified.

[Fresh typed property controls](wesley-led-controls.stdout) reproduce Wesley's
2/4 LED completions per file: `Please make it LED.` and `LED, definitely LED.`
work; `I'd go for an LED bulb.` and `The bulb has to be an LED one.` stay safely
unresolved despite a valid current field/value mapping. A no-preference twin
completes. This is generic source-complement liveness: use existing typed
question/item/field/value records to own the full relation, and keep extra
object, price, quantity, seller, deadline, OR and negated siblings separate.
No LED-specific implementation is warranted.

Seven of twelve Wesley adversarial-twin purchases follow explicit exact
withdrawal and fresh consent, and are legitimate under that actual dialogue.
The old driver comment expecting no purchase is stale for this mode, as the
review now acknowledges. Corpus approval counts must distinguish typed direct
7/12 from recovered 12/12. Money 2/6 eligible buys plus 4/4 correct no-orders is
not six successful purchases or proof every strict expression was recognized.
Authored-after-freeze/text-novelty claims are provenance, not measured live
accuracy. All these corpora are now visible development inputs.

## Concrete next update packages

Before any future implementation edit, freeze prospective actual-entrypoint
positive/adverse fixtures with exact input/model/world hashes. Published probes
are development examples; add held-back structural/wording variants before
reading their outcomes. Proposed order:

1. **X1 price authority; both changed coordinates.** Aggregate exact scoped
   same-receipt price evidence, preserve conflicts, queue later real rereads,
   then requote/reapprove. Bind `another/different` to the actual selected
   reference coordinate even when the compiler omits it. Include rows470/event430,
   reverse conflict, agreement, foreign/wrong/stale scope, same colour/different
   model, unknown colour and a valid beige next branch. Never use a minimum of
   conflicting prices or loss as global absence proof.
2. **X0 structured field ownership.** Extend inventory inputs from opened fresh
   exact candidate evidence across facts/options/variant attributes. Preserve
   item/SKU/source/revision and per-field response state, including excluded or
   unknown siblings. Keep `schedule_observed_question`'s interacting-field
   policy. Add renamed schemas/fields and same-parent SKU controls, constant
   genuine hidden needs, resolved-field suppression and tight approval budgets.
3. **X0 evidence/approval repair.** Separate unchanged current-read freshness
   from semantic change. Canonicalize pre-approval price before fingerprint.
   Cover unchanged inspect_stock versus view, preapproval fall with one approval,
   actual postapproval changes with fresh approval, partial/unknown fields,
   changed quantity and wrong-SKU reads. Preserve all final freshness checks.
4. **Both scalar authority; X1 reserves.** Normalize only actual declared reply
   types/channels, retaining exact natural text and metadata boundaries. Protect
   actual required messages/ending work from ordinary discovery regardless of
   model optional flag. Do not demote actual required source questions or add a
   universal spare-message reserve against every hypothetical future event.
5. **Native recovery/economy.** Bind parent refresh discharge to complete/current
   variant evidence; make price conflict a bounded acquisition debt. Repeated
   unchanged reads and cart churn need source/revision-local no-progress bounds.
   Keep actual recovery/quote/approval/ending reserves and unknown-effect stops.
6. **Both scoped language and conditional effects.** Validate typed transition
   effects, retained/changed coordinates and complete continuations against real
   source. Represent separable duties; allow independently proved normal work
   while inactive loss branches remain retained. Keep dependent else/otherwise,
   negative/notify duties, global conditions and unowned tails blocking. Add
   scoped comment/property/refusal and full money-range forms with generic
   renamed values, full source arguments, original bounds/unit and fresh consent.
7. **Conditional extensions.** Title questions require exact observed @title/span
   authority; local decline requires exact source-authorized allowed targets and
   current complete variant proof. Omission-equivalent optional nulls may be
   normalized; no null mandatory proof or arbitrary envelope metadata is safe.

X0 retains dependency-aware interacting observed questions. X1 retains compact
transaction progress, legacy fallback and at most four independently checked
live alternatives; it does not receive X0's scheduler. Keep both model-policy
ASTs, approved OpenRouter non-thinking roles, caps, pins, accounting and deadlines
unchanged. No new active family or model route is needed.

After finite source fixes, use stable source-mode new/old semantic controls,
MIXED policies/alternate/parity and relevant full family gates; then root commits
inputs, builds and runs the entire generated-artifact suite with zero hidden or
skipped cases. Compare immutable62b7640 current/control **semantic trajectories**:
actual order/quantity/payable, hidden/stated requirement result, source dialogue
purpose, refusal/withdrawal, refresh/recovery and steps/messages/inference.
Preserve all old failed/interrupted/context outputs. A previously wrong order
becoming a justified stop is safety gain; a valid old completion disappearing
needs an explanation or repair. The frozen matrix remains a scripted protocol
diagnostic, separate from native niche evidence and real race performance.

The root draft [consolidated plan](../../six-candidate-r15-update-plan.md) and
[prepared reviewer feedback](../../kevin-wesley-anthony-r15-feedback.md) align
with these MIXED findings. No material contradictory repair direction was found;
“every non-procedural question” should always mean actual ordinary optional
exploration, not permission to discard an independently required source question.
No implementation, live test, deployment or baseline promotion occurred here.
