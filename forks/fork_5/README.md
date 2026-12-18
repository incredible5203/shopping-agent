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
| [v1](agent_v1.py) · 2026-12-18 | `e7017b013fce12a541e369f910e72869707167cd` · no added identity | 800,611 · `e17087d9f872773a113ff46ec925a962b1a40cc89c88e861b2bf11406c2f3fe0` | [Record](agent_v1.json) · [build](analysis/v1/build.json) · [comparison](analysis/v1/audit.json) · [offline checks](analysis/v1/checks.json) · no paid evaluation | **Not submitted. Release held.** No wallet or hotkey assigned. |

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

## v1 development decision · 2026-12-18

[Final scope and root causes](update-plan-agent-v1-Codex-2026-12-18.md) · [protocol](analysis/v1-plan/protocol.md) · [caller and state map](analysis/v1-plan/dependencies.json) · [paired action evidence](analysis/v1-plan/history.json) · [trial matrix](analysis/v1-plan/matrix.json) · [counterexamples](analysis/v1-plan/challenges.json) · [reproduce](analysis/v1-plan/verify.py)

| Decision | Evidence |
| --- | --- |
| Join order evidence, current basket and every dispatch path. | The proof change alone left the forced purchase path open. The dispatch check alone accepted cached false approvals. Price movement, conflicting currency, misallocated units and ambiguous shared tools need separate evidence at the same decision. |
| Isolate request accounting and retry classification. Integrate both before testing checkout. | Startup competes with the brief. The guard affects whether an approval request can run. Both an unaffordable approval and an uncertain checkout must prevent a new purchase. |
| Separate question scheduling, search, fit and replacement work. | Earlier questions can displace an untouched product. Discovery and losing a known candidate have different causes. Blanket proof, locking the first line and repeated checkout bans lose positive controls. |
| Keep release on hold. | The trials use simulated stores, restricted language and synthetic charge bounds. A pending transaction can stay unresolved. The historical planning verifier expects the working files at `2eceb6eaee7e7bd653d03347d854cb28da754e73`. |

## v1 implementation · 2026-12-18

[Decisions, evidence and reproduction](analysis/v1/README.md) · [receipt checks](analysis/v1/observations.json) · [verify the frozen candidate](analysis/v1/verify.py)

The working source and distribution now match v1. The original v0 remains byte-identical to MAGIC v3. The update binds required approval and reporting to the current order, checks quantities, competing item assignments, stock, price and currency before payment, and separates a rejected checkout from one whose result is unknown. Every inference attempt shares a per-episode reservation ledger. Search, interview scheduling and ranking remain separate work.

The 36 paired simulations changed 21 action sequences and raised inference requests from 198 to 224. Two uncertain payments and one ambiguous ending stayed open. No duplicate payment or conflicting decline followed either uncertain payment. These unresolved outcomes and the effect of shorter model outputs on task quality remain release concerns. No live score or run cost was measured.

## v2 development decision · 2026-12-18

[Final scope, dependencies and rollback](update-plan-agent-v2-Codex-2026-12-18.md) · [protocol](analysis/v2-plan/protocol.md) · [caller and state map](analysis/v2-plan/dependencies.json) · [public observations](analysis/v2-plan/released.json) · [68 paired episodes](analysis/v2-plan/paired.csv) · [trials](analysis/v2-plan/study.json) · [adverse cases](analysis/v2-plan/challenge.json) · [decision](analysis/v2-plan/decision.json) · [verify](analysis/v2-plan/verify.py)

| Decision | Evidence and limits |
| --- | --- |
| Couple single-action transport, same-step recovery and terminal state. Resolve roles from explicit schema evidence. | A lost receipt can be recovered without a second accepted purchase. A confirmed pending order and an opaque terminal remain open. Three public families use a shared tool, including 46 passing episodes. |
| Verify the operation the shopper authorized. Check decline receipts, unresolved fees and partial cart writes together with freshness. | An inference shortcut paid after consent to search. Reject it. Keep required verification even at a short clock. Preserve an explicit unchanged refusal and require fresh evidence after ambiguous edits. |
| Pause only when the current order check finds a problem and the remaining steps cannot cover repair. | The selected trial reduces simulated requests from 224 to 193 on the original 36. A blanket stop loses three feasible corrections. In 32 further runs, ordinary completions rise from 22 to 25, including three newly open cases where earlier completion lacked evidence. |
| Keep other work separate and release on hold. | No general interview, search, ranking or model-budget change is selected. These are disposable comparisons. v1 remains the latest frozen artifact. No paid result, v2 artifact or submission was created. |
