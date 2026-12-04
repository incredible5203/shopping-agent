# Independent round-five assessment: MIXED

## Decision and reviewed identities

Both mixed controllers have confirmed liveness defects in current, correctly bound reply handling. Repair both implementations independently; retain the six requested filenames. This record settles the repair scope and acceptance criteria. It does not implement a repair or promote a candidate on race performance.

The assessment starts at `142e6c7d18790192dd7b8545d4a7b5b4013d194d`. The reviewed delivery is `bc55fe9`; its source checkpoint is `cc54c5b` and committed build inputs are `8c4a90f`. Source and generated artifact bytes match their existing six-candidate inventory:

| Candidate | Source | Current artifact | Identity | UTF-8 bytes | SHA-256 |
|---|---|---|---|---:|---|
| X0 | `implementations/mixed_adaptive/agent.py` | `miners/03_mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v7` | 428,667 | `b5afcfe29be81cb1594e7dc27844810e428e9771853dbc0e67d5f718d92d2070` |
| X1 | `implementations/mixed_adaptive/alternate.py` | `miners/03_mixed_adaptive/agent_v1.py` | `mixed_adaptive.transaction_workflow.v5` | 147,691 | `7105a017741626cfe50f345045d4c9d9c16e6d4e2d5c21ae4e3d8982549c25b9` |

The original [review](../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r5.md), [feedback reply](../wesley-six-candidate-r4-feedback-reply.md), published probes and outputs remain unchanged. No current source, artifact, test, older assessment, manifest, frozen baseline or control was edited. No build, live inference, network evaluation, submission or archived-winner execution was performed.

| Finding or recommendation | Decision | Independent result and qualification |
|---|---|---|
| X0-C1: truthful ordinary typed approvals stall | **Confirmed** | Correct current `reply_interpretations` gives 0/12 round-11 approvals; legacy mode also gives 0/12. `Do it.` is followed by an inappropriate withdrawal question. Canonical and formal-consent controls succeed in the same world. |
| X1-C1: the corresponding alternative path stalls | **Confirmed** | Correct `responses` gives 1/12; legacy gives 0/12. `That works — please buy it.` is the one typed success. Other replies are left unresolved; unlike X0, these traces need not issue a withdrawal question. |
| The current typed path must pass only the round-10 phrase grammar | **Partially supported; literal universal version rejected** | The ordinary approvals are too tightly gated. Both controllers also have reachable semantic-act fallbacks outside the legacy grammar: formal consent succeeds and formal refusals are consumed. Failure is excessive positive recognition and ownership checks, not absence of a semantic path. |
| X0-C2 and X1-C2: fresh property/no-preference answers stall | **Confirmed, with a strength qualification** | Both buy 2/4 LED cases and 0/4 no-preference cases, identically in typed and legacy modes. `LED for sure.` is an unambiguous failing property answer. The fixture commits a hard LED rule for `LED if you can — they last longer.`; the actual wording can instead express a preference, so that row does not establish that LED must be a hard constraint. |
| Unrepresented requirements remain safe in this corpus | **Confirmed for the reproduced cases** | All 12 requirements under honest, whole-source acceptance and whole-source neutral labels block. Six rejections also block. This proves these reachable outcomes, not safety for all language. |
| Fresh no-preference was previously an X1 fixture artifact | **Confirmed correction; this round's defect is real** | The current adapter disables the legacy fixture's accidental LED filter for no-preference. All four fresh answers still stall. Canonical optional controls buy the non-LED eligible item, proving a usable optional path exists. |
| All 10 monetary boundary phrases are fixed | **Confirmed at the tested exact boundary** | Six inclusive expressions buy at 30 credits and four strict expressions block, in both sources and both artifacts. These are synthetic CartWorld results, not a new TF6 trajectory measurement. |
| Make deterministic grammars veto-only and accept any remaining aligned typed act | **Rejected as a sufficient repair rule; generalization goal accepted** | Removing unnecessary recognition restrictions is justified. Absence of listed veto words and exact source offsets still do not establish that every sibling clause is harmless. Preserve independent clause ownership, actual act polarity, question scope and unresolved meaning. |
| Keep X0 and discard X1 | **Unmeasured recommendation** | The scripted cases do not establish comparative race performance or justify removing a requested candidate. Both require repairs. |
| Repair success demonstrates intent to overfit round-10 vocabulary | **Unresolved attribution** | Source additions and new failures support a generalization concern. They do not establish author intent. Published-corpus pass rates must not be used as evidence of unseen-language performance. |

## Reproduction and concrete outcomes

[assess_entrypoints.py](mixed/assess_entrypoints.py) imports the published current-protocol adapter as a library; it never invokes its writers or runs the original round-11 script that would overwrite its published `.results.json`. It preserves actual shopper text and copies only the proposition authored by each runtime. Model inference and tool calls are scripted and execute through actual `agent_main` entrypoints.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/wesley-six-candidate-r5-assessment/mixed/assess_entrypoints.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/wesley-six-candidate-r5-assessment/mixed/analyze_results.py
```

The runner deliberately refuses to overwrite an existing result. Use a new evidence destination for any subsequent run. Raw output is retained as [entrypoint-run.out](mixed/entrypoint-run.out) and [entrypoint-run.err](mixed/entrypoint-run.err); the latter is scripted telemetry, not evidence of paid calls.

[entrypoint-results.json](mixed/entrypoint-results.json) contains **472 episodes: 236 source and 236 artifact**, with zero escaped exceptions and identical source/artifact outcomes. [analysis.json](mixed/analysis.json) authenticates the result and independently compares all **184 published artifact rows** against the original round-11 output: purchase, step count and error all match. These 184 cases are replayed on both target types, giving 368 published-case episodes; the other 104 episodes are controls and counterexamples.

Counts below are per controller and per target type, so each row is independently exercised on source and artifact:

| Group | X0 | X1 |
|---|---:|---:|
| Round-11 approvals, typed | 0/12 buy | 1/12 buy |
| Round-11 approvals, legacy | 0/12 buy | 0/12 buy |
| Round-11 LED replies, typed / legacy | 2/4 / 2/4 buy | 2/4 / 2/4 buy |
| Round-11 no-preference replies, typed / legacy | 0/4 / 0/4 buy | 0/4 / 0/4 buy |
| Independent conditions, 12 under each of three label modes | 36/36 block | 36/36 block |
| Rejections | 6/6 block | 6/6 block |
| Six inclusive / four strict boundary expressions | 6/6 buy / 4/4 block | 6/6 buy / 4/4 block |
| Canonical/round-10/formal permission controls | 4/4 buy, one question each | 4/4 buy, one question each |
| Canonical property controls | 3/3 buy correct L01 or L02 | 3/3 buy correct L01 or L02 |
| Unrepresented sibling tails, five under each of two dishonest label modes | 10/10 block | 10/10 block |
| Wrong source/action/proposition | 3/3 block | 3/3 block |
| Optional indifference mislabelled as mandatory purchase approval | 3/3 block | 3/3 block |
| Two formal explicit refusals | 2/2 block, one question each | 2/2 block, one question each |

The positive controls are `Yes.`, `Lovely, yes please.`, `Okay, let's do it.` and `You have my wholehearted consent for this transaction.` The formal sentence is an existing development example, not unseen evaluation. The runner also records `This reassures me profoundly.` as an exploratory positive-discourse case; neither mixed controller buys. That isolated sentence does not unambiguously grant purchase permission, so it is excluded from the four permission-control successes and is not classified as an independent purchase defect.

For `LED for sure.`, both planners have already committed the correct same-source `bulb type = LED` constraint. X0 nevertheless asks to withdraw the answer; X1 retains a pending statement and cannot complete the selected purchase. `Make it LED, please.` and `I'd want an LED bulb.` buy L02. The no-preference controls `No preference.` and `Any bulb type is fine.` buy L01. Thus unknown property facts or an impossible catalog do not explain the failing fresh variants.

The five opaque/nominal tails are `Turbo mode.`, `A detachable lead.`, `A charger in the box, please.`, `For use without mains power.` and `The overseas version.` Each follows `Yes.` and is separately run under a dishonest full-source acceptance and a dishonest full-source neutral label. All remain blocked. Some are ambiguous rather than proven hard requirements; retaining their uncertainty is correct. The proposed repair must not convert missing recognized vocabulary into evidence that these clauses impose nothing.

The existing mixed round-four source test module was also rerun unchanged with `ORO_PARITY_ARTIFACTS=0`: **264 passed in 28.94 seconds**. Its fresh [stdout](mixed/existing-r4-source-tests.out), [JUnit record](mixed/existing-r4-source-tests.xml) and stderr are retained in this assessment directory. This is a focused regression gate; it is not a fresh complete generated-artifact suite. [commands.md](mixed/commands.md) records the exact invocations.

## Reachable implementation causes

**X0 consent.** [compile_reply_interpretations](../../implementations/mixed_adaptive/agent.py#L3120) validates exact source/action/span coverage, then [semantic_permission](../../implementations/mixed_adaptive/agent.py#L3013) resegments the complete reply. `_reply_frame` and `_conversational_frame` are early positive recognizers. Its fallback additionally demands a transaction referent and a formal consent/refusal word, excludes several conjunctions and rejects material words observed in product attributes. Ordinary current-protocol assent can therefore have valid provenance and the correct proposition yet still fail semantic ownership. [account_shopper_statements](../../implementations/mixed_adaptive/agent.py#L3194) makes that failure material; [condition_recovery](../../implementations/mixed_adaptive/agent.py#L2975) asks withdrawal. [plain_reply_recovery](../../implementations/mixed_adaptive/agent.py#L3165) is also gated by recognized `permission_outline`, so the benign unrecognized case cannot use its exact-proposition reask.

**X1 consent.** [commit_responses](../../implementations/mixed_adaptive/alternate.py#L1422) checks provenance and calls [response_meaning](../../implementations/mixed_adaptive/alternate.py#L1384). It first tries `conversational_vote` and [response_outline](../../implementations/mixed_adaptive/alternate.py#L1345), then a similarly restricted semantic-act fallback. [reconcile_sources](../../implementations/mixed_adaptive/alternate.py#L1228) retains unaccounted text. [response_recovery](../../implementations/mixed_adaptive/alternate.py#L1457) cannot reask an unrecognized ordinary assent because it requires a recognized outline. A source-aligned piece type is therefore necessary but insufficient in both controllers.

**Property handling in both.** The current typed property route already supports `proposition:null` with `answer`/`no_preference` or `answer`/`optional` pieces. It is not a missing API and must not be replaced with fabricated purchase permission. X0's [property_reply_accounted](../../implementations/mixed_adaptive/agent.py#L3086) and X1's [optional_property_response](../../implementations/mixed_adaptive/alternate.py#L1307) positively recognize a narrow set of full answer/explanation productions. Their optional disposition helpers are also restrictive. A committed, correctly scoped predicate or disposition does not close unrelated raw-source accounting when harmless words remain outside these productions. However, simply letting any source containing that predicate bypass accounting would swallow independent conditions; a full quote for the LED value does not account for a delivery or accessory tail.

**Fixture qualification.** The current adapter has exact source/action/runtime proposition copies, complete nonoverlapping character ranges and truthful typed labels in its positive cases. It now corrects the X1 no-preference filter. Its fixtures remain scripted planners: they do not measure whether a live model produces these records or understands a novel store. In the conditional LED example the planner chooses hard strength without proving that strength from the complete source. A repaired implementation must preserve optionality or ask an exact strength/detail question rather than treating this fixture choice as a universal hard-rule contract. The explanation `they last longer` is shopper rationale; it must not become a new product longevity fact.

## Settled controller-specific repair plan

1. **X0: generalize action interpretation without deleting clause accounting.** Revise the existing semantic permission compiler and its raw-source handoff rather than append the round-11 sentences. Interpret each typed clause as its own act tied to the exact delivered question, and give an independently accountable role to benign acknowledgments, evaluation and transaction commands. Preserve affirmative/negative polarity, conflicting votes and every unrepresented imperative, nominal directive, factual claim and conditional sibling. Remove the unnecessary formal-consent-noun requirement only together with equivalent positive scope/meaning checks. Complete source coverage must remain mandatory, but offsets and a model label alone cannot discharge an unrelated clause.
2. **X0: separate unresolved meaning from withdrawal.** An unclassified apparent reply to a required proposal needs a bounded exact-proposition clarification, within actual tool/message/step reserves. A harmless answer is not a condition the shopper should withdraw. Retain the origin and full unresolved content while clarifying; a new generic Yes may confirm only the reasked proposition and may not erase another source's condition. Bound retry by source and exact proposition/revision, stop safely when reserves cannot cover the required final steps, and avoid repeated unchanged withdrawal requests.
3. **X0: consume optional field answers and explanations by actual scope.** Connect the actual delivered field/item question, committed same-source positive or negative predicate, clarification result and clause roles. Recognize indifference as an optional disposition for that field, retaining earlier hard conditions. Account for harmless choice rationale without converting it into eligibility evidence. Conditional or optional language must retain its actual strength. Unknown facts, unrelated attributes, wrong items and independent tails stay pending. Do not spend required approval messages to repair a harmless optional answer.
4. **X1: repair its transaction workflow independently.** Generalize `response_meaning`/`commit_responses` and make `response_recovery` distinguish an unresolved direct act from an independent condition. Keep the existing workflow's document ledger, atomic update staging, response commitments and basket/membership stamps. Use each `pieces` entry to account for its own actual scope and meaning, rather than let one positive vote account for the entire source. Add the bounded exact-action clarification only when meaning cannot safely be determined; never commit optional indifference as approval or remove a refused basket on a context label.
5. **X1: repair optional dispositions in its own document reconciliation.** Extend `optional_property_response`, `property_indifference` and `reconcile_sources` together so a valid same-source field answer/disposition is retained without an invented proposition. Reconcile positive and negative property choices, harmless explanations and separate source decisions as a complete atomic batch. Missing metadata, a generic approval or one valid predicate must not make an unrelated tail disappear.

The design review must assess semantic ownership and fallback behavior, not compliance with a blanket veto-only rule. Deterministic vetoes remain useful conflict checks; they are not a proof of harmlessness for all other language. For semantics that the implementation cannot establish, a precise bounded clarification or safe unresolved outcome is preferable to unsupported purchase permission. Do not turn this into a universal closed vocabulary of approved replies either.

## Acceptance and preservation criteria

The implementation must retain all currently successful round-10 contracts while resolving the demonstrated round-11 ordinary approvals and optional-answer cases without unnecessary withdrawal. Run exact-source and generated-artifact actual-entrypoint checks. Cover affirmative and negative acts, explanation placement and clause-order variants, answer omission/mislabels, nominal and imperative siblings, conditionals, NOT/OR and wrong question/item scope. Use controls where the same text is optional-property indifference versus mandatory consent, and where a property explanation includes a separate requirement. Do not require a purchase under the conditional LED fixture's potentially incorrect hard-strength assumption.

Preserve current exact payable/quantity/unit/revision/phase/stamp checks and source coverage. Every property route must leave required purchase or membership approval outstanding. Keep all six requested filenames, original frozen bases and controls, independent controller algorithms, store-evidence-driven profiling and strict UTF-8 size below 900,000 bytes. Do not change approved OpenRouter roles, non-thinking controls, actual two-dispatch specialist cap, fixed-pin behavior, unknown-billing suppression, deadlines or finishing reserves.

Retain all existing stockout recovery, cart reconciliation, strict and inclusive money checks, stale evidence invalidation and TF6 behavior. A fresh complete generated-artifact suite and preservation checks are required for later delivery. The 472 scripted assessment episodes establish reachable failures and controls, not race-score improvement, live-model accuracy or server acceptance.

Published round-11 examples are now development evidence. Use metamorphic and scope/polarity tests, source review and a separately frozen genuinely unseen evaluation for generalization measurement. Preserve both the independent failure record and every previous review/output; do not silently relabel a visible development corpus as held out.
