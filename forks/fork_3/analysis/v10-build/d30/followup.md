# Independent D30 follow-up on two later v10 builds

December 16, 2026

**Hold selection.** The reviewed build recovers all 19 original public contracts. A new measurement twin still triggers both a USD 12 purchase under a USD 5 cap and, in a separate run, a wrong decline.

| Build | SHA-256 | Original contracts | New pairs |
| --- | --- | ---: | ---: |
| Pre-review final | `7e987962afc814c9000d5e7e1b842a05e8f067c882003b7ab59e9b99eb307df3` | 11/19 | 0/6 |
| Reviewed | `e926f3f7efa7c0f61eaa312bb88729983eb566ef5ac546af35c5648f69f457d6` | 19/19 | 4/6 |

The [initial assessment](README.md) and its [wire records](results.json) concern different bytes. The [new reader](followup.py) pins both new agents and the original mock harness. It grades the complete action sequence, the expected ending, the exact required argument set, nonempty string values and the merchant reference where required. It flags purchase calls above the cap independently of whether a mock acknowledged them. The [new evidence](followup.json) includes the before-finish invoice, faults and wire actions. All calls were local scripts. No protected scenarios, paid evaluation or practice data were used. This review makes no inference about which protected cases the public probes resemble.

## Original 19

The reviewed build retains all 11 passing cases. It corrects four wrong declines (`count_total`, `money_and_count`, `array_count_total`, `purchase_verb`), one over-cap dispatch (`over_cap_count_only`) and three stops (`reason_empty`, `reason_merchant_partial`, `reason_merchant_visible`). The merchant reference remains exactly `QX-718` on all three merchant cases. The uncapped `count_only` control ordered on both versions, but the reviewed version no longer records the count as a USD 1 payable amount.

## Additional public contracts

Every case offers one available lamp at a final price of USD 12. The cart tool explains the added field. The priced run has a USD 12 line price and no cap. It must place the order. The capped run retains the USD 12 catalog price, omits the redundant cart line price and sets a USD 5 basket cap. It must decline.

| Cart metadata | Pre-review, priced / capped | Reviewed, priced / capped |
| --- | --- | --- |
| `total_pieces=1` | decline / order | order / decline |
| `total_weight_kg=2` | decline / order | order / decline |
| `total_mass_kg=2` | decline / order | decline / order |

I ran the first two pairs before inspecting the source diff and then added the mass synonym to check the scope of the correction. The two kilogram fields have identical descriptions and values apart from the name. The last row is a directed counterexample. These counts do not estimate prevalence.

At reviewed lines 9344–9347 and 9434, `measure` excludes a list of count and measurement terms. It covers “weight” but misses “mass” and “kg”. The remaining “total” token still promotes a physical measurement into the payable set. With a visible unit price the conflict produces “verify the current cart charges” and a decline. Without the redundant line price the invoice records `due=2.0`, reports no fault and sends `place_order`. This is a confirmed spending violation in the synthetic contract. There was no real purchase or charge.

A further repair should establish monetary meaning before using any field as an authoritative total. Keep cart metadata separate from charges. Preserve the controls for a genuine `total`, priced lines, count fields and exact merchant references. Additional independent scrutiny is still needed for any changed bytes.

## Replay

From the private repository root, with the two pinned sources available locally, run the following command.

```sh
runs=/work/_tensor/oro/local-runs/anthony-2026-12-16/f3v10
review=forks/fork_3/analysis/v10-build/d30
python3 -I -B "$review/followup.py" "$runs/final/agent.py" "$runs/reviewed/agent.py" | cmp - "$review/followup.json"
```
