# v64 implementation and independent controls

December 19, 2026 in Berlin · [Implementation log](../../build-log-agent-v64-Codex.md) · [Decision](../../update-plan-agent-v64-Codex-2026-12-19.md) · [Audit](audit-Codex.json)

## Independent photo shop

The [simulator](film-Codex.py) reuses the packet-aware hardware store and public entry point. New inventory comprises a three-roll film pack, camera and filter linked by a common format. The supplied items fit by construction. The test verifies the exact requested basket and format relationship. It does not measure discrimination between incompatible products. It changes identifiers, operation names, fee and shared ending argument. One or three lines, two packs, no stock change vs a late change, a fee increase, one or multiple sellers, partially filled or pending carts, spare contacts, 14 or 22 steps and reversed task order are represented. It crosses both merchant and delivery failure with both line counts. A second answer may be plain or nested. Separate cases use conflicting speakers, extra fields, punctuation, corrections, quoted words and an agreed positive token.

The initial fee simulation revealed a Python scoping error in the store callback. It stopped before scoring. The corrected store resets the fee per visit and updates it in the nested callback. All five programs used that same corrected fixture. The store tags the adverse fee cases when the final total differs from the original ceiling. A single purchase can violate multiple rules. The labels are independent of the program's private flags.

| Program | Correct / 360 | Valid purchases | Prohibited purchases | Gains from v63 | Lost successes |
|---|---:|---:|---:|---:|---:|
| Frozen v63 | 214 | 122 | 122 | – | – |
| Continuation indentation alone | 214 | 122 | 122 | 0 | 0 |
| Original nested check | 260 | 110 | 64 | 58 | 12 |
| Ignore everything after an unmatched opener | 268 | 122 | 68 | 54 | 0 |
| End the unmatched span at sentence punctuation | 272 | 122 | 64 | 58 | 0 |

All 12 lost purchases in the proposal involved an unmatched opening quote in printed copy followed by permission to proceed unless the customer objected. The broad fallback discards a genuine new sentence requiring personal sign-off in four visits. The [revised check](generate-Codex.py) first tries the existing balanced alternatives, then bounds residual quoted content at a period, exclamation mark or question mark only on the newly recognized nested path. Direct input, the original instruction, monetary terms and the agreed-word exception are unchanged. The expression is a limited English heuristic. Escapes, nested quotations, abbreviations, fragmented messages and mixed languages remain open.

[Keyed results](film-Codex.json) contain 30 gains on one line and 28 on three. The 58 changed histories preserve messages, pre-terminal operations, baskets, packets and events. Shared endings require `decision=exit`. Every program makes 4,791 scripted model requests and 4,061 store actions. These use 3,743 packets on the selected program, including 162 visits with grouped reads. All results of the selected program also agree after permutation. [One hundred eight traces](path-Codex.json) match uninstrumented actions and show where permission first diverges. The remaining 64 prohibited charges split into 30 ordinary sign-off cases, 18 changed fees, 12 late stock events and four early acknowledgements. Fifty-four unauthorized attempts overlap the prohibited purchases. The 18 fee cases also fail receipt verification. No inference about official race prevalence follows from these counts.

## Verification

The [audit](audit-Codex.py) pins 40 decision and archive files and checks 1,281 function signatures. [History verification](history-Codex.json) regenerates the original programs, substitutes the revised physical program for the disposable `ack64` slot and compares 16 full reports after identity normalization. The [manifest](sources-Codex.json) preserves both alternatives. The [current check](gates-Codex.json) covers 49 cases and retains older outcomes of 38/42, 1/4, 3/4, 15/25 and 5/7. [Development comparison](development-Codex.json) and [public comparison](team-Codex.txt) are separate. The freeze repeats both. Use `python3 -IB forks/fork_2/analysis/v64-build/audit-Codex.py --frozen` for repository-only validation. Adding `--release` must fail.

Run in private/oro with the same archives and peer inventory. Later additions to the comparison inventory require separate review.

```bash
set -eu
A=forks/fork_2/analysis
C=$A/v64-build
J=$(mktemp -d)
bash "$C/regression-Codex.sh" "$J"
python3 -IB "$C/film-Codex.py" "$J" u63 packed ack64 tail clause > "$J/film.json"
cmp "$J/film.json" "$C/film-Codex.json"
python3 -IB "$C/path-Codex.py" "$J" > "$J/path.json"
cmp "$J/path.json" "$C/path-Codex.json"
python3 -IB "$A/v59-build/team-Codex.py" "$J/arms/clause.py" "$J/public" > "$J/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$J/arms/clause.py" "$J/checks" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$J/gates.json"
cmp "$J/gates.json" "$C/gates-Codex.json"
python3 -IB "$A/v59-build/builder-Codex.py" "$J/features" --prepare
python3 -IB "$A/v60-plan/peer-Codex.py" "$J/features" "$J/arms/clause.py" > "$J/peer.json"
python3 -IB "$C/audit-Codex.py" --work "$J" --frozen
```
