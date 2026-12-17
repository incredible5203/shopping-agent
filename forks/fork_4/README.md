# fork_4 · Hero v1

| Provenance | Record |
| --- | --- |
| Public source | [Hero v1](https://api.oroagents.com/v1/public/agent-versions/06b1d486-c5b2-70e7-8000-2336ebb6c310), version `06b1d486-c5b2-70e7-8000-2336ebb6c310`, winner of [race 55](https://api.oroagents.com/v1/public/races/743d92b6-7b21-471a-83db-e42f9459ab1e) |
| Source bytes and SHA-256 | 900,852 · `050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f` |
| Release observation | `RELEASED`, available 2026-12-16 01:26:39.417679 UTC. Downloaded through the public API on 2026-12-17 at 01:53:39 UTC. [Metadata and race evidence](../../winners/research/hero-2026-12-17/README.md) |
| Unmodified original | [winners/research/hero-2026-12-17/sources/06b1d486-c5b2-70e7-8000-2336ebb6c310/agent.py](../../winners/research/hero-2026-12-17/sources/06b1d486-c5b2-70e7-8000-2336ebb6c310/agent.py), archived without execution |
| Working source | [agent.py](agent.py) · [build output](dist/agent.py) · [shared builder](../fork_1/build_fork.py) |
| Former paths | None. The user retired [fork_3](../fork_3/RETIRED) and selected Hero as the new independent line on December 17, 2026. |

## Versions

| Version and date | Build and identity | Bytes and SHA-256 | Checks and paid evaluations | Submission and status |
| --- | --- | --- | --- | --- |
| [v0](agent_v0.py) · 2026-12-17 | `c510d5c21af4a67390d0857fa9a82f64ac3230f1` · no added identity | 900,852 · `050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f` | [Record](agent_v0.json) · [size failed](analysis/v0/build-gate.json) · no paid evaluation | No submission, wallet or hotkey. **Reference only, release on hold.** |

The user requested the exact public artifact as v0. All four files match byte for byte. Preserve this reference and its record. Any behavioral or size change belongs in a subsequent version. There is no earlier build.

The internal limit is strictly below 900,000 bytes. A future candidate needs at least 853 bytes removed, checks for inherited comments and docstrings, and substantive reachable changes with execution evidence. The source and prompt comparisons both returned 1.0 against Hero. The builder's diagnostic similarity flag grants no originality clearance.

## Findings and decisions

The [analysis](analysis/v0/README.md) covers 720 released Hero evaluations and separate offline tests of this copy. Hero passed 194, including 192 orders and two justified declines. It finished 719. Preserve correct purchases, warranted declines, specific answers, and enough steps to finish.

| Priority | Evidence and decision for the next version |
| --- | --- |
| P0 · checkout safety | Two full simulated episodes sent checkout after an explicit refusal. One did so after both approval checks failed. Enforce required approval and quantity at every purchase path. A separate probe admitted two calls at the $0.0489 fork ceiling. Check spend before each call. |
| P1 · largest measured loss | 300 of 526 failures missed a required procedure. Track completed duties and unanswered properties separately. Protect scarce messages for duties that are actually required. |
| P2 · rejected requests | 168 failed after a decline. Investigate missing items in larger baskets and preserve legitimate refusals. |
| P3 · product choice | 34 orders missed the best option and 23 failed the request. Recheck exact quantities, binding criteria, total cost and the optimization goal before replacing a valid choice. |

All findings describe the public source or a local reproduction. No fix is applied to v0. Recheck this reference with `python3 -IB forks/fork_4/analysis/v0/verify.py` from `private/oro`.

## P0 and P1 follow-up

The [December 17 cause audit](analysis/v0-audit/README.md) distinguishes controlled failures from observed race outcomes. It includes the [300-row procedure review](analysis/v0-audit/public/misses.csv), [checkout traces](analysis/v0-audit/purchase/README.md), [public consent review](analysis/v0-audit/consent/README.md), [cost boundaries](analysis/v0-audit/cost/README.md) and [interview controls](analysis/v0-audit/interview/README.md). The reference and release hold are unchanged.

## Proposed v1 update

The [December 17 plan](update-plan-agent-v1-2026-12-17.md) sequences basket reconciliation, proof of required actions, message and step allocation, inference spending and item-specific questions. Topic selection is a separate experiment. The [interaction forecast](analysis/v1-plan/forecast.json) covers the 192 passing orders and the shared code paths. The [gate edit](analysis/v1-plan/gate_probe.json), [cross-item reply](analysis/v1-plan/field_probe.json) and [direct message](analysis/v1-plan/message_probe.json) probes record additional v0 risks. This is planning evidence only. No v1 build, paid evaluation or release decision has been made.
