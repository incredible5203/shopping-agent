# Private ORO miner — Bittensor subnet 15

All miner development lives in this private repository. `../../public/oro` is
the read-only upstream reference. Winner records and original downloaded code
remain under [`winners/`](winners/README.md).

The current delivery prepares **six review candidates across three families**.
Each directory contains a repaired `agent.py` and an independently implemented
`agent_v1.py`. The [six-candidate decision](notes/six-agent-delivery.md) explains
the architecture choices, historical filename migration and validation.

| Functional family | Repaired primary | Independent alternative | Historical research donors |
| --- | --- | --- | --- |
| Single-attribute precision | [agent.py](miners/01_single_precision/agent.py) | [agent_v1.py](miners/01_single_precision/agent_v1.py) | C.RONALDO, hioro |
| Multi-attribute optimization | [agent.py](miners/02_multi_optimizer/agent.py) | [agent_v1.py](miners/02_multi_optimizer/agent_v1.py) | Destroyer, C.RONALDO |
| Mixed adaptive | [agent.py](miners/03_mixed_adaptive/agent.py) | [agent_v1.py](miners/03_mixed_adaptive/agent_v1.py) | REIGN, Ken |

Start with the [Korean implementation and conflict analysis](notes/strategy-families-ko.md),
[competition classification and functional evidence](winners/notes/competition-strategy-taxonomy-ko.md),
[every race's classification](winners/notes/competition-functional-index-ko.md),
and [Ken's wins, versions and weaknesses](winners/notes/ken-lineage-ko.md).
Also read the [child question-module audit](winners/notes/child-hidden-needs-ko.md)
and [specific requirements, consolidation and candidate counts](notes/competition-requirements-and-variants-ko.md).
The [primary registry](miners/registry.json) records three primary family outputs;
the [six-candidate manifest](miners/six-candidates.json) records all review targets.

For CLI deployment with the `emerald` wallet, follow the
[registration and submission procedure](notes/cli-registration-and-submission.md).
Single and multi now have separate standalone implementations and extraction
protocols; mixed has a separately versioned broad orchestrator with its original
refactor control preserved in a snapshot. The local delivery check
detects accidentally packaging one common engine under different family flags.
It does not certify ORO's integrity decision or authorize deployment. The
procedure retains provisional hotkey mappings and distinguishes the inspected
btcli v9 syntax from the v11 interface.

The user has designated these three prepared miners as the **development
baselines for future updates in their respective families**. The
[baseline registry](miners/baselines.json) pins their v1 identities, exact
hashes and source commit. Each family preserves its original
`baselines/v1/agent.py`; current `agent.py` files are the development outputs.
Follow the [baseline update workflow](notes/development-baselines-ko.md).
The current outputs are experimental development candidates for those bases;
the frozen v1 bytes and baseline identities remain unchanged. Historical
winner sources, including child, remain research donors rather than new
development baselines. There are still three families; no extra family
directories were introduced for this update.

See the [integration and validation record](notes/child-integration-and-validation-ko.md)
for the selected child mechanisms, current-cost safeguards and offline results.
The subsequent [review remediation record](notes/review-remediation-ko.md)
documents verified corrections to the three reviews and current code changes.
The [Wesley review decisions](notes/wesley-review-decisions.md) preserve the
verified findings, qualified recommendations and acceptance criteria.
The [reply assessment](notes/wesley-reply-assessment.md) settles Wesley's
C1–C8 conditions and finalizes the acceptance boundaries and delivery order.
The [Wesley implementation record](notes/wesley-remediation.md) documents the
delivered fixes, exact offline validation and remaining semantic limits.
The [round-three decisions](notes/wesley-round3-decisions.md) verify the later
model-routing review and specify independent single/multi implementations while
preserving the current mixed artifact as an unchanged refactor control. The
[independent implementation record](notes/independent-family-remediation.md)
documents the resulting code, behavioral comparisons and remaining limits.
The [round-four assessment](notes/wesley-round4-decisions.md) independently
settles Wesley's later findings and the stockout follow-up. It records confirmed
defects, rejected recommendations and the next implementation acceptance gates;
the assessment itself leaves the reviewed agents unchanged.
The [round-four reply assessment](notes/wesley-round4-reply-assessment.md)
replays Wesley's published probes, settles the bounded-search decline question
and corrects the selection-dependent procedure finding.
The [pre-branch semantic update](notes/semantic-recovery-update.md) records the
subsequent scoped logic, requirement changes, nonterminal outcomes and recovery
implementation. The [branch-count decision](notes/miner-branch-counts.md)
now records two review candidates per family, for six files across three
families. The earlier branch inventory remains historical context.

Single runs an incremental verification state machine from
[`implementations/single_precision/`](implementations/single_precision/README.md).
Multi maintains candidate domains, competitive alternatives and bounded joint
basket search from
[`implementations/multi_optimizer/`](implementations/multi_optimizer/README.md).
Models extract scoped evidence; deterministic execution selects actual tools
and enforces hard conditions, prices, revisions and procedures. Both initially
inspect products and use the provisional store profile to prioritize work.
Neither embeds the earlier universal planner or fixed product/attribute/unit
tables. Shared synthetic fixtures verify their common behavioral obligations.

The legacy modules `profile_support.py`, `strategy_engine.py`,
`clarification.py`, `decision_support.py` and `mining_runtime.py` remain
regression inputs for the immutable mixed control. The repaired active mixed
source under [`implementations/mixed_adaptive/`](implementations/mixed_adaptive/README.md)
retains its own broad evidence and procedure orchestration. The original code,
registry and README remain byte-preserved under
`miners/03_mixed_adaptive/controls/preserved_round3/`. The
[round-four implementation record](notes/round4-remediation.md) records the
repairs, their verification and remaining limitations. The earlier [`agent.py`](agent.py) and
[store-profile notes](notes/store-strategy.md) are historical inputs.

The archive preserves 181 recorded-winner/former-top source versions and 152
additional released raw-score leaders. API-recorded winner status and actual
single-race score maximum are different: the new research records both.
Three raw-score leaders have unreleased source and remain explicitly unavailable.
Original requests are absent from released race projections, so precise
single/multi-attribute labels remain unknown where evidence is missing.

From this repository, with the upstream checkout alongside it:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
python3 prepare_miners.py
.venv/bin/python -m pytest -q tests
python3 winners/verify_archive.py
python3 winners/research/validate_strategy_research.py
python3 verify_strategy_delivery.py
```

For all six current files, follow the committed-input workflow in the
[delivery decision](notes/six-agent-delivery.md), then run
`python3 prepare_six_miners.py --check`. Set `ORO_PARITY_ARTIFACTS=1` when
running the two candidate-parity suites to execute the generated filenames
instead of their implementation sources.

`prepare_miners.py` rebuilds all three active families by default;
`--families single_precision`, `--families multi_optimizer` or
`--families mixed_adaptive` selects one. It verifies the immutable original
mixed control and frozen bases before writing. The archived control is never
a fourth active submission family.
It rejects UTF-8 source files at or above 900,000 bytes,
before the documented 1 MB submission limit. It generates readable source
without encoding or compression. See [development requirements](AGENTS.md)
and the [historical shared engine contract](notes/strategy-engine.md).

All candidate validation to date is offline with mocked inference/environment calls.
No practice scoring, paid inference, wallet action or live submission was
performed. Historical winners' scores are not scores of these new candidates.
Local checks also do not replace the server's acceptance checks.
