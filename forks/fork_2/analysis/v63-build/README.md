# v63 implementation and independent controls

December 19, 2026 · [Build log](../../build-log-agent-v63-Codex.md) · [Decision](../../update-plan-agent-v63-Codex-2026-12-19.md) · [Audit](audit-Codex.json)

## A new store changed the decision

The [independent gift shop](gifts-Codex.py) reuses the public entry point and store machinery of the hardware study. It changes inventory, operations, fee, seller choices, customer text and the ending schema. It crosses a four-candle pack with a trimmer and card, one or three requested lines, 14 or 22 steps, mixed inventory, empty or prefilled carts, a pending write, fixed and revised totals, reversed obligations, a spare contact and a shared pay/leave operation. The labelled 186 visits include opt-out permission, agreed reply words, quoted print requests, real sign-off in the presence of quotations and negative controls. The 83 visits with grouped reads account for part of the difference between 2,153 actions and 1,987 store packets.

On inspection the first scoring rule missed a genuine later “Is that all right?” after a premature question. We corrected the test to check the actual question, readiness, delivered answer and author. We discarded the initial totals and repeated every arm. The [full controls and keyed changes](gifts-Codex.json) use the corrected rule. The final candidate also ran in a different order with identical results.

| Program | Correct / 186 | Valid purchases | Prohibited purchases | Gains | Lost successes |
|---|---:|---:|---:|---:|---:|
| Frozen v62 | 130 | 85 | 47 | – | – |
| Original v63 proposal | 136 | 68 | 24 | 23 | 17 |
| Sentence starts only | 145 | 81 | 28 | 19 | 4 |
| Exclude paired quotations from the sign-off test | 153 | 85 | 24 | 23 | 0 |

All 17 losses in the original proposal involved quoted text. A sentence boundary still matches text inside a quotation and misses genuine mid-clause demands. The revised predicate excludes paired double, standalone single and typographic quotations only while looking for a personal sign-off demand. The agreed-word exception still uses the original request. [Generation and alternatives](generate-Codex.py) pin the [identities](sources-Codex.json). Nested, escaped or unbalanced quotations and author ambiguity remain open.

Eleven gains involve one line and twelve involve three. One additional history already ended safely and changes its reason. All 24 retain messages, events, cart, packets and actions before termination. The shared action must receive `leave`. Model requests fall from 2,510 to 2,508. Twenty-four prohibited purchases remain, including 14 with nested replies, eight direct acknowledgements and two affirmatives with changed conditions. One missed order, eight question errors, six notice errors and 22 unauthorized attempts overlap with other outcomes. All 22 attempts produced receipts and are included in the 24 prohibited purchases. These are scripted observations.

## Verification

The [audit](audit-Codex.py) pins 41 decision and archive files and checks 1,281 signatures. [History verification](history-Codex.json) replaces only the disposable historical `scope` program and its identity with the revised bytes, then compares 17 reports against the original evidence. The revised program also passes [49 current checks](gates-Codex.json). The older suites retain 38/42, 1/4, 3/4, 15/25 and 5/7. [Development comparison](development-Codex.json) and [public comparison](team-Codex.txt) are separate. The freeze repeats both. Use `python3 -IB forks/fork_2/analysis/v63-build/audit-Codex.py --frozen` for repository-only validation. Adding `--release` must fail.

Run from private/oro with the same archives and peer inventory. A later peer inventory may require reviewing additional comparisons.

```bash
set -eu
A=forks/fork_2/analysis
C=$A/v63-build
J=$(mktemp -d)
bash "$C/regression-Codex.sh" "$J"
python3 -IB "$C/gifts-Codex.py" "$J" > "$J/gifts.json"
cmp "$J/gifts.json" "$C/gifts-Codex.json"
python3 -IB "$A/v59-build/team-Codex.py" "$J/arms/cited.py" "$J/public" > "$J/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$J/arms/cited.py" "$J/checks" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$J/gates.json"
cmp "$J/gates.json" "$C/gates-Codex.json"
python3 -IB "$A/v59-build/builder-Codex.py" "$J/features" --prepare
python3 -IB "$A/v60-plan/peer-Codex.py" "$J/features" "$J/arms/cited.py" > "$J/peer.json"
python3 -IB "$C/audit-Codex.py" --work "$J" --frozen
```
