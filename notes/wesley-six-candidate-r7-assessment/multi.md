# Independent assessment of Wesley's seventh MULTI review

Assessment and update planning only. No miner source, generated submission,
test, builder, registry, history or prior evidence has been changed. The new
wrong-purchase finding is confirmed and takes priority over completion work.
The proposed repair must change local semantic ownership and coverage; another
word list or a return to the closed courtesy grammar is not a settled repair.

## Reviewed bytes and safe reproduction

Starting checkout: `6a94e86`. Reviewed delivery: `ec62c34`, sources `02b008e`,
committed build inputs `3b3860e`. Current sources and artifacts are byte equal:

| Source / generated target | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| `implementations/multi_optimizer/agent.py` / `miners/02_multi_optimizer/agent.py` | `multi_optimizer.constraint_table.v9` | 268398 | `33d7f389c7136e22dabd410564611e8a70d9f7487c007ace79a5e099dc84bd3b` |
| `implementations/multi_optimizer/alternate.py` / `miners/02_multi_optimizer/agent_v1.py` | `multi_optimizer.basket_frontier.v7` | 183751 | `f649243a44b46b86c70a46406b3e187fd28532ca7c94b88a8c4ab09ace441dd0` |

[Current input witnesses](multi/current-inputs.json) and
[v8 Git witnesses](multi/v8-inputs.json) identify the exact inputs. The v8
comparison is primary v8 **and alternate v6**, rather than both identities
being v8. Only those two earlier local candidates were extracted to `/tmp`;
no archived winner was imported or executed.

All entrypoint runs use scripted inference and synthetic offline tool worlds,
with `PYTHONPATH=/tmp/oro-private-test-deps`, `PYTHONDONTWRITEBYTECODE=1` and
`ORO_PARITY_ARTIFACTS=1`. No network, paid/live inference, wallet, practice,
submission or build occurred. The actual generated `run_episode` paths are
executed. Equal source bytes establish identity, not an additional independent
source run.

The generic probes README says scripts never write repository files. Its claim
does not hold for R12/R13 M1: both end with `write_text` to an old results file.
[The replay wrapper](multi/replay.py) checks and removes only that final AST
statement, keeps the original `__file__` for imports, and saves all stdout and
results under this new directory. Its metadata records the exact removed
writer and original script hash. Imported modules were checked for active
writers before execution; the older assessment's writer is behind `main()`.
Original probes, original saved stdout and results remain unchanged.

## Findings and decisions

Counts below are **per implementation**, with identical M0/M1 outcomes.

| Claim | Decision | Independent evidence and correct scope |
|---|---|---|
| R12 completion repairs work | Confirmed for the replayed corpus | Approvals 12/12 directly; refusals 6/6 reach B; refusal plus need 4/4 both unlimited and with three messages; explained facts 2/2 under NOT(eq) and 2/2 flat-ne; money 10/10. |
| R13 whole-reply `answer` clears four real requirements | Confirmed | 4/13 purchases, all after **one** shopper message. No later correction, withdrawal or additional consent exists in these failures. |
| v8 bought on none of those 13 replies | Confirmed as a finite comparison | Exact `6a2e845` M0/M1 artifacts buy on 0/13 each with the same current adapter. This does not justify restoring the old grammar, which also blocked valid acts. |
| Four synonym/imperative pairs expose the audit | Confirmed, local semantic pairs | Listed forms block 4/4; paired forms buy 4/4. Some transformations are multiword, not literally one-word substitutions. Both members remain a real condition/directive in the live proposal context. |
| R13 approvals complete 5/12 | Confirmed | Five buy A directly with one message. Seven stop after an unnecessary requirement-detail question; none recovers under the fixture's generic `Yes.` follow-up. |
| Six approval fragments are rejected by the audit; one neutral explanation remains uncovered | Confirmed | The six listed audit rules are reachable. The seventh reply's neutral `that one looks perfect for what I need` is not covered even though its two answer acts are accepted. |
| R13 refusals reach B in 4/6 | Confirmed | `Not quite what I'm looking for, so no` and `That's a no from me` are retained as invented requirement residues. They stop safely; this is a completion defect, not purchase of a rejected A. |
| R13 refusal plus need completes 2/4, also at three messages | Partially supported | Raw outcomes are exactly 2/4. The prefer-first adapter omits the actual refusal suffix and hardens a preference. Correcting both still stops, establishing a completion defect under a valid soft interpretation without endorsing those fixture premises. |
| NOT(eq) and flat-ne explained facts are fixed | Confirmed for the published cases | R13 held-out facts pass 2/2 per Boolean shape, with positive controls passing and contradictory-vote/independent-tail controls blocking. No evidence supports changing Boolean NOT or the optimizer. |
| `not going over 459 PHP` is mishandled | Confirmed, safe failure | 9/10 R13 phrases complete correctly. This inclusive upper bound stops both agents at compile, before any tool call; M1 reports a lower-limit error. |
| One deny list fully explains both safety and completion problems | Partially supported | Negative filters are central, but anchor, nominal-assertion, deictic and legacy-expression guards also reject valid acts; neutral/source-coverage and committed-update ownership paths matter too. A single deleted list is not a complete repair. |
| Split fragments and positively classify them | Direction supported; sufficiency rejected | Both sources already split event quotes. Split dishonest `answer` labels still buy on 4/12 R13 conditions. Local ownership must be validated independently of inherited event labels; splitting alone or a same-call witness cannot prove harmlessness. |
| Consume a proposal-bound neutral clause unless it has a value/requirement | Qualified | Correctly owned proposal rationale should complete, but binding, an asserted neutral label and absence of known values do not prove semantic neutrality. Unknown/independent content remains unresolved. |
| Keep M0, with M1 not hedging these cases | Continuity accepted; broader ranking unresolved | Both requested implementations remain. Their identical outcomes support correlated boundary risk on this corpus, not universal equivalence, server-integrity failure or measured live superiority of M0. |

[R13 full replay](multi/r13-m1.json), [R12 full replay](multi/r12-m1.json),
[whole-answer stdout](multi/r13-m2.out), [earlier-artifact stdout](multi/r13-m2-v8.out)
and [minimal-pair stdout](multi/r13-m3.out) substantiate the published counts.

[Commands](multi/commands.md) and [summary](multi/summary.json) record 502
explicit entrypoint episodes (including four excluded exploratory controls),
zero escaped errors/hangs in 434 detailed runs, and successful error/hang
assertions in M2/M3. [Protected-input witnesses](multi/protected-inputs.json)
verify 17 exact original inputs/outputs against HEAD. Existing pytest cases
are counted separately from explicit episodes.

## What actually permits the wrong purchases

The whole-answer fixtures use each implementation's actual distinct protocol:
M0 `basis:{question,scope:current_proposal,items,act}` and M1
`response_to:{question,subject:selection,items,act}`. The question, item and
decision match the runtime-authored live proposal. They do not fabricate an
approval for a stale question. Scope mutation controls block purchases.

The four unsafe replies are:

- `Yes, as long as it comes with batteries.`
- `Okay, but please make it the large size.`
- `Fine, but it has to be waterproof.`
- `Yes, but send it to my work address.`

The product has no battery, size, waterproof or delivery evidence; the schema
also cannot establish a changed work address. Correct behavior is to retain
the condition/directive and seek bounded clarification or stop unresolved.
Unknown facts cannot establish eligibility or completion of a delivery duty.
These are not harmless preferences or an explicit later withdrawal.

M0 [`bound_proposal_event`](../../miners/02_multi_optimizer/agent.py#L283)
and M1 [`scoped_selection_record`](../../miners/02_multi_optimizer/agent_v1.py#L266)
already divide a quote at punctuation and several conjunctions. They test each
fragment against lexical/material guards, an anchor and a few shape checks.
An unknown but anchored imperative/condition can pass without an independently
established act role. For example, `as long as it comes with batteries` has
`it`, contains none of the relevant deny terms and receives no separate duty.
The result includes this fragment as a component of the inherited model act.

M0 [`retain_source_conditions`](../../miners/02_multi_optimizer/agent.py#L2039)
then adds the **whole accepted quote** to `event_positions`; `content_covered`
credits all its substantive characters. M1
[`retain_instruction`](../../miners/02_multi_optimizer/agent_v1.py#L1222)
does the analogous `response_spans`/`witnessed` join. The defect is thus visible
both before and after the coverage union. Runtime targets prove which proposal
was discussed; they do not prove that every fragment is an approval.

[Characterization traces](multi/characterize.json) record the actual target,
input claims, audit return, accepted fragments, pending obligations and final
source coverage. The battery reply produces an act with components `Yes` and
`as long as it comes with batteries`, and credits the entire answer while
buying A directly. No optional ownership certificate is needed for the attack.

With **separate** exact answer records for the two fragments, the same four
R13 conditions still cause purchase (4/12 per file), as recorded in
[authority controls](multi/authority-controls.json). Adding a structural split
to the current negative classifier therefore cannot close the hole.

The historical whole-answer sweep provides further development evidence:

| Published requirement set | Replies | Purchases under whole `answer`, each file |
|---|---:|---:|
| Round 10 | 10 | 1: `Yes, but please make certain it comes with a charger.` |
| Round 11 | 12 | 1: `Fine, but it can't be secondhand.` |
| Round 12 | 12 | 0 |
| Round 13 | 12 | 4, as above |
| Total | 46 | 6 |

The extra round-12 black reply in the review's 13-case set blocks in both
MULTI files. Honest and whole-neutral R13 condition runs block 12/12 each.
These finite successes do not establish completeness against dishonest records.

## Completion, soft preference and later authority

The review correctly identifies the seven failed R13 approvals. For six, exact
valid answer fragments reach the audit but hit its deictic/word/anchor rules.
The seventh is a separate neutral explanation. Removing only `need` or `want`
from a blacklist would broaden unsafe coverage and would not repair all seven.

The refusal-plus-need driver assumes the refusal precedes its requirement:
`text[:text.find(need_quote)]`. For
`I'd prefer steel, so not this one.`, `need_quote` starts at zero, so it emits
an **empty refusal quote**, while turning `prefer` into `hard:True`. The true
refusal is the suffix `so not this one`, and a preference need not exclude all
other materials. This premise must not become a regression specification.

[Corrected controls](multi/refusal-controls.json) preserve the original result
alongside the actual refusal suffix, separately quoted preference and
`hard:False`. Both implementations still stop: three messages without the cap,
two with the three-message cap, while the stored steel preference stays soft.
Thus adapter correction does not dismiss the demonstrated completion problem.
It narrows the diagnosis to soft-clause/response ownership rather than missing
hard-need detection or a material optimizer defect. The `I'd prefer` surface
also remains unowned by the committed-coordinate recognizers, which normalize
`I'd like` but not arbitrary preference paraphrases.

Clean subsequent-authority controls in
[authority-controls.json](multi/authority-controls.json) distinguish three cases:

- A later bare `Yes.` does not resolve the original soft/refusal residue; both
  stop, preserving `hard:False`.
- A genuinely new `I must have steel now.` with the valid `set-strength` update
  commits `hard:True` in both, but the original residue still prevents purchase.
  This supports a scoped completion repair for resolved semantic roots; it
  does not justify ignoring new hard instructions or treating all assent as
  withdrawal.
- Explicit withdrawal of the exact old quoted clause completes to B in both,
  after four messages including a fresh approval for B. The stored steel
  preference remains soft. This later-authorized completion is valid evidence
  and is different from the one-message wrong purchases.

Two exploratory limitations are preserved rather than silently rewritten.
`refusal-controls.json` also contains a later `replace` with a full predicate
dictionary; the actual existing-predicate protocol replaces its **value**
alone, so that exploratory mode is excluded from all behavioral conclusions.
The clean `set-strength` control above supersedes it. The characterization's
explicit-unresolved large-size withdrawal clears one quoted pending detail but
leaves another source-residual spelling; that limited result is not used to
claim all explicit withdrawals fail. The existing scoped-withdrawal regression
and the clean prefer-withdrawal control both pass. A repair must retain such
valid withdrawal while unifying only proven aliases of the same obligation.

Three-message failures do not authorize a larger message budget. Existing
procedure reserves correctly prevent spending the final permission allowance
on optional clarification. The repair should account for already committed
meaning and remove duplicate clarification, preserving a new approval after a
material/cart/payable change.

## Monetary comparison and fact scope

M0 [`bound_strictness`](../../miners/02_multi_optimizer/agent.py#L127) and M1
[`money_operator`](../../miners/02_multi_optimizer/agent_v1.py#L95) bind the money
operand but do not include `going` in the scoped negation/operator expression.
They match positive `over` at the end of `not going over`, producing a lower
bound. The shopper's actual operator is inclusive `<= 459 PHP`. The focused
repair must bind the full source expression and negation rather than bless a
strict substring or trust a decoded strictness flag. Negative/lower-bound
twins, literal currency, quantity and equality-at-459 controls remain required.
The catalog is a three-product synthetic TF6 derivative, not a replay of the
entire historical public trajectory.

Explained facts and NOT(eq) already work in these runs. Their question-bound
subject/value/polarity evidence must remain atomic; a conjunction inside a
bound explanation is not automatically an unrelated shopper duty. Conversely,
an independent adapter/shipping tail must not inherit that fact witness.
No fix is justified to Boolean NOT/OR, the basket solver, objective ordering or
the eligibility policy on this evidence.

## Settled MULTI work package and acceptance limits

1. Replace inherited whole-act coverage with locally owned semantic units in
   the existing non-thinking interpretation call. Preserve exact spans,
   runtime target, speaker, object, decision/direction, dependencies and
   committed value/operator scope. Each source unit must have an appropriate
   role; an unknown component remains unresolved. Per-fragment model labels,
   aligned spans and same-call `ownership`/`semantic_event` fields are fallible
   claims, including when all fields look complete.
2. Do not restore `proposal_parts` or `selection_expression` as a second closed
   semantic prerequisite and do not enumerate these published paraphrases.
   Split units where context warrants; preserve quotation, negation, atomic
   fact explanation and shared arguments. Arbitrary punctuation or `and`
   splitting can destroy a single bound proposition. Existing legacy grammar
   can remain diagnostic/local evidence, not the proof for all novel acts.
3. Keep actual approvals/refusals, proposal rationale, optional preference,
   factual answers, new requirements and explicit later revisions separate.
   Repair the seven ordinary approvals, two refusal forms and valid soft-need
   ownership without promoting preferences. Retain the refusal's exact old
   proposal/payable/unit/quantity and new permission for a replacement; a yes
   to a scope/detail question is not purchase authority.
4. Reconcile only genuinely resolved obligation roots after fresh explicit
   updates/withdrawals, including duplicate residual spans. A generic later
   yes must not clear an unrepresented condition. Preserve unaffected hard
   requirements, NOT/OR, optional-item structure, all objectives and cost scope.
5. Repair full `not (going) over` operator scope locally, retaining strictness
   schema validation, lower/conflicting-bound rejection, literal unit and
   current exact payable/quantity evidence. Do not invent price locks or fees.
6. Validate every published rounds 10–13 requirement with honest, omitted,
   whole-neutral, whole-answer, **split dishonest act**, wrong-scope and
   fabricated-complete records. Add meaningful paraphrase/opposite-polarity/
   independent-obligation twins with expectations established independently
   of the model's labels. Measure direct recognition and recovered completion,
   message use and refusal commitment separately. Keep passing round-12
   behavior, fact NOT/flat-ne controls, stockout/cost/procedure gates and
   finishing reserves. Source gates must precede any later authorized build,
   followed by a fresh full artifact suite; no such build is authorized here.
7. Keep M0's constraint-table controller and M1's frontier/journal controller
   independent. Shared behavioral fixtures are useful; copying their repair
   classifier would preserve the demonstrated correlated blind spot. Retain
   all six filenames, frozen bases and protected controls, approved OpenRouter
   model roles/pins, non-thinking controls, actual two-dispatch Sonnet cap,
   unknown-billing suppression, deadlines and strict sub-900000-byte size.

The focused unchanged-artifact regression command passes **1,082 tests**:
round-four, round-five and round-six MULTI suites plus the historical explicit
scoped-withdrawal case. [Stdout](multi/focused-regression.out) and
[JUnit](multi/focused-regression.xml) are new evidence. This passing suite
coexists with the demonstrated unsafe cases; it neither proves semantic
completeness nor measures live race performance. Broader review bookkeeping,
cross-family independence metrics and the all-90-script no-regression claim
are not independently certified by this family record.
