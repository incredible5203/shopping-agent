# SINGLE seventh-review implementation

This record supplements the immutable [round-7 assessment](../wesley-six-candidate-r7-assessment.md).
The repaired current sources are `single_precision.verification_fsm.v10` and
`single_precision.obligation_graph.v8`; the requested output names remain
`agent.py` and `agent_v1.py`. Frozen v1 baselines and reviewed controls are not
promoted or overwritten. The root delivery record establishes committed builds
and the final six-artifact gate separately.

## Changes and their ownership

The FSM retains its per-clause ownership ledger and explicit reply transitions.
The alternative retains its independently implemented source-node/argument
edges and obligation graph. No controller, full prompt, or replacement whole
reply vocabulary was copied between implementations.

- Optional indifference is bound to the exact observed-property question.
  Preference/relevance negation, quantified alternatives, acceptance outcomes,
  and actual first-person indifference states consume only that relation.
  The old identical 42-word subset prerequisite is removed. Literal field
  arguments, requested values, independent objects and sibling duties remain
  separate. `No preference` and `not picky` are legitimate scoped negatives;
  negation alone does not establish indifference.
- Subjective satisfaction and deictic choice are distinguished from product
  predicates. Minimal lexical evaluation heads can compose with the real
  proposal and a subjective relative argument. They are auxiliary relation
  recognizers, not a mandatory whole-message courtesy template. A model's
  `answer`, `neutral`, `no_preference`, empty residual, or richer speech record
  cannot by itself turn `waterproof` or an opaque product predicate into assent.
- Actual permission acts accept the supplied order as their sole object.
  Personal stance and choice heads no longer accept arbitrary verbs or states.
  Unknown manner/timing adjuncts do not inherit approval. Existing direct
  transaction acts, known subjective evaluations and exact scope checks remain.
- A false act rejects its original proposal independently of ancillary
  classification. Its local refusal predicate and scoped excessive-cost/size
  explanation do not manufacture a withdrawal duty. A replacement still needs
  a new proposal and its own affirmative response. No refusal or meta-assent is
  converted into permission for the rejected item.
- Personal possession/use explanations can explain an actually committed field
  update. Their source relation does not create facts about the candidate or
  consume a new product action. This preserves the explained Wi-Fi request.
- Complete monetary relations govern before decoder strictness or an inner
  comparison substring. `Not going over` is inclusive upper. Prefix ceiling/
  upper-limit and postfix `at most`/`or cheaper` forms cover all published R13
  operators, including complete inclusive suffix spans. Literal units remain
  literal. Lower suffixes, nested negation and contradictory strict/inclusive
  forms stay unresolved. The same relation functions serve budget revisions
  and recover the full source clause even from a cropped amount quote.

Additional source audit confirmed an inherited ownership defect: a falsely
positive model label could previously consume arbitrary personal state/action
heads or manner adjuncts. The [before probe](single/wildcard-before.out) has
24 failed safety assertions out of 26; bare `Let's calibrate it` was already
blocked in both implementations. The repair closes the demonstrated allergic,
dislike, poisonous, engrave, calibrate-with, unknown/secret/urgent approval and
false indifference paths. These are implementation audit findings, not claims
that Wesley originally supplied those exact cases. Focused compatibility and
safety [follow-up](single/wildcard-after2.out) passed 152 assertions.

## Validation and provenance

[Source freeze v3](single/source-freeze-v3.json) identifies the final two source
files and the new [entrypoint regression file](../../tests/test_single_r7_remediation.py).
The first freeze and its passing 3,018-test family run precede the extra wildcard
repair and are intermediate evidence. The v2 broad gate passed 3,032 assertions
and exposed 16 compatibility regressions from that tightening. Its corrected
relations passed the [162-assertion compatibility gate](single/compatibility-final.out)
without restoring wildcard permission. In particular, retained-item desire
(`urgently need it`), communication acknowledgment, past search for that same
item, and trust in the current selection are separate relations from urgent
approval, another requested action or an arbitrary model-approved adjective.
Earlier preparation failures, focused runs and both intermediate regression
reports remain unchanged. The final run
is named `source-final-v3`, not either earlier file called `source-final` or
`source-repaired-final`.

The final published-world replay is
[source-entrypoints-final3.json](single/source-entrypoints-final3.json), generated
by [replay_entrypoints.py](single/replay_entrypoints.py). It loads only fixture
declarations with AST, excludes original runners/output writers/history loaders,
and executes only our two current entrypoints under local scripted model/tools.
It checks candidate identity before and after the replay. All **164** episodes
complete without Python exceptions:

| Actual-entrypoint group | Episodes, both candidates | Required observed result |
|---|---:|---|
| Original Q03, both Wi-Fi spellings | 8 | Plain `r03`, cheapest `r07` |
| Eight R12/R13 optional-indifference texts in router task | 16 | Cheapest `r07` |
| Explained Wi-Fi/color, ordinary and variant-local tool shapes | 8 | Plain `r03`, cheapest `r07` |
| R12/R13 current-format purchase approvals | 48 | All direct, one message |
| R12/R13 refusal, allow/deny fresh replacement approval | 48 | Zero withdrawal questions; never rejected `w1`; `w2` only with fresh permission |
| Literal PHP 458/459/460 operator and lower/nested controls | 36 | Inclusive/strict boundaries preserved; unsupported lower/nested relations block |

New regressions additionally test whole/split dishonest purchase labels,
optional-field/proposal swaps, wrong ownership/targets/referents, condition
subspan overlap, false complete records, product-predicate twins, independent
quantity/value/object tails, optional indifference without purchase permission,
actual one-message source requests, all ten R13 money expressions under both
decoded strictness booleans, live cropped-quote budget changes, and lower/
contradictory suffixes. Existing historical behavioral assertions are unchanged.

Final family and SINGLE parity gate: **3,048 passed**, 210 unrelated MULTI
parity cases deselected, 216 existing fixture warnings, in 216.72 seconds.
The [JUnit report](single/source-final-v3.xml), [stdout](single/source-final-v3.out)
and [stderr](single/source-final-v3.err) retain the complete run. Final
source/evidence authentication is performed by
[verify_evidence.py](single/verify_evidence.py), with its
[verification record](single/verification.json).

Commands run from `private/oro`:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q -p no:cacheprovider tests/test_single_r7_remediation.py tests/test_single_r6_remediation.py tests/test_single_r5_remediation.py tests/test_single_r4_remediation.py tests/test_single_r3_remediation.py tests/test_single_r2_remediation.py tests/test_single_six_remediation.py tests/test_single_v2_remediation.py tests/test_single_round4_remediation.py tests/test_single_semantic_update.py tests/test_specialist_candidate_parity.py -k 'not multi_optimizer' --junitxml=notes/six-candidate-r7-remediation/single/source-final-v3.xml > notes/six-candidate-r7-remediation/single/source-final-v3.out 2> notes/six-candidate-r7-remediation/single/source-final-v3.err
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 ORO_R7_SINGLE_REPLAY_SUFFIX=final3 python3 notes/six-candidate-r7-remediation/single/replay_entrypoints.py > notes/six-candidate-r7-remediation/single/source-entrypoints-final3.out 2> notes/six-candidate-r7-remediation/single/source-entrypoints-final3.err
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r7-remediation/single/verify_evidence.py > notes/six-candidate-r7-remediation/single/verification.out 2> notes/six-candidate-r7-remediation/single/verification.err
```

## Limits

The lexical relation helpers are bounded semantic checks; they do not prove
arbitrary natural language or arbitrary dishonest model output. Unproved
predicates, requested objects and substantive residuals still block purchase
and use only the existing bounded recovery path where reserves allow. Optional
indifference cannot withdraw another hard requirement or supply permission.
No fixed product-kind/property map, new model call, thinking activation, changed
model routing, or raised inference budget was introduced.

The fixtures are offline scripted worlds, not measured provider accuracy,
latency, cost, race performance, general hidden-need detection or server
acceptance. The parent-attribute router fixture still requires an actual shared
variant guarantee; this repair does not infer one. Existing stock, quantity,
current payable/unit, Boolean/objective, fresh-approval, unknown-effect and
finishing gates remain subject to the complete root artifact validation.
