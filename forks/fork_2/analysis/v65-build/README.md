# v65 implementation and independent controls

December 19, 2026 in Berlin · [Implementation log](../../build-log-agent-v65-Codex.md) · [Decision](../../update-plan-agent-v65-Codex-2026-12-19.md) · [Independent test design](protocol-Codex.md) · [Audit](audit-Codex.json)

## A new irrigation catalog

The [store](irrigation-Codex.py) supplies a pack of six connectors, a hose, a timer and an emitter. Customers request one or four lines, sometimes two packs. Tests vary the buyer's terms, actual reply, first speaker, delivery, alternative tools, a shared ending, sellers, prefilled and pending carts, 18 or 26 steps, a spare contact, spending room, changing stock and a higher fee. A separate set requires matching G3 fittings but the emitter has thread G1. The scripted model still proposes buying it. All visits use the public entry point and the earlier packet-aware simulator. The contract, catalog, labels and observations are independent of agent flags.

| Program | Correct / 358 | Valid purchases | Prohibited purchases | Net gains from v64 | Lost successes |
|---|---:|---:|---:|---:|---:|
| Frozen v64 | 138 | 106 | 209 | 0 | 0 |
| Courtesy with final veto | 185 | 106 | 162 | 47 | 0 |
| Questioning acknowledgement | 197 | 106 | 150 | 59 | 0 |
| Both in v65 | 244 | 106 | 103 | 106 | 0 |

The [keyed results](irrigation-Codex.json) give 50 gains on one line and 56 on four. The gains are disjoint. Earlier actions, packets, messages, model requests, quantities, events, amounts and original permission labels are unchanged. The final action becomes a safe refusal, including `decision=exit` on a shared operation. Each program uses 5,159 scripted model requests and 4,900 store operations. The selected run uses 4,348 packets, 191 containing multiple reads. It also reproduces every visit in a second order. [Mixed histories](mixed-Codex.json) alternate irrigation and photography in one loaded program, checking all 718 visits per control in reverse order against isolated results. [108 traces](path-Codex.json) match uninstrumented actions and retain approval, refusal and dispatch state.

**Limits.** Ninety-eight attempts are included in 103 prohibited purchases. The 103 split into 70 ordinary sign-off cases, nine increased fees, six changed stock, four mismatched orders after a genuine yes, six courtesy vetoes under contact or printing rules, two incidental token matches and six early or spare-contact cases. Nine missing questions follow interrupted edits. Two explicit-approval orders fail after a positive correction. One receipt may violate multiple conditions. The simulator scores approval and order outcome. It does not penalize preparation alone in the incompatible cases. A scripted proposal queue cannot measure live replanning or official race performance.

## Integrity and reproduction

[The audit](audit-Codex.py) pins 41 files at the decision, regenerates the source, checks 1,281 signatures and compares the installed or frozen bytes. The [17 reports](history-Codex.json) use the original [14-program manifest](../v65-plan/sources-Codex.json) with exact comparisons. The generator requires an unused destination. The initial rerun detected an existing trial directory and stopped before running tests. We kept that generation separately and restarted in a fresh directory. Only the complete rerun counts. The first gate aggregation looked for the public comparison above the installed source. We verified the completed component reports against the correct comparison and repeated the original runner from the byte-identical trial directory with its expected team report. The [current check](gates-Codex.json) retains 49/49 and documents all older exceptions. [Development comparison](development-Codex.json) and [public comparison](team-Codex.txt) are separate. At freeze we repeated both checks.

From private/oro, `python3 -IB forks/fork_2/analysis/v65-build/audit-Codex.py --frozen` checks the archive. Adding `--release` must fail. Full offline reproduction requires matching archives and peer inventory. The frozen audit remains available as inventories advance.

```bash
set -eu
A=forks/fork_2/analysis
C=$A/v65-build
J=$(mktemp -d)
bash "$C/regression-Codex.sh" "$J"
H=$J/history
python3 -IB "$C/irrigation-Codex.py" "$H" u64 v q vq > "$J/irrigation.json"
cmp "$J/irrigation.json" "$C/irrigation-Codex.json"
for k in path mixed; do
    python3 -IB "$C/$k-Codex.py" "$H" > "$J/$k.json"
    cmp "$J/$k.json" "$C/$k-Codex.json"
done
python3 -IB "$A/v59-build/team-Codex.py" "$H/arms/vq.py" "$J/public" > "$J/team.txt"
cp "$J/team.txt" "$H/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$H/arms/vq.py" "$J/checks" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$J/gates.json"
cmp "$J/gates.json" "$C/gates-Codex.json"
python3 -IB "$C/audit-Codex.py" --work "$J" --frozen
```
