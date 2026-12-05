# MIXED native specialization: X0 v13 and X1 v11

Status: implementation frozen; the final local affected gate passed 1,229 tests
in 164.42 seconds with unchanged source/test hashes. Coordinated validation is
the coordinator's next gate. These are development trials with native decision
evidence, not a claim of live competitive superiority. No submission,
registration, network inference, or paid model call was performed by this worker.

## Accepted control and scope

The control is accepted C-common source from commit
`d90ceede6513bab0a37c72b6f77636b3f3343eef`, exported by the coordinator to
`/tmp/oro-specialization-common-final`. Acceptance commit `3bdb471` followed the
coordinator's 12,718-test rebuilt-artifact gate. Earlier provisional exports are
not controls for these comparisons. New tests load the exact committed bytes
into their own temporary directory and verify both control hashes; they do not
depend on the exported `/tmp` directory.

| Source | Accepted common identity | Trial identity | Trial bytes |
| --- | --- | --- | ---: |
| `implementations/mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v12` | `mixed_adaptive.orchestrator.v13` | 492,876 |
| `implementations/mixed_adaptive/alternate.py` | `mixed_adaptive.transaction_workflow.v10` | `mixed_adaptive.transaction_workflow.v11` | 221,933 |

Exact hashes, syntax checks, and unchanged `InferenceModelPolicy` ASTs are in
`mixed-specialization/final-source-freeze.json`. The only historical test edit
is the authorized current X1 identity selector, v10 to v11, in
`tests/test_mixed_alternate_contracts.py`. All behavioral assertions are retained.
The new policy suite is `tests/test_mixed_specialization_policy.py`.

The family separation remains substantive. X0 is a planner/work-queue
orchestrator that adapts its dialogue after new observations and answers. X1 is
an atomic transaction interpreter that selects one already proposed, validated
effect according to demonstrated unfinished transaction work. Neither imports
the other implementation. Existing source accounting, hard logic, procedures,
money bounds, approval, stock, price recovery, and model controls remain gates.

## X0: live-domain question impact and queue reassessment

The old optional scheduler considered variation across opened product profiles.
An excluded product could therefore make an irrelevant field appear useful.
It also stopped whenever a question was queued, and refused to schedule an
already registered property even when its unasked work had been invalidated by
a new observation. This could leave message capacity unused and lose a hidden
field question before it was ever asked.

The trial reassesses unasked optional property work using current native
item/quantity assessments. It retains both passing and unknown candidates;
only a proven failure or nonmembership excludes a candidate from the impact
partition. Boolean branches, fallback tiers, membership, quantity, and the
current partial basket are assessed by the existing runtime rather than a new
flat predicate checker. Field values come from the exact current engine
candidate key, including SKU and literal units. Stale/unavailable values do not
become known values. A parent-level store profile cannot supply a rejected
sibling SKU's attributes to an eligible SKU.

The ordering uses actual relation endpoints and request field hints, balances
already asked items, and estimates how many current candidate pairs an answer
could distinguish. It does not predict the answer or infer a requirement from
variation. Constant fields remain candidates. An explicit current condition
retires unasked optional work for that field, including mechanically equivalent
field spelling. Asked questions, no-preference results, retry authorization,
and independent mandatory or semantic questions retain their state.

The existing runtime authors the actual scoped message. Ordinary dispatch
guards still reserve messages and steps for required work. No extra inference
call is added. A dispatched native question emits an `observed_question`
telemetry event with `owner:runtime_live_domain`, the exact current domain
witness, coverage, distinct count, and unequal-pair estimate. Profile labels are
advisory and do not determine eligibility or manufacture hidden needs.

## X1: bounded action alternatives and native progress ownership

The existing `next` action remains valid. The same interpreter response may also
contain `next_candidates`, a list of one to four ordinary action objects using
the existing tool/arguments/question/lines/duty/optional schema. This is a set
of alternatives, not an action batch. Missing, malformed, oversized, or unusable
menus retain ordinary `next` behavior. No additional inference call is requested.

The model owns semantic extraction and proposed actions. The runtime owns
selection when an alternative demonstrates more progress. Each alternative is
checked on an independent workflow clone and independent action copy, using
the ordinary safety checker. Preview normalization and losing proposals cannot
change live state, approved scope, source debts, or the real environment. The
selected action passes the ordinary live safety checker again before its one
environment dispatch.

Selection uses sourced unfinished duties, budgeted initial observations,
selected-SKU postapproval refresh, a known failed current cart line, actual cart
or payable-quote debt, exact current consent/membership, and a verified terminal
effect. Model priority labels, menu order, profile labels, and `optional:false`
cannot establish such a debt. Initial observations retain a small target of
two potentially relevant known candidates when the real process reserve can
accommodate them. This is not a fixed ontology or an unconditional catalog scan.

Unbound alternative reads/questions are normalized to optional work and
checked against actual reserves even if the model claimed `optional:false`.
Actual sourced duty, quote/cart, membership, and selected refresh work can use
its required reserved step. This distinction is proved on clones after native
message rendering and exact duty validation; it does not weaken any live guard.
If no alternative proves positive progress, normal legacy repair receives
`next`; a zero-rank safe-looking action does not become a progress claim.

Source-bound financial and meaning recovery retains precedence over a menu.
Unknown order effects forbid selecting an additional menu cart mutation;
purchase, approval and repeated-order barriers remain live safety rules.
Inspect alternatives need actual identity bindings/evidence, rather than a
guessed argument-name convention. Unknown product identity or unsupported
bindings cannot create a grounded menu read.

Transaction telemetry distinguishes `model_next`, `runtime_recovery`, and
`runtime_progress`, with `proposal_owner:model`, the native reason and validated
candidate count. A runtime-selected commit is reported as runtime selection,
even though the model supplied the possible commit action.

## Native causal comparisons and their limits

`mixed-specialization/native-policy-comparisons-final.json` records 68 actual
entrypoint episodes and four separately labelled native-state question
witnesses. The interpreter/model responses are scripted, service costs are
mocked, and stores are invented. The same extraction and proposal protocols are
supplied to accepted common and trial controls. Hidden scoring values enter
only a real scoped shopper answer or the independent final scorer; the runtime
does not receive a winning product label, future stock/price event, or task ID.
This establishes native choice causality under the fixture protocol, not live
LLM reliability or real competition score.

The coordinator's common six-way development matrix remains frozen. Its MIXED
adapters prescribe actions and condition semantic records; it is protocol and
correctness evidence, not the native strategy score used here.

| Whole-episode comparison | Accepted common | Trial | Interpretation |
| --- | --- | --- | --- |
| One varying hidden need, two field renames, two-message limit | 1/2 hidden scores | 2/2 | Trial prioritizes variation inside the actual nonfailed domain. |
| Constant hidden adverse twin, same scarce budget | 1/2 | 0/2 | The gain above reverses. Uniformity cannot prove no hidden requirement; aggregate toy score is unchanged. |
| Same single-field twins with four messages | Both succeed | Both succeed | Constant questions are retained rather than discarded. |
| Two interacting varying hidden fields, two renames, matched three / ample five messages | 0/4 | 4/4 | Trial reclaims unasked work and reassesses the domain after the first real answer. |
| Two-field constant-hidden adverse twins, three messages | 1/2 | 0/2 | A constant hidden condition can still lose to a varying distractor under scarce messages. |
| Same interaction adverse twins, five messages | 1/2 | 2/2 | Trial eventually asks the retained constant field; common can leave invalidated registered work stranded. |
| X1 redundant read versus verified commit, five recovery modes and two menu orders | All complete correctly | Same outcome, one fewer step in each of 10 cases | Runtime selects a genuinely valid commit; menu order does not choose it. |
| X1 early cart insertion versus second initial observation, two menu orders | Both complete | Same outcome, two fewer cart operations in each case | Runtime gathers budgeted evidence before optional early commitment; the scripted planner then selects from observed prices. |
| X1 renamed hard fields, two names and two menu orders | All complete | Same outcome, one fewer step in four cases | Native selection does not use a property-name ontology. |
| X1 no menu / oversized menu | 8 / 9 steps | Identical calls and outcomes | Legacy behavior remains available. |

The interaction store has four red products forming the full Cartesian grid of
two property values, plus an independently excluded blue decoy. Either hidden
condition alone leaves a cheaper false candidate. Both actual answers must be
combined to select the correct intersection. The trial still obtains a current
cart quote, actual exact purchase consent, and a selected-item postapproval read.
It does not treat either hidden answer as permission to buy.

The paired scarce-budget adverse cases are intentional counterevidence. The
observed catalog cannot reveal which unmentioned constant field the shopper
cares about. A question-impact heuristic cannot guarantee discovering every
hidden need, and no catalog profile can remove that uncertainty. X0 remains a
trial; these finite cases do not justify a general hidden-need promotion or a
live competitive-win claim. X1's demonstrated operational savings are also
conditional on the interpreter supplying the usable alternatives. Real menu
availability, output tokens, latency, cost and end-to-end live score are
unmeasured. The longer optional menu/prompt can add tokens despite adding no
routine model call.

## Verification records

- `family-gate-1.stdout`: 3,003 source-mode tests passed in 438.76 seconds on
  checkpoint-1 bytes, before the final X1 reserve normalization. X0 source is
  unchanged since that gate. The suite collected the then-current 48 policy
  cases; later additions were checked separately.
- `policy-fifth.stdout`: the 56-case policy stage passed before the final reserve
  correction. It is historical evidence, not a final-source claim.
- `policy-reserve-interaction-first.stdout`: 111 policy/alternate-contract tests
  passed after the interacting-field and first reserve correction stage.
- `final-affected-source-gate.stdout` and `final-source-check.json`: authoritative
  final-byte affected/common/R8/round4/parity results (1,229 passed in 164.42
  seconds) and stable before/after hashes.
  The coordinator performs final all-source and rebuilt-artifact gates.
- `policy-first.stdout`, the fixture debug output, and all later distinct raw
  runs preserve failures rather than overwriting them. Initial failures exposed
  a fixture approval text that did not match its exact procedural binding and
  missing inspect argument bindings; those protocols were corrected, without
  relaxing the native source or safety rules.
- `menu-reserve-audit.json` preserves the draft defect where an unbound menu
  read marked `optional:false` consumed reserve. New direct controls cover this
  rejection, zero-progress fallback, and actual required refresh/quote/cart work
  at reserve.
- `interaction-pilot-1.*` is excluded from outcome claims: its substring matcher
  confused overlapping field names. Pilot 2 corrected that protocol but did not
  yet contain the full two-field Cartesian grid. Pilot 3 and the final policy
  suite use exact field boundaries and the full independent grid. All bodies
  and raw results remain available.

No frozen control, old probe/assertion, historical review, shared builder,
baseline snapshot, archived winner, common matrix, or other family source was
changed by this worker.
