# fork_2 v92 build record

21 December 2026 in Berlin · [Decision](update-plan-agent-v92-Codex-2026-12-21.md) · [Verification and reproduction](analysis/v92-build/README.md) · [Independent lighting counter](analysis/v92-build/lamps-results-Codex.md)

The [reply handler](agent.py#L7903) retains the buyer's decision through a short delivery inquiry, including a supported nested first reply. A spending condition uses the existing unit conversion. An unavailable conversion remains unresolved. A buyer can withdraw that condition, supply a replacement threshold or separately approve a purchase. A withdrawal by itself leaves sign-off pending. Seller text, failed delivery and quoted permission do not release that unresolved condition on the tested paths. A price of zero remains a real limit. The strict comparison still rejects equality when the buyer prohibits payment at or above the threshold.

The five annotation aliases and one shared expression save 618 bytes. The behavior changes use 600. Source, distribution and the selected trial are identical at 899,911 bytes, SHA-256 `70071c96a756b067338fc9e318a4d62bc0edf5850b05f415f0e3b5b5fd528514`. This leaves 88 usable bytes under the exclusive 900,000 ceiling. The [generator](analysis/v92-build/implement-Codex.py) recovers the prior source in reverse. The [execution check](analysis/v92-build/execution-Codex.json) observes each edited statement during complete visits.

| Local buyer contracts | v91 | v92 | Previously correct outcomes lost |
|---|---:|---:|---:|
| Independent lighting counter | 1,136 / 2,400 | 1,904 / 2,400 | 0 |
| Stationery | 3,680 / 4,160 | 3,936 / 4,160 | 0 |
| Print studio | 2,040 / 2,544 | 2,168 / 2,544 | 0 |
| Field supplies | 2,768 / 3,072 | 2,832 / 3,072 | 0 |
| Approval and price scope | 628 / 768 | 644 / 768 | 0 |
| Follow-up histories | 400 / 480 | 448 / 480 | 0 |
| Currency and withdrawal | 224 / 576 | 576 / 576 | 0 |
| Equivalent wording | 224 / 352 | 352 / 352 | 0 |
| Broad primary comparison | 7,024 / 7,392 | 7,024 / 7,392 | 0 |

All gains in the first eight panels prevent prohibited charges. The seven [replayed panels](analysis/v92-build/contracts-Codex.json) reproduce the decision record. The lighting counter retains 832 legitimate sales and all store step counts. It also exposes 840 additional internal payment proposals and 496 remaining forbidden purchases. The broad comparison retains 184 unauthorized payments, 176 missed purchases and eight repeated rejected writes. Panels share harnesses and control cases. Their results cannot be combined into an estimated race score.

The [common build](analysis/v92-build/development-Codex.json) compares 149 artifacts. [Historical verification](analysis/v92-build/validation-Codex.json) retains 49 passing current checks, the 13 reconciled result collections and five older incomplete check groups. The latter include an inherited 38/42 result with a failing exit. The shop replay was partitioned into three groups after a process interruption. Each shop ran again and the alternating test consumed all 26 regenerated outputs. [Team comparison](analysis/v92-build/team-Codex.txt) reports zero additional overlap under the recorded test. There was no paid evaluation, public submission or remote purchase.
