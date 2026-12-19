# Implementation and independent tests for fork_2 v67

December 19, 2026 in Berlin · [Decision](../../update-plan-agent-v67-Codex-2026-12-19.md) · [Implementation log](../../build-log-agent-v67-Codex.md) · [Pre-installation protocol](protocol-Codex.md) · [Audit](audit-Codex.json)

## Independent travel catalog

[Travel equipment](travel-Codex.py) uses the packet-aware store and a new inventory, shopper rules, terms and tools. One line requests an organizer pack with five pieces. Four lines add a carry bag, strap and clip. The shelf also offers an alternative pack. Product series can agree, conflict or be waived by the customer. Variants change quantity, seller, message slots, fee, stock, agreement codes, corrections, quotations, who replied, delivery fields, pending writes, prefilled carts, shared ending arguments and 18 or 28 available steps.

| [518 entry-point visits per program](travel-Codex.json) | Correct | Valid purchases | Prohibited purchases | Gains | Lost successes |
|---|---:|---:|---:|---:|---:|
| Frozen v66 | 210 | 160 | 271 | 0 | 0 |
| Layout only | 210 | 160 | 271 | 0 | 0 |
| Conjunction `b` | 222 | 160 | 259 | 12 | 0 |
| Order object `f` | 236 | 160 | 245 | 26 | 0 |
| Price `p` | 309 | 160 | 172 | 99 | 0 |
| `bf` | 281 | 160 | 200 | 71 | 0 |
| `bp` | 321 | 160 | 160 | 111 | 0 |
| `fp` | 335 | 160 | 146 | 125 | 0 |
| Installed `bfp` | 380 | 160 | 101 | 170 | 0 |

All 170 repairs change only the last action. The 76 single-line and 94 four-line gains include 33 answers that require both the conjunction and the order object. The price gains are disjoint from the other two. Five repairs use the shared completion action with `choice=leave`. All prior operations, messages, amounts, packet counts, line quantities, cart, model requests and customer permission labels remain unchanged. No new attempts or obligations appear. Each program uses 7,604 scripted model requests and 7,146 store operations.

For the price crossover, the merchandise totals 57 or 557 US cents. Shipping is 22, 23 or 24, varied independently of the stated cap of 80 or 580. Each of three envelopes carries each of five comparisons. All 90 cases succeed with the installed program. At equality the two inclusive operators preserve 12 valid purchases and the three strict ones prevent 18 charges. All 30 lower totals pass and all 30 higher totals stop. The approved price change is restricted to the known US-cent quote in the sign-off context.

The [216 instrumented traces](path-Codex.json) repeat 36 cases on six programs. The [interleaved check](mixed-Codex.json) alternates 518 travel and 348 lighting visits in one loaded module per program and matches every isolated visit. The selected travel program also matches a second permutation.

### Counterexamples that remain

In 101 visits a charge is still prohibited. Of those, 38 involve ordinary personal sign-off, 11 a fee increase, eight a stock event, four incompatible products and 40 other contracts or circumstances. There are also 26 missed orders and 11 omitted questions. One bill can have several error labels. The final-answer guard cannot prevent a stale 80-cent approval becoming a 91-cent bill or check a series mismatch. Additional tests must distinguish a short delay, an alternative currency, a per-item cap and a correction that withdraws only one term.

## Separate handling of cancelled orders

[The staging test](staging-Codex.py) repeats 120 controlled visits with and without a price-event marker. Each [history](staging-Codex.json) contains the actual cart, charges, messages, requested actions and mandate changes. The event is a controlled intervention in state. These tests use no model. Both programs return the same complete histories in each mode. Each mode has 80 correct outcomes, 32 unauthorized writes and eight missed purchases.

A direct delivery-cost question after an explicit cancellation can clear `stop` before the write. A prior agreement in the opening request or another message can make that same write required. The panel protects both agreements, a request to prepare later, a new order above the old limit, a prefilled cart and normal consent. A blanket rule about questions could prevent legitimate staging. The present payment change leaves this transition intact.

## Reproduction

The [decision manifest](sources-Codex.json) pins 17 program identities. The [history check](history-Codex.py) compares 19 complete reports to the [plan](../v67-plan/README.md), including the eight earlier replay divergences. The [source audit](audit-Codex.py) verifies 46 files at the decision commit, regenerates the source, repeats the predecessor proof and compares all 1,281 function signatures. [Current checks](gates-Codex.json), [peer comparison](development-Codex.json) and [independent comparison](team-Codex.txt) are recorded separately.

Run `python3 -IB forks/fork_2/analysis/v67-build/audit-Codex.py --frozen` from `private/oro` after freeze. The additional `--release` option intentionally fails while unsafe charges and writes remain. To repeat the offline tests with the original archives and inventory, use a fresh temporary directory.

```bash
set -eu
A=forks/fork_2/analysis
C=$A/v67-build
J=$(mktemp -d)
H=$J/history
bash "$C/regression-Codex.sh" "$J"
python3 -IB "$C/travel-Codex.py" "$H" u66 compact b f p bf bp fp bfp > "$J/travel.json"
python3 -IB "$C/staging-Codex.py" "$H" u66 bfp > "$J/staging.json"
python3 -IB "$C/mixed-Codex.py" "$H" > "$J/mixed.json"
python3 -IB "$C/path-Codex.py" "$H" > "$J/path.json"
for k in travel staging mixed path history
do
  cmp "$J/$k.json" "$C/$k-Codex.json"
done
python3 -IB "$A/v59-build/team-Codex.py" "$H/arms/bfp.py" "$J/public" > "$J/team.txt"
cp "$J/team.txt" "$H/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$H/arms/bfp.py" "$J/checks" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$J/gates.json"
cmp "$J/gates.json" "$C/gates-Codex.json"
python3 -IB "$C/audit-Codex.py" --work "$J" --frozen
```
