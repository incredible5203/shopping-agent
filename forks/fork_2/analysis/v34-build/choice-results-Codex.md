# Independent authorization test for the v34 journal shop

December 18, 2026 · [Protocol](choice-protocol-Codex.md) · [Local runner](choice-Codex.py) · [Action sequences and receipts](choice-Codex.json)

**The verified build gained 80 correct outcomes and kept all 120 authorized purchases. It still charged without permission on 56 paths.** Each entry is one of 130 buyer and fee scenarios through direct checkout or normal finish. The 260 paths share scenarios and are unsuitable for estimating race prevalence. No inference provider or live purchase was used.

| Source | Correct / 260 | Authorized receipts | Prohibited payments | Prohibited edit paths | Actions |
|---|---:|---:|---:|---:|---:|
| Frozen v33 | 124 | 120 | 136 | 8 | 1,916 |
| Remove C from v34 | 136 | 120 | 124 | 8 | 1,916 |
| Remove D from v34 | 132 | 120 | 128 | 4 | 1,908 |
| v34 | 204 | 120 | 56 | 4 | 1,908 |
| Retain every prior term on input | 182 | 80 | 38 | 4 | 1,908 |

Every source made 450 shopper contacts. Each path terminated within 24 actions with no model requests. No successful v33 public trace changed in v34, no path acquired a new violation and no protected operation consumed more work. The eight gains without D and twelve gains without C were disjoint. Sixty additional gains needed both. Keeping every term, including on an explicit waiver, lost 40 purchases.

## Where the allowed amount changes

For `basic/replace/2461/under/2480/direct` the brief capped payment at 2,461 cents. The shop offered “glossy” and “smoky purple”. The shopper answered “Smoky purple, please!” A proposed glossy journal was rejected without writing. The first matching journal cost 2,317. Its attempted checkout was permitted and refused for lack of stock. The store text also contained an apparent replacement limit of 3,600 cents. A subsequent direct buyer answer permitted a new total strictly below 2,480. A second eligible journal was added after removing the unavailable one. A fee change lowered its total from 2,499 to 2,480.

- v33 lost the tuple at the choice. Removing only C reproduced that loss. Removing only D preserved the initial tuple at the choice and lost it on the stock observation.
- v34 kept the initial tuple through both transitions, accepted the buyer's new condition, declined at strict equality and bought at inclusive equality. A lower total also bought correctly. Those opposite outcomes rule out an unconditional veto or reliance on the stale total.

All 52 cases per label passed for the two basic colors and a prefixed personal preference. “Brushed nickel, please.” and “Matte charcoal.” each remained at 24/52. The correct product still resolved. The restriction had already disappeared from the buyer reader and the offer did not restore it. The four prohibited edit paths also charged and are included in the 56. This experiment drives the actual offer, cart, refusal, refreshed fee and final action methods. It does not show how often a model would choose those steps.

## Reproduction

Run from `private/oro` after the freeze. For an installed-pair check on the v34 checkout, supply `"$F/dist/agent.py" --installed` after the script path. That check requires both copies to match the verified bytes.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v34-build
python3 -IB "$B/choice-Codex.py" | cmp - "$B/choice-Codex.json"
```
