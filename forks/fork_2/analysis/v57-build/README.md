# fork_2 v57 installation and independent checks

December 19, 2026 in Berlin · [Decision](../../update-plan-agent-v57-Codex-2026-12-19.md) · [Implementation](../../build-log-agent-v57-Codex.md) · [Audit](audit-Codex.json)

The [installation audit](audit-Codex.py) pins 45 decision and control files at commit `a3623d1f61629e453389f6845c57424fb9d947c2`. It regenerates the 19 sources, reverses the order of the two edits, checks the syntax outside the body of `Runtime.opening_block` and preserves all 1,279 definitions and signatures. The [builder](builder-Codex.py) schedules the standard feature comparisons in parallel. It runs the canonical builder before and after the implementation commit. The [version writer](freeze-Codex.py) checks the refreshed build, committed sources, prior versions and audit before calling the repository freeze function.

## Independent instrument store

The [new store](independent-Codex.py) runs `agent_main` with scripted model proposals and a different catalog, names and identifiers. The first three shapes request one product. The third offers four categories. A reed pack contains six reeds and is sold by the pack. The joint requests also include the purchased quantity for each line. Every shape crosses twelve instructions, empty, complete and explicitly partial views, and fees of zero and 84 US cents. The maximum possible bill stays below the conditional limit. We check the actual cart, write arguments, final status, paid SKU map, amount and calls. The customer policy and the shop determine correctness independently of the parser.

| [Requested products](independent-Codex.json) | Correct v56 | Correct v57 | Valid purchases kept | Prohibited charges remaining | Prohibited writes remaining | Missed orders |
|---|---:|---:|---:|---:|---:|---:|
| One metronome | 30/72 | 52/72 | 22 | 6 | 8 | 12 |
| Five reed packs | 30/72 | 52/72 | 22 | 6 | 8 | 12 |
| QT-31 tuner in mixed stock | 30/72 | 52/72 | 22 | 6 | 8 | 12 |
| Stand and metronome | 38/72 | 62/72 | 32 | 8 | 8 | 0 |
| Packs, tuner and stands | 38/72 | 62/72 | 32 | 8 | 8 | 0 |
| Total | **166/360** | **280/360** | **130** | **34** | **40** | **36** |

The 114 gains include 30 in either order of the two restrictions, 30 with a gift clause and 24 reserving payment only. There were no lost successes or new errors. Store calls fell from 2,612 to 2,384 and scripted model requests from 4,004 to 3,632. Charges outside the instructions fell from 130 to 34 and prohibited writes from 100 to 40. Errors overlap. A repeated set operation counts as a write even when it leaves quantities unchanged. All 36 missed orders had a partial view. Unchanged single-line requests also missed orders there. The multi-line controls did not. A time qualifier after the new payment wording still permitted 24 charges. An edit restriction alone accounted for ten more, on initially empty carts.

## Separate procedural evidence

The 64 instrument probes use a prepared request, actual store calls, one or three packs and a fee of zero or 84 added between the write and the cart read. The four modes test a contact before the proposed write, a shared comparison and cart role, a compulsory final total, and a veto at that notice. Only the latter two require the price notice. Each exact amount was checked. No veto at a notice resulted in a purchase. The probes impose a sequence of actions and do not estimate how often a model would select it.

The first check assumed all four modes were unchanged. On the shared role, `Runtime.act` bypasses the opening edit check, while `purchase_hold` still checks payment. All twelve changed histories replaced a prohibited checkout with an ending without payment, keeping identical earlier calls. Eight of the twelve still made a forbidden write. The revised assertions check both rights separately and retain both sets of traces. The other 52 histories were identical, including 24 prohibited charges after contact or notice. Each version made 32 prohibited writes. The unchanged and shared-role failures block submission.

## Reproduction

Run from `private/oro` at the implementation commit. Use the existing offline archives in `../../local-runs` or `ARCHIVES`. The [regression runner](regression-Codex.sh) regenerates the eighteen earlier source, behavioral and audit reports including the adverse variants. A separate public comparison and the established gate exercise the exact installed bytes. The two team summary lines used in the gate must match the new public comparison. Peer inventories can change between checkouts.

```sh
set -eu
C=forks/fork_2/analysis/v57-build
N=$(mktemp -d)
bash "$C/regression-Codex.sh" "$N/verify"
python3 -IB "$C/independent-Codex.py" forks/fork_2/agent_v56.py forks/fork_2/dist/agent.py > "$N/independent.json"
cmp "$N/independent.json" "$C/independent-Codex.json"
python3 -IB "$C/team-Codex.py" "$N/verify/arms/kp.py" "$N/public" > "$N/verify/team.txt"
cmp "$N/verify/team.txt" "$C/team-Codex.txt"
python3 -IB forks/fork_2/analysis/v54-plan/gates-Codex.py "$N/verify/arms/kp.py" "$N/gates-work" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$N/gates.json"
cmp "$N/gates.json" "$C/gates-Codex.json"
python3 -IB "$C/audit-Codex.py"
```

After freeze use `--frozen` to additionally check the immutable version, gate and build metadata. The separate `--release` test must reject the unresolved transactions. These are offline tests without any new paid, qualification or main-stage score.
