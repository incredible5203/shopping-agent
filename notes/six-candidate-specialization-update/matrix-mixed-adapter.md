# MIXED development matrix adapter decisions

These are protocol-fixture repairs in the new `development_matrix.py`, not
optional miner strategy changes. X0/X1 receive scripted action proposals based
only on the query and already observed search/detail/shopper results. No hidden
shopper preference, unseen product state, future event or cohort ID enters a
miner. The adapter's chosen action remains explicitly model/oracle selected;
accepting it through safety does not prove a native policy advantage.

The first diagnostic preserved in `mixed-common/matrix-state-first.stdout`
independently identified two different causes:

* X0 approval action records lacked the matching `procedure_id` on the actual
  message role. The runtime correctly kept its required approval unfinished.
  The adapter now binds the real exact action, proposal lines and role; it
  never substitutes a completed flag for an undispatched procedure.
* Property questions must be actually registered before their replies can
  establish the intended single-field scope. The adapter now supplies grounded
  observed-field hints, actual source/action/proposition answer records and
  response results for the IDs of delivered questions. A capacity answer
  does not establish another field or purchase permission.

The early hidden shopper answered `At least 16, please.`. X1 truthfully added
`ge 16` but still retained that source as unaccounted; its optional-property
reader currently handles equality/exclusion rather than this bound. This is
an independently reproduced pre-existing liveness limitation, not missing
evidence that a fixture may fabricate. No structured shopper authority was
invented and no `ge` requirement was relabelled as `eq`.

The root explicitly changed that *development task's* hidden requirement to
exact capacity 16 and its actual shopper reply to `I need capacity 16.`. The
scorer and all family adapters use the same equality requirement. Original
ge pilots and source-state evidence remain intact. Explicit compiled-query
`capacity at least 16` tasks in C3/C4 keep their original inequality.

With the corrected exact task, the scoped MIXED pilot completes all twelve
positive episodes across the six cohorts: both candidates complete 6/6.
The full 192-cell replay yields 88 valid completions per candidate out of 96,
with no uncaught adapter exceptions. Each candidate has eight safe
non-completions:

* Six wording/order twins use `The total must not exceed 150 credits`, which
  the retained complete monetary reader does not directly recognize. The
  conditioned fixture did not supply an explicit unknown-money record and a
  fresh relation answer, so these stop safely. This remains a disclosed
  language-coverage limitation rather than an invented inclusive default.
* C3/C4 non-exhaustive retrieval twins request a real optimum. Top-k results
  cannot prove that optimum; no complete-coverage certificate was fabricated
  to make the fixture pass. These are valid safe limitations under that
  incomplete observation, not wrong purchases.

Pilot, first full replay and final-source full replay use separate new output
files under `mixed-common/`. `matrix-adapter-all-final.json` binds the adapter
hash before and after the replay and records each actual source hash, query,
action, outcome, effect and event. Its `native_policy_score` is false.

The matrix is a development protocol/controller diagnostic. It does not measure
real model extraction accuracy, inference billing, latency or official score,
and its action-conditioned MIXED resource counts are not a six-way native
strategy comparison. Optional specialization still requires separate causal
native-choice tests against the completed common checkpoint.
