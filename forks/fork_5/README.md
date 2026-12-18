# fork_5 · MAGIC v3

| Provenance | Record |
| --- | --- |
| Source | [MAGIC v3](https://api.oroagents.com/v1/public/agent-versions/06b1ecfd-1371-786f-8000-5b873eb45357) · `06b1ecfd-1371-786f-8000-5b873eb45357` · [race 56 winner](https://api.oroagents.com/v1/public/races/83fbbddd-0cb1-4db2-99e8-d311ca5b5351) |
| Size and SHA-256 | 822,023 bytes · `ef21166ac98cdd9c8e69317156940a14f0170ae1789848bb7cdfb3f1b8fafa49` |
| Public release | `RELEASED` · available 2026-12-17 01:14:17.560739 UTC · [retrieved 2026-12-18 02:07:51 UTC](../../winners/research/magic-2026-12-18/README.md) |
| Unmodified original | [winners/research/magic-2026-12-18/sources/06b1ecfd-1371-786f-8000-5b873eb45357/agent.py](../../winners/research/magic-2026-12-18/sources/06b1ecfd-1371-786f-8000-5b873eb45357/agent.py) · never executed |
| Working source | [agent.py](agent.py) · [build output](dist/agent.py) · [shared builder](../fork_1/build_fork.py) |
| Former paths | None |

The user selected MAGIC v3 and requested an exact reference. Its public record combines a race win, 720 completed evaluations and strong variation between stores. That makes it useful for studying how the search, interview and checkout paths interact. Other fork lines retain their status. No wallet, hotkey, paid run or submission is associated with this reference.

## Versions

| Version and date | Build and identity | Bytes and SHA-256 | Checks and paid evaluations | Submission and status |
| --- | --- | --- | --- | --- |
| [v0](agent_v0.py) · 2026-12-18 | `3042c6294bc71e916d6287e01e99a5e42e8f8905` · no added identity | 822,023 · `ef21166ac98cdd9c8e69317156940a14f0170ae1789848bb7cdfb3f1b8fafa49` | [Record](agent_v0.json) · [gate](analysis/v0/build-gate.json) · [offline checks](analysis/v0/probes.json) · no paid evaluation | **Reference only. Release held.** No submission. |

All four copies matched at capture. The 900,000-byte exclusive limit leaves room for 77,976 bytes. The builder found 495 comments and no new team identity, task-identity or security findings. Structural and prompt Jaccard against the source both equal 1.0. No substantive change was made. The builder's diagnostic similarity flag does not establish originality. Its closest other fork by structure was fork_2 v0 (0.478304 structural, 0.914701 prompt, 728 normalized function matches). These measurements alone cannot establish lineage.

## Findings and decisions

[Anatomy, race evidence and stability](analysis/v0/README.md) · [720 evaluations](analysis/v0/episodes.csv) · [static dependencies](analysis/v0/anatomy.json) · [reproduction](analysis/v0/verify.py)

| Area | Evidence and decision |
| --- | --- |
| Preserve | Keep the exact copy, including the adaptive store probes, schema-aware actions, interview recovery, reference walks, and early checkout with recovery time. All 720 evaluations finished. Both valid declines and 179 passing orders matter as controls. |
| Checkout safety | Refusal, a missing duty response, insufficient quantity, zero stock and excess cost can reach payment in controlled paths. Treat a shared final authorization and basket check as the first safety question for later work. |
| Procedure | 304 of 539 losses followed orders. Track asked properties, obtained answers and fulfilled duties separately when diagnosing a future change. |
| Coverage and choice | 162 declines left requests unmet, 41 orders missed the best option and 31 missed requirements. Separate discovery from retaining a valid basket through the last rewrite. One more order missed a change. |
| Runtime | The gate can send a model request at the fork ceiling and retries outnumber the logical call counter. Any later cost assessment must include retries and the validator share. |

These are findings about the reference. No repair, plan approval, new release or score claim is implied. Run `python3 -IB forks/fork_5/analysis/v0/verify.py` from the repository root to verify the baseline.
