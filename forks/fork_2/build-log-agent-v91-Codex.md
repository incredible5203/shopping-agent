# fork_2 v91 build record

21 December 2026 in Berlin · [Decision](update-plan-agent-v91-Codex-2026-12-21.md) · [Checks and reproduction](analysis/v91-build/README.md) · [Independent results](analysis/v91-build/paper-results-Codex.md)

The [reply handler](agent.py#L7898) retains an outstanding decision through the tested variations of an arrival question, a request to wait and a repeated waiver. A price waiver leaves sign-off pending. The initial inquiry fallback recognizes two exact primary buyer envelopes and retains the original strict or inclusive US-cent comparison for a later grant. It imports no new positive grant rule. For example, an order forbidden at or above 455 cents still cannot be paid at exactly 455 after a later approval.

Two private annotation aliases recover 307 bytes. The four behavior changes add a net 250. The working and distribution files match the selected source at 899,929 bytes, SHA-256 `3f8958a46ab542cb4254724173b6ad09f640ae68ae055aeea1b8ee6bce643944`. There are 70 usable bytes below the exclusive 900,000-byte limit.

| Local buyer contracts | v90 | v91 | Correct contracts lost |
|---|---:|---:|---:|
| Independent stationery counter | 1,632 / 4,160 | 3,680 / 4,160 | 0 |
| Print studio | 1,720 / 2,544 | 2,040 / 2,544 | 0 |
| Follow-up histories | 192 / 480 | 400 / 480 | 0 |
| Approval and price scope | 500 / 768 | 628 / 768 | 0 |
| Price and waiver wording | 622 / 800 | 638 / 800 | 0 |
| Field supplies | 2,768 / 3,072 | 2,768 / 3,072 | 0 |
| Coastal equipment | 2,024 / 2,160 | 2,024 / 2,160 | 0 |
| Broad primary comparison | 7,024 / 7,392 | 7,024 / 7,392 | 0 |

Print prohibited charges fell from 656 to 336. The 608 successful requested purchases were retained. This leaves 64 missed purchases, 136 visits with forbidden changes and eight incompatible substitutions in the same suite. Failure categories overlap. No change was made to ranking, cart recovery, positive consent recognition or product compatibility. The broad suite retains 184 unauthorized payments, 176 missed purchases and eight repeated rejected writes.

This is a working evaluation build. The last numbered freeze is v90. No new submission, wallet operation, live race or paid evaluation took place.
