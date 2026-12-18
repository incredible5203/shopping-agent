# Reproducing the fork 2 v45 decision

December 18, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Failure analysis](review-agent-v44-Codex.md) · [Decision](../../update-plan-agent-v45-Codex-2026-12-18.md) · [Audit output](audit-Codex.json)

Use CPython 3.12 from `private/oro` with assertions enabled. The short check reads the committed evidence, reconstructs the disposable sources from [frozen v44](../../agent_v44.py) and checks that promotion is refused. Add `--working` only if both installed files still equal v44.

```bash
set -euo pipefail
L=forks/fork_2/analysis/v45-plan
N=$(mktemp -d)
python3 -IB "$L/audit-Codex.py" --rebuild | cmp - "$L/audit-Codex.json"
if python3 -IB "$L/audit-Codex.py" --release > "$N/audit.json" 2> "$N/blocked.err"; then exit 1; fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/blocked.err"
cmp "$N/audit.json" "$L/audit-Codex.json"
```

Run `bash "$L/reproduce-Codex.sh"` to regenerate all 31 reports and the audit. The [full procedure](reproduce-Codex.sh) uses a fresh temporary directory, local mock stores, [recorded shopping simulations](../../../../notes/race52-57-simulation-Codex/evidence.json.xz) and local histories in `../../local-runs` or `ARCHIVES`. The earlier builder creates a temporary folder in `../v34-plan`. No live calls are needed. A different peer inventory can change the temporary builder report. Investigate it separately from changes in behavior.

## Sources and comparisons

| Evidence | How to read it |
| --- | --- |
| [Generator](sources-Codex.py), [pins](sources-Codex.json), [temporary gate](build-Codex.json), [call index](links-Codex.json) | `base` denotes the older reference used by the legacy checks. `u44` is the frozen control. `room` tests reversible layout alone. `r` checks explicit logistics speakers, `c` binds real cancellation separately from quoted text and `g` tests a fresh grant after a verified inspection. `rcg` is the selected combination. The generator verifies each insertion order. |
| [Strict control](strict-Codex.json), [earlier boundaries](boundaries-Codex.json), [new requests](fresh-Codex.py) and [new results](fresh-Codex.json) | [The runner](decisions-Codex.py) verifies the original v44 row references. Combine `arms.u44.refs` with the requested overrides and look up `records`. Read `edges` as one change applied to a parent. `room+b` is unconditional restoration. In [the audit](audit-Codex.py), each subset lists original clean, action-based clean, payment errors, edit errors, both, valid receipts, operations, writes, contacts and total charged cents. Only the original strict set has conflicting preparation flags. |
| [Current-cart trials](continuity-Codex.json), [batch replay](grouped-Codex.json) | [The first runner](continuity-Codex.py) reproduces the v44 read and quantity histories before testing new fees, invalid reads and extra contacts. [The second](grouped-Codex.py) resolves grouped detail reads and verifies exact public outcomes. The audit lists clean, valid purchases, store operations, contacts and charged cents. Per-arm rows override `u44.rows`. |
| [Retry, notice and channel](contacts-Codex.json) | [The runner](contacts-Codex.py) compares the original 114, 60 and 192 histories and adds 54 automatic approvals. The new rows in `extra` override `extra.u44`. Their audited counts are clean, valid orders, unapproved orders, contacts and operations. A correct decline may leave a shopping objective unfulfilled. |
| [Policy alternatives](alternatives-Codex.json) | `x` requires allowed names on all actor fields, `y` converts every cancellation marker to a cart stop, `xy` combines them and `z` unconditionally clears a marked print veto. Retain the lost cases. |
| [Optional](optional-Codex.json), [exceptions](exceptions-Codex.json) and [different prices and horizons](products-Codex.json) | `f` tries broad recovery of a preference after empty interpretation. `p` narrows eligibility and reserves steps. Both are tested alone and with the selected reply changes. The [five-horizon store](products-Codex.py) exposes additional search on previously correct cheap-item purchases. |
| [History](history-Codex.json), [limits](limits-Codex.json), [ownership](owners-Codex.json) and [dialogue](dialogue-Codex.json) | [The earlier panels](panels-Codex.py) preserve original goals and verify frozen v44 against earlier digests. Changed paths include both original and new references. Effort totals count operations, mock requests and recorded cost. Some stores expose zero cost by construction. |

The [archived runner](controls-Codex.sh) covers [grant sequences](grants-Codex.json), [unseen cases](unseen-Codex.json), [interactions](interaction-Codex.json), [public entry](public-entry-Codex.json), [extra cases](extra-Codex.json), [matrix](matrix-Codex.json), [reserve](reserve-Codex.json), [endpoints](endpoints-Codex.json), [preservation](preserve-Codex.json), [paired variants](paired-Codex.json) and the [seed union](union-Codex.json). [v29 replay](grid-Codex.json) and [earlier records](past-Codex.json) stop reuse on a changed model request. The audit lists attempted histories, completed histories, wins and changed requests by version. [Transfer checks](transfer-Codex.json) reproduce earlier increment and renewal evidence and isolate recorded questions and catalog facts. The suites overlap. Neither mock spend nor their success fractions estimate a live race result.
