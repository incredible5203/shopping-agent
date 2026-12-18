# Evidence for the fork_2 v48 decision

December 18, 2026 in Berlin · [Analysis of frozen v47](review-agent-v47-Codex.md) · [Plan and rollback](../../update-plan-agent-v48-Codex-2026-12-18.md) · [Criteria set before selection](protocol-Codex.md)

This directory contains offline comparisons. No trial here was installed, frozen, submitted or sent to an inference provider. The [audit](audit-Codex.json) distinguishes development from release. The v47 reference remains [agent_v47.py](../../agent_v47.py).

## Reproduce

Run from `private/oro` with the repository Python 3.12 environment. The first command checks the stored evidence, reconstructs the trial texts and verifies the frozen source against Git. Add `--working` to require the currently installed pair to equal v47. The second command reruns the fixtures and isolated build in fresh scratch space. It requires the Git objects, public and team inventories and the locally retained `fork2-v{24,25,26,27,29}-2026-12-17/paid` directories under `../../local-runs` or `ARCHIVES`. No credentials are needed. Scratch paths are printed at startup. The team comparison can change if the inventory changes.

```sh
python3 -IB forks/fork_2/analysis/v48-plan/audit-Codex.py
bash forks/fork_2/analysis/v48-plan/reproduce-Codex.sh
```

The deliberate `--release` test must fail with a submission block. A passing offline audit only means the measured comparisons and decision agree. Unseen wording, missing model state and live cost remain unmeasured.

## Read the evidence

| Question | Records |
| --- | --- |
| What can a change affect? | [Call and field index](links-Codex.json), [generator](links-Codex.py), [pretrial checks](protocol-Codex.md) |
| What failed in early designs? | [First sources](sources-Codex.py), [pins](study-Codex.json), [pilot](pilot-Codex.json), [new histories](challenge-Codex.json), [original regression results](pilot-matrix-Codex.json) |
| Which approvals and resource paths changed? | [Refinements](refine-Codex.py), [intermediate hashes](refine-Codex.json), [earlier paired comparison](screen-Codex.json), [second matrix](screen-matrix-Codex.json), [counterexamples](boundary-Codex.json) |
| Do the selected components interfere? | [Selected hashes and method scope](sources-Codex.json), [all subsets](subsets-Codex.json), [fixtures](controls-Codex.py), [additional controls](boundary-Codex.py), [runner](experiments-Codex.py) |
| Are older behaviors preserved? | [Historical conversations](prior-Codex.json), [later conversations](fresh-Codex.json), [runner](stores-Codex.py), [full histories](rechecked-Codex.json), [runner](history-Codex.py), [matrix](matrix-Codex.json), [preservation](preserve-Codex.json) |
| Are grants, reserves and endpoints stable? | [Approval sequences](grants-Codex.json), [new sequences](unseen-Codex.json), [events](interaction-Codex.json), [reserve](reserve-Codex.json), [termination](endpoints-Codex.json) |
| What transfers from past evaluations? | [Choice probes](preference-Codex.json), [runner](preference-Codex.py), [product and checkout](transfer-Codex.json), [v29 replay](grid-Codex.json), [earlier replay](past-Codex.json), [archive script](archives-Codex.sh) |
| What is the verification boundary? | [Build](build-Codex.json), [local gates](gates-Codex.json), [audit code](audit-Codex.py), [audit output](audit-Codex.json), [full reproduction](reproduce-Codex.sh) |

`u47` is the frozen control. `room` saves 2,000 bytes by removing two spaces at each of 1,000 previously [identified assignment locations](../v47-plan/layout-Codex.json). The [layout verifier](../v47-plan/layout-Codex.py) checks reversibility, token types and values, syntax, nested bytecode, exception tables and line numbers. Diagnostic column positions change. `base` is the v35 reference required by older fixtures. Use `u47` for incremental gains. Some old runners name a control slot after an older version.

The selected labels are `b` for bare attribute replies, `t` for a verified primary nested refusal, `v` for direct withdrawal or deferral and `f` for an explicit failed-contact contingency including the guarded exit. Strings of labels are combinations. For four components there are 16 subsets including `room` and 32 ways to add one component. The separate v47 control checks the layout change. `a` was an overbroad attribute rule, `n` and `w` admitted extra metadata, `slow` left interpretation running after a stop and `o` expanded opening recognition. The pilot `f` used the first stop-only rule. Read each stage with its own source manifest. Only the [selected manifest](sources-Codex.json) identifies the proposed implementation.

For each panel in `subsets`, overlay `arms[k].refs` on `arms.u47.refs` and look up each value in `records`. The key is a prefix of a hash of the complete row. `digest` covers the complete keyed panel. `public` contains observable actions and receipts. `raw.changes` includes source line numbers, which shift when the early exit adds lines. `delta` reports gains, losses, new errors, changed successful histories, changed contacts and increased resources separately. `edges` compares each child to the immediate parent. In `prior` unchanged baseline rows are inherited from the pinned [v47 comparisons](../v47-plan/prior-Codex.json). `fresh` here contains the previous plan's later conversations. The new kettle and mug cases are `subsets.fresh`.

The first two resource fields count recorded shop actions and model calls. The third is the cost exposed by the fixture, defaulting to zero if absent. For public entry records the [simulator](../v35-build/entry-Codex.py#L131) assigns $0.00038 per mock request. Multiply the model count by this rate to compare simulated spend. Private fixture calls and paid inference are different measures. Never sum counts across panels. Several reuse the same inputs, use different key orders or vary the same conversation by cart, route or horizon.
