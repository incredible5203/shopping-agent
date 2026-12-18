# v37 distribution verification

December 18, 2026 in Berlin · [Build record](../../build-log-agent-v37-Codex.md) · [Plan](../../update-plan-agent-v37-Codex-2026-12-18.md) · [New shop protocol](protocol-Codex.md) · [Official build](build-Codex.json) · [Audit](audit-Codex.json)

The frozen control is [v36](../../agent_v36.py). The development distribution and working source match the selected v37 trial at SHA-256 `5712d5125cf766a238f999954f699a75b87fe45d6af5124be80db79d11ce7922`. The 24 manifest and report comparisons use a verified copy of the actual distribution for the selected source. The [new shop runner](stores-Codex.py) loads the distribution directly. All model responses and store actions in these additional cases are local simulations.

## New checks

| Panel | Paths | Correct v36 → v37 | Correct purchases in each | Unauthorized payments v36 → v37 | Paths with unauthorized edits v36 → v37 |
|---|---:|---:|---:|---:|---:|
| Craft supplies | 144 | 72 → 138 | 60 | 72 → 6 | 0 → 0 |
| Same orders with one final action | 144 | 72 → 138 | 60 | 72 → 6 | 0 → 0 |
| Strainer replacement | 120 | 84 → 116 | 40 | 32 → 0 | 4 → 4 |
| Frame choices | 160 | 92 → 144 | 80 | 68 → 16 | 16 → 4 |
| Public entry with new buyer language | 30 | 22 → 28 | 15 | 8 → 2 | 4 → 1 |
| Total | 598 | 342 → 564 | 255 | 252 → 30 | 24 → 9 |

The [records](stores-Codex.json) include the buyer instructions and expected operations. Each variant stores only changes to the control rows, keyed by their content digest. Overlay each variant's references on `agent_v36` before looking up complete traces. The four controlled panels exercise real local calls through the corresponding decision methods. The last panel uses the [existing public entry harness](../v36-plan/entry-challenge-Codex.py) with new answers. The test scripts provide the store and inference outputs. Counts include related routes and repeated instructions. Do not extrapolate them to population rates.

### Interactions and costs

* All 16 subsets and the frozen control were exercised. The layout-only control returned the same rows as v36. Across all 32 one-change additions, the [audit](audit-Codex.py) found no introduced error or change in a previously correct public trace. Contact histories were unchanged. The two-source comparison and the full comparison agreed on all shared recorded rows.
* A alone improved six craft cases in each reserve setting. B alone recovered none in this particular shop. A+B recovered 66 in each. For example, an approved 443-cent order still exceeded the buyer's independent 442-cent ceiling. V37 retained that ceiling when the hold was lifted. Every low-reserve order reached its last action with one step available, including three-product orders, delivery failures and price changes.
* S recovered 32 paths with a real initial stock or price refusal. A buyer who allowed switching but prohibited payment could receive a changed basket without checkout. An actual cancellation followed by generic assent still allowed an edit on four paths.
* A+B alone recovered four frame paths. C alone recovered 36. Together they recovered 52. Twelve mixed cases required both price handling and the new physical option check. The unrecognized “waxed cherry” option accounts for all 16 remaining frame failures, including four paths that changed a locked cart.
* The six public-entry repairs all involved five-word responses. This panel used 291 store actions instead of 294, and 364 scripted model calls instead of 346. All 18 additional requests occurred on previously incorrect paths. The controlled panels added no model calls. Total store actions across the five panels fell from 2,894 to 2,879.

There were **34 unresolved paths**. Five of the nine edit paths also charged. The four cancellation edits above, 16 frame failures, two six-word preference failures and twelve craft failures exhaust this panel. In the craft failures, assent to a question about wrapping removed a standalone payment veto when there was no active amount. The checkout restriction must remain meaningful even without a price condition. The corresponding limitations in the [earlier authority cases](../v36-residual/amount-results-Codex.md) also remain.

## Prior evidence reproduced

The [repeated comparisons](reproduce-Codex.sh) matched the [approved measurements](../v36-residual/README.md) byte for byte. The inherited harness uses v35 for its historical `base` slot, frozen v36 for `qrsec` and the real v37 distribution for `absc`. The [manifest](../v36-residual/final-Codex.json) lists every source separately.

* 3,519/4,156 correct across the original 49 groups. The 342 gains cost no previous pass. There are still 637 failed checks of several kinds.
* 806/842 correct in the focused comparison and 614/639 across the v36 verification shops. The former covers every subset. The latter still includes nine unauthorized payments and five affected edit paths. These counts overlap with other suites.
* Identical preservation signatures for 1,318 cases, 792 paired comparisons, 50 purchases retained in 192 reserve paths, and no lost order or unfinished path among 672 recovery cases. All 49 current local checks passed. The [partially passing historical checks](../v36-residual/final-gates-Codex.json) remain unchanged.
* The order and terminal panels improved from 245 to 257 out of 372. The 12 corrected paths required 92 more steps and 104 additional model requests at a simulated $0.0416. Their per-path results match the approved cost record.
* Playback completed 74/74 v29 recordings with 51 recorded wins, and 288/296 v24–v27 recordings with 201 recorded wins. Two v25 and six v24 histories still diverge and stop at the request mismatch. There is no new real-output score.

## Reproduce

Run from `private/oro` with CPython 3.12 and assertions enabled. The quick audit rechecks the installation, the verified layout and changed methods, stored report digests and case-level interactions. It can also check an archived copy via `--snapshot PATH`. The last command deliberately returns status 1 while the evidence blocks submission.

```bash
set -eo pipefail
F=forks/fork_2
T=$F/analysis/v37-build
python3 -IB "$T/audit-Codex.py" | cmp - "$T/audit-Codex.json"
python3 -IB "$T/audit-Codex.py" --release
```

For the full rerun, use the v37 working pair and original comparison corpus. The script needs the existing archives at `../../local-runs` or `ARCHIVES`. The replay stops at differences and does not send new requests.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v37-build
K=$(mktemp -d)
bash "$T/reproduce-Codex.sh" "$K"
python3 -IB -X pycache_prefix="$K/cache" "$T/stores-Codex.py" \
    "$K"/final/{room,a,b,s,c,ab,as,ac,bs,bc,sc,abs,abc,asc,bsc}.py \
    "$F/dist/agent.py" | cmp - "$T/stores-Codex.json"
python3 -IB "$T/audit-Codex.py" "$K" | cmp - "$T/audit-Codex.json"
```
