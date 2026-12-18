# Reproducing the fork 2 v44 decision

December 18, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Review of v43](review-agent-v43-Codex.md) · [Approved scope](../../update-plan-agent-v44-Codex-2026-12-18.md) · [Machine audit](audit-Codex.json)

Use CPython 3.12 from `private/oro`. Assertions are required. The quick check reconstructs the disposable sources from the committed [v43 freeze](../../agent_v43.py), verifies the evidence and confirms the release hold. Add `--working` only while both installed files still equal v43.

```bash
set -euo pipefail
U=forks/fork_2/analysis/v44-plan
N=$(mktemp -d)
python3 -IB "$U/audit-Codex.py" --rebuild | cmp - "$U/audit-Codex.json"
if python3 -IB "$U/audit-Codex.py" --release > "$N/audit.json" 2> "$N/blocked.err"; then exit 1; fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/blocked.err"
cmp "$N/audit.json" "$U/audit-Codex.json"
```

Run `bash "$U/reproduce-Codex.sh"` to regenerate all 29 comparison reports, including the builder. The [procedure](reproduce-Codex.sh) uses a fresh temporary directory, local mock stores, [recorded shopping simulations](../../../../notes/race52-57-simulation-Codex/evidence.json.xz) and the original local histories under `../../local-runs` or `ARCHIVES`. The older builder needs a temporary directory in `../v34-plan`. A later peer inventory can change its comparison report. Inspect any difference explicitly and keep the committed gate as the dated baseline. The runners make no live requests.

## How to read the reports

- [Source generator](sources-Codex.py), [pins](sources-Codex.json), [temporary gate](build-Codex.json) and [call index](links-Codex.json). `base` denotes the older v35 runner reference. `u43` is the frozen control. `room` is reversible layout alone. `n` checks the speaker and delivery chain, `c` binds compound cancellation and personal payment, `q` handles the print instruction followed by a new grant. `ncq` combines all three. Every single-change addition produces the same bytes independent of order.
- [Strict histories](strict-Codex.json) and [new histories](boundaries-Codex.json) use [the same store runner](strict-Codex.py). [Independent inputs](boundaries-Codex.py) set different products, totals and buyer roles. Resolve each case with `arms.u43.refs` plus the chosen arm's overrides into `records`. The key includes route and whether the step budget is tight. `edges` records every added component, lost or gained case and changed clean public action. `room+b` tests unconditional restoration. In [the audit](audit-Codex.py), each `subsets` row records original clean, action-based clean, payment errors, edit errors, both, valid receipts, store steps, writes, contacts and total cents charged. The second score respects the later cancellation while keeping the original eight flags visible.
- [Contacts](contacts-Codex.json), [notices](notices-Codex.json) and [continuity](continuity-Codex.json) record the automatic gate, total before approval and already populated baskets. Combine `u43.rows` with per-arm overrides. The [final-contact runner](contacts-Codex.py) checks raw v43 rows against the frozen evidence. A valid decline can score poorly under the simplified simulator. In the audit, retry and notice rows give clean, valid purchases, unapproved payments and contacts. Final-contact rows give decisions consistent with consent, authorized charges, all charges, operations, contacts and mock requests.
- [Alternative policies](alternatives-Codex.json), [optional selection](optional-Codex.json) and [exception handling](exceptions-Codex.json) retain the rejected trials. `x` requires every actor tag to be an allowed name, `y` stops on every cancellation marker, `d` stops on failed optional delivery, `s` searches the initial request for a conditional prohibition and `f` attempts preference recovery. [Exception inputs](exceptions-Codex.py) include quotations, later withdrawals, equivalent wording and an exception.
- [Older public and store histories](history-Codex.json), [limits](limits-Codex.json), [ownership](owners-Codex.json) and [dialogue](dialogue-Codex.json) use [the original goals and earlier digests](panels-Codex.py). The twelve panels preserve the earlier case identifiers. A changed row has references to the original and new records. Effort totals are store calls, mock requests and recorded cost. Some stores expose zero cost by construction.
- [Archived controls](controls-Codex.sh) cover [grants](grants-Codex.json), [unseen cases](unseen-Codex.json), [interactions](interaction-Codex.json), [public entry](public-entry-Codex.json), [extra cases](extra-Codex.json), [matrix](matrix-Codex.json), [reserve](reserve-Codex.json), [endpoints](endpoints-Codex.json), [preservation](preserve-Codex.json), [paired variants](paired-Codex.json) and the [seed union](union-Codex.json). [v29 replay](grid-Codex.json) and [older replays](past-Codex.json) use exact request matching. The audit lists attempted histories, completed histories, wins and changed requests by version. [Transfer checks](transfer-Codex.json) exercise isolated recorded signals and verify earlier increment and renewal reports.

These datasets overlap. Neither simulated spend nor success fractions estimate a live race result.
