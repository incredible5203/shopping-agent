# Private ORO miner — Bittensor subnet 15

All miner development lives in this private repository. `../../public/oro` is
the read-only upstream reference. Winner records and original downloaded code
remain under [`winners/`](winners/README.md).

The December 3, 2026 investigation prepares **three functional submission
candidates**. Each directory contains one self-contained `agent.py`, its
registry, baseline source identities and SHA-256, and enhancement notes:

| Functional family | Current experimental candidate | Historical research donors |
| --- | --- | --- |
| 단일 속성 정밀형 | [`miners/01_single_precision/agent.py`](miners/01_single_precision/agent.py) | C.RONALDO, hioro |
| 다중 속성 최적화형 | [`miners/02_multi_optimizer/agent.py`](miners/02_multi_optimizer/agent.py) | Destroyer, C.RONALDO |
| 혼합 적응형 | [`miners/03_mixed_adaptive/agent.py`](miners/03_mixed_adaptive/agent.py) | REIGN, Ken |

Start with the [Korean implementation and conflict analysis](notes/strategy-families-ko.md),
[competition classification and functional evidence](winners/notes/competition-strategy-taxonomy-ko.md),
[every race's classification](winners/notes/competition-functional-index-ko.md),
and [Ken's wins, versions and weaknesses](winners/notes/ken-lineage-ko.md).
Also read the [child question-module audit](winners/notes/child-hidden-needs-ko.md)
and [specific requirements, consolidation and candidate counts](notes/competition-requirements-and-variants-ko.md).
The [registry](miners/registry.json) records current sizes, roles and provenance.

For CLI deployment with the `emerald` wallet, follow the
[registration and submission procedure](notes/cli-registration-and-submission.md).
The three current families are development alternatives with shared code and
prompts. ORO checks similarity across hotkeys, even under the same coldkey;
do not submit these bundles as three separate miners. Start with one selected
candidate on one hotkey; the procedure distinguishes the installed btcli v9
syntax from the current v11 interface.

The user has designated these three prepared miners as the **development
baselines for future updates in their respective families**. The
[baseline registry](miners/baselines.json) pins their v1 identities, exact
hashes and source commit. Each family preserves its original
`baselines/v1/agent.py`; current `agent.py` files are the development outputs.
Follow the [baseline update workflow](notes/development-baselines-ko.md).
The current outputs are experimental v1-derived development candidates;
the frozen v1 bytes and baseline identities remain unchanged. Historical
winner sources, including child, remain research donors rather than new
development baselines. There are still three families; no extra family
directories were introduced for these shared additions.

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
preserving the current mixed artifact as an unchanged refactor control. This
is a plan; it does not change the agents or implement the outstanding repairs.

The candidates independently reimplement reviewed mechanisms. They share a
runtime-derived store profile, evidence and requirement ledger, exact basket
arithmetic and procedure checks; their retrieval, verification, comparison and
question priorities differ. Shared implementation lives in
`profile_support.py`, `strategy_engine.py`, `clarification.py`, `decision_support.py` and
`mining_runtime.py`. The clarification ledger uses exact observed fields,
keeps partial answers scoped to their item/property, and preserves earlier
constraints after a no-preference reply. Current SKU/quantity cost evidence
and internal eligible/excluded/pending views support final checks without
turning a failed or unknown candidate into a verified choice. Purchase
approval uses an exact declared procedure action and retains reapproval
reserve; a product-property answer is not purchase consent.
They contain no fixed product/attribute/unit lookup tables. The earlier [`agent.py`](agent.py) and [store-profile notes](notes/store-strategy.md)
are historical regression inputs, not the current submission candidate.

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

`prepare_miners.py` rejects UTF-8 source files at or above 900,000 bytes,
before the documented 1 MB submission limit. It generates readable source
without encoding or compression. See [development requirements](AGENTS.md)
and the [shared engine contract](notes/strategy-engine.md).

All candidate validation to date is offline with mocked inference/environment calls.
No practice scoring, paid inference, wallet action or live submission was
performed. Historical winners' scores are not scores of these new candidates.
Local checks also do not replace the server's acceptance checks.
