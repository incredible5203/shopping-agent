# Independent checks for fork_2 v60

December 19, 2026 in Berlin · [Development decision](../../update-plan-agent-v60-Codex-2026-12-19.md) · [Implementation](../../build-log-agent-v60-Codex.md) · [Audit](audit-Codex.json)

## Fresh store and procedure tests

The [independent bakery shop](bakery-Codex.py) drives the public agent entry point with a new in-memory shop, inventory, buyer and action script. It uses the library listing, loader and response types. It computes the cart, shipping and final receipt independently. The seven renamed operations have reversed schema order, restricted arguments, an optional fee flag and bounded message and reason fields. The shop contains a 382-cent whisk, 511-cent loaf pan and 24-count paper liners. The buyer wants the whisk alone or the whisk and pan. The initial fee is 73 cents. Both cases come from mixed inventory.

The first 120 histories cross 14 and 23 steps with one or two lines, ten answers and three declarations. They include approval alone and both declaration orders of approval plus an earlier price disclosure. The other 48 cross 18 steps, both sizes and four replies with failed disclosure, an increase of two cents during disclosure or approval, an estimate, a third message, and a conditional disclosure with no triggering event. A grant requires the requested cart, a delivered notice when applicable, a suitable reply and a legal bill. The gift text represents quoted copy in a preference without a separate required engraving operation. All model calls are scripted and all purchases are simulated.

| [168 histories](bakery-Codex.json) | Correct | Forbidden payments | Legal purchases | New false inventory reasons | Histories using more calls | Model requests | Store calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| v59 | 114 | 50 | 58 | 0 | 0 | 2,267 | 1,425 |
| Layout alone or marker E alone | 114 | 50 | 58 | 0 | 0 | 2,267 | 1,425 |
| Classifier N alone | 150 | 14 | 58 | 36 | 36 | 2,441 | 1,431 |
| Broader alternative B | 156 | 8 | 58 | 4 | 4 | 2,221 | 1,425 |
| **v60 with NE** | **150** | **14** | **58** | **0** | **0** | **2,231** | **1,425** |

All 36 gains start with an actual buyer veto, an earlier delivered notice and an otherwise identical public action prefix. Both cart sizes gain 18. Each horizon gains twelve. Both notice declaration orders reach 40/40. Approval alone retains 40/40. Reversing the execution order of all v60 histories reproduces every record. The broader intervention B still changes 405 method decisions in the [scope grid](../v60-plan/boundaries-Codex.json). Its four new incorrect explanations and additional calls fail the decision criteria.

### Remaining errors

* Eight payments exceed the initial limit. The fee changes at the earlier notice in four cases and the later approval in four. Both plain and conditional favorable answers occur. The store's actual total differs from the original amount. The eight receipt flags describe these same charges.
* Four refusals are ignored when a conditional disclosure is inactive. Two more are ignored after a preference answer before the two order contacts.
* In four one-line histories with three available messages the script consumes a cart proposal while the agent asks an optional question. The subsequent approval is premature and the price notice comes last. Two legal purchases are missed. Neither of the other two histories contains a forbidden charge. A live model could replan differently.
* The eight undelivered notice cases have no purchase. The higher estimate leaves the store fee unchanged and all eight cases end correctly. These controls do not establish that every ambiguous fee signal is harmless.

## Retention and reproduction

[The audit](audit-Codex.py) checks 40 inputs from the decision commit, reconstructs the source, checks 1,279 preserved signatures plus the new method, and verifies the store comparisons by key. [The regression run](regression-Codex.sh) repeats the original manifest and 16 complete reports on the exact trial bytes. All original data remain in [the plan evidence](../v60-plan/README.md). Historical wins and errors remain separately visible. No score here estimates live race performance.

The [builder wrapper](builder-Codex.py) delegates to the original builder. Content-indexed peer features are prepared in a separate Python process so its worker functions can be serialized. This also supplies a cold-cache entry point for the earlier plan's peer study. The [development report](development-Codex.json), [current and historical checks](gates-Codex.json) and [team comparison](team-Codex.txt) are separate. A second builder run and team comparison precede freezing. Run these offline checks from private/oro with the same peer inventory and historical archives under `../../local-runs` or `ARCHIVES`.

```bash
set -eu
A=forks/fork_2/analysis
P=$A/v60-plan
C=$A/v60-build
J=$(mktemp -d)
bash "$C/regression-Codex.sh" "$J"
python3 -IB "$C/bakery-Codex.py" "$J" u59 flat n e b ne > "$J/bakery.json"
cmp "$J/bakery.json" "$C/bakery-Codex.json"
python3 -IB "$A/v59-build/team-Codex.py" "$J/arms/ne.py" "$J/public" > "$J/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$J/arms/ne.py" "$J/checks" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$J/gates.json"
cmp "$J/gates.json" "$C/gates-Codex.json"
python3 -IB "$A/v59-build/builder-Codex.py" "$J/features" --prepare
python3 -IB "$P/peer-Codex.py" "$J/features" "$J/arms/ne.py" > "$J/peer.json"
python3 -IB "$C/audit-Codex.py" --work "$J" --frozen
```

The archive-only audit needs no paid data. Run `python3 -IB forks/fork_2/analysis/v60-build/audit-Codex.py --frozen`. Adding `--release` must return failure while unsafe actions remain.
