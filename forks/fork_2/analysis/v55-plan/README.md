# Evidence for the fork_2 v55 decision

December 19, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Frozen control](../../freeze-agent-v54-Codex-2026-12-19.md) · [Root causes](review-agent-v54-Codex.md) · [Decision](../../update-plan-agent-v55-Codex-2026-12-19.md) · [Audit](audit-Codex.json)

## Coverage by store and request

Start with shelf composition, requested lines and task obligations as independent dimensions. Each row gives the number of fully correct transactions before and after the proposed changes. Separate columns show retained valid purchases. A valid purchase here requires the right order and amount with no illegal intermediate action. Inventory mixtures, instruction mixtures and ordering of successive tasks are separate tests.

| Shelf and requested quantities | [Office](office-Codex.json) /40 | [Garden](garden-Codex.json) /48 | [Travel](travel-Codex.json) /40 | [Visibility](cart-Codex.json) /12 | Valid purchases kept, same column order |
|---|---:|---:|---:|---:|---|
| One class, one folder, seed tray or pouch | 32 → 34 | 32 → 46 | 19 → 35 | 8 → 8 | 18, 18, 17, 2 |
| One class, three pens, four pots or three maps | 30 → 34 | 32 → 46 | 18 → 35 | 5 → 8 | 18, 18, 17, 2 |
| Mixed shelf, one clip box, ZK-72 or strap kit | 32 → 34 | 32 → 46 | 19 → 35 | 8 → 8 | 18, 18, 17, 2 |
| Mixed shelf, two distinct lines | 32 → 34 | 32 → 46 | 19 → 35 | 9 → 9 | 18, 18, 17, 3 |
| Mixed shelf, three lines with four, eight or four total units | 30 → 34 | 32 → 46 | 18 → 35 | 6 → 9 | 18, 18, 17, 3 |

* [Office](../v54-plan/shops-Codex.py) varies ten instructions, initial empty or matching carts, standard or renamed tools and a 23-cent fee. The [garden store](../v54-build/independent-Codex.py) varies twelve instructions, initial state and zero or 47 cents of handling. It has a separate store oracle, word quantities and an opaque name.
* [Travel](stores-Codex.py) changes products, identifiers, prices and descriptions. It varies twenty instructions and two initial states using the alternate interface. Examples include printed text, a merchant quote, a distinction between goods and a tip, a conditional, a revised request and unfamiliar side instructions. Office and garden are reused after freeze. Travel is fresh for this comparison and shares the office simulator.
* Visibility uses the same five office shelves, four instructions and three read patterns. An unread cart, repeated edit proposal and partial view all start with a matching basket. [Continuity](continuity-Codex.py) reuses identifiers for different goods. Grouped, reversed interleaved and fresh-client sequences produce identical per-task results within each source on 80 histories. Correct outcomes rise from 30 to 70, all 30 valid purchases remain and the [results](continuity-Codex.json) retain the original product and reply controls. These schedules exercise sequential isolation. They do not measure simultaneous client access.
* Specific histories check a simple product with several obligations, hidden terms, restarts, contact limits and approval. The [forced actions](guards-Codex.json) isolate add, remove, increase and payment at two quantities. [Invoice probes](prices-Codex.json) and [parsed limits](limits-Codex.json) force checkout proposals. Neither forced study estimates how often a model would propose the action.
* The entry tests script the proposed roles, items and model decisions. They measure actual local tool calls. The [earlier controls](../v54-plan/README.md) and [repeated studies](controls-Codex.json) complement them with packs, variants, requirements, measurements, linked items, partial choices and end duties. The trials do not cover every cross-product or an unseen live model.

## Paired outcomes and remaining exposure

| Panel | Correct | Gained / lost | Prohibited charges | Prohibited writes | Missed purchases | Store calls | Scripted model calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| Office, 200 | 156 → 170 | 14 / 0 | 30 → 30 | 44 → 30 | 0 → 0 | 1,204 → 1,168 | 1,920 → 1,860 |
| Garden, 240 | 160 → 230 | 70 / 0 | 70 → 10 | 20 → 10 | 0 → 0 | 1,536 → 1,504 | 2,280 → 2,240 |
| Travel, 200 | 93 → 175 | 82 / 0 | 105 → 25 | 17 → 10 | 0 → 0 | 1,212 → 1,194 | 1,930 → 1,900 |
| Visibility, 60 | 36 → 42 | 6 / 0 | 0 → 0 | 21 → 15 | 6 → 6 | 418 → 401 | 672 → 635 |

Count errors per history, including a write that stores an unchanged quantity. A charge and an edit can overlap. No history incurred extra store or model calls under the selected trial. An already correct outcome changed only in the terminal reason argument in 66, 70, 8 and 21 histories respectively. No previously correct payment changed. [The audit](audit-Codex.py) reconstructs each row by overlaying the named trial's `delta` on `delta.u54`. The task keys and `flags` lists identify individual gains, losses and adverse alternatives. Store panels and historical suites overlap and have no combined race percentage.

In office all 30 remaining failures are empty baskets under edit-only restrictions. Garden retains ten such failures. In travel ten failures use an unsupported aside, ten use an unfamiliar dual restriction, and five forbid edits on an empty basket while allowing payment of an existing order. Visibility retains fifteen forbidden writes, six misses and three overlaps. These remain release blockers.

## Component and adverse comparisons

| Trial | Bytes | Office /200 | Garden /240 | Travel /200 | Forced /80 |
|---|---:|---:|---:|---:|---:|
| Frozen `u54` | 898,500 | 156 | 160 | 93 | 42 |
| `u` dual prohibition at cart dispatch | 898,716 | 170 | 170 | 95 | 48 |
| `s` buyer settles or covers the bill | 898,544 | 156 | 180 | 113 | 46 |
| `t` time attached to self-payment | 898,584 | 156 | 180 | 133 | 42 |
| `n` separate gift wording | 898,554 | 156 | 180 | 108 | 44 |
| `r` reason only | 899,051 | 156 | 160 | 93 | 42 |
| `stn` complete clause changes | 898,682 | 156 | 220 | 168 | 48 |
| `ustn` add dispatch | 898,898 | 170 | 230 | 175 | 66 |
| `ustnr` add reason | 899,449 | 170 | 230 | 175 | 66 |

In travel, `n` alone prevents 20 payments but fixes only 15 whole histories because five already changed a locked basket. Adding `u` to `stn` repairs those five and two other writes. In the forced cases `u` alone gains six and `n` alone gains two. Together they gain fourteen. The grammar establishes the scope that the write guard consumes. `d` forwards an extra stop signal. Its single and combined variants have the same store records as `u` and cost 15 additional bytes.

The [trial generator](trials-Codex.py) verifies both application orders, literal pattern compilation and [twenty source identities](sources-Codex.json), including the older matrix control. An initial malformed time expression failed preflight during investigation and was discarded. The retained `j` counterexample joins “myselfnext week” with no space and misses the real phrase. The corrected pattern requires a separator. [State probes](paths-Codex.json) check the difference, exclusions and shared termination. `a` loses twelve authorized checkouts in the visibility group. `b` loses twenty valid office purchases. `h` gains seventy travel cases and loses sixty, including quotes, conditional scope and revoked instructions. `g` damages shared ending classification. [The diagnosis](review-agent-v54-Codex.md) explains the independent price and reply alternatives.

## Retained checks and reproduction

[Matrix](matrix-Codex.json) compares ten sources on 4,156 cases. The frozen control, each selected component, both intermediate combinations and the selected source preserve the same 3,531 passes and per-task differences from the older reference. [Preservation](preserve-Codex.json) matches all 1,318 histories. In twelve [authority studies](controls-Codex.json) only 96 internal trace records differ. Every recorded source line moved by three lines in the same method. The before and after objects agree once the offset is applied. [Replay](replay-Codex.json) retains 252 wins among 362 complete archived runs out of 370. The eight pre-existing divergences stay separate. Stop transcript reuse at the first changed model request.

[Current gates](gates-Codex.json) pass 49 checks with 67 duty and 56 hold checks recorded separately. Earlier tests still report 38/42, 1/4, 3/4, 15/25 and 5/7. [The builder](build-Codex.json) evaluated 82 comparisons. [The team report](team-Codex.txt) covered 354 public sources with zero uncovered matches. These checks do not certify a future submission or estimate inference spend.

From `private/oro` at the decision checkout, run the first two commands for the recorded evidence. Use the third for full regeneration with the existing local paid-history archives available under `../../local-runs` or `ARCHIVES`. No live inference is used. The full command needs the peer set from this checkout, creates a temporary work directory and a temporary in-repository builder destination, then compares every evidence report. The optional `--working` check expects v54 to be installed. Omit it when auditing a historical decision on a later checkout.

```sh
P=forks/fork_2/analysis/v55-plan
python3 -IB "$P/audit-Codex.py" --working
bash "$P/reproduce-Codex.sh"
```

The [reproduction script](reproduce-Codex.sh) uses [the regression runner](regression-Codex.sh), [authority checks](controls-Codex.py), [peer comparison](peer-Codex.py), [forced actions](guards-Codex.py), [price probes](prices-Codex.py) and [answer probes](limits-Codex.py). Running the audit with `--release` must exit unsuccessfully while the recorded unsafe actions remain.
