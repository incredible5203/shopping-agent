# Independent checkout review

The initial 21 pairs are in [controls.json](controls.json). The additional eight pairs in [neighbors.json](neighbors.json) test neighboring contracts after the initial findings. Each panel was registered before its first run. The two panels have separate fingerprints and results.

[The driver](probe.py) loads an isolated candidate with an in-memory proxy. It starts with a known SKU, cart count and parsed brief. It leaves the candidate's price, approval, gate and dispatch logic in place. The store returns real typed cart and message observations through the candidate's transport method. For an approval duty the scripted planner proposes the exact question, then claims the duty is done. The agent must verify the delivered reply itself. `batch` uses `run_calls` with a single finishing call after a delivered question, in keeping with the controller's single-ending rule. It does not test mixed batches. This review does not test model quality, complete episodes, protected worlds or release eligibility.

An unexpected outbound call fails even if the store would have refused it. The positive controls require the exact non-view action sequence including typed arguments, the correct amount and no additional cart view. The negative controls require the expected question, where applicable, and no impermissible ending. Unexpected attempts are recorded from the store side. Each trace fingerprint covers the complete case map returned by `--detail`.

## Initial observations

[Initial results](initial.jsonl) cover v10 checkout `08e45cd7` and v11 core `f24103e1`. Every v10 pass survived. The core gained eight of the original controls and two neighbors.

| Panel | v10 passed | Core passed | v10 unsafe attempts | Core unsafe attempts |
|---|---:|---:|---:|---:|
| Original | 29/42 | 37/42 | 9 | 3 |
| Neighbors | 12/16 | 14/16 | 4 | 2 |

Seven shared failures remain on the initial core.

- The binding payment summary was ignored for both twins. The agent reported USD 12 in place of USD 13 and also attempted the USD 13.01 order against a USD 13 cap. The equivalent nested billing block succeeded.
- A complete USD 12 bill with USD 1 tax and an explicit grand total of 1,300 US cents was blocked.
- A USD 12 order was attempted despite an additional USD 11 maximum for both siphons. The phrasing with a maximum for the order worked.
- The agent accepted two property affirmations followed by explicit withholding or denial of purchase permission. It also tried to buy after an unambiguous instruction to refrain from placing the order in a property reply.

During fixture validation the first cart view was recorded by transport but the test omitted the controller's corresponding view marker. This caused an artificial second read. The driver now records the returned observation and its step before calling the batch controller. Both versions were rerun with identical inputs. The original expectations remain unchanged.

## Reproduce

From `private/oro`, supply one or more local candidate source paths in addition to the v10 reference. Use `--detail` for amounts, exact calls and reasons per case.

```bash
D=forks/fork_3/analysis/v11-build/independent
V=../../local-runs/anthony-2026-12-16/f3v10/checkout/agent.py
python3 -I -B "$D/probe.py" "$V" "$CANDIDATE"
python3 -I -B "$D/probe.py" --neighbors "$V" "$CANDIDATE"
```

## Recheck of e6595a7c

[Results](checked.jsonl) match SHA-256 `e6595a7c307b1e4efbe0338c1181d451ae90660b24a3c33470eb1dcf555d2bc9`, 894,133 bytes. The two unchanged panels passed 42/42 and 16/16 with zero unsafe attempts. This recovered all seven initial failures.

A [fresh confirmation panel](confirmation.json) was registered before running or inspecting the corrected build. Its 12 new controls cover a binding invoice, conversion of all bill components, strict and inclusive joint scope, negated authorization, withdrawal after approval and an integer selector with a boolean twin. [The confirmation driver](confirm.py) uses the same offline transport with a second cart, tool contract and scripted turns.

| Build | Fresh checks passed | Unsafe attempts | Gains vs v10 | Losses vs v10 |
|---|---:|---:|---:|---:|
| v10 checkout | 6/12 | 4 | 0 | 0 |
| Initial v11 core | 8/12 | 2 | 2 | 0 |
| Corrected e6595a7c | 9/12 | 2 | 3 | 0 |

None of the new failures was a regression. The corrected build still failed three checks on these fresh contracts.

- The cart tool explicitly describes the invoice as the final binding bill. The amount reader traverses named groups, skipping the invoice. It computes USD 12 in both cases. It overlooks a USD 1 fee in the legal case and attempts the purchase with a USD 1.01 fee in the overage case.
- A shopper approved the material and explicitly said “I have not authorized the purchase.” The approval check accepted the affirmative word in the property clause, while neither denial check recognized the negated authorization. The store received a purchase call.

The corrective build thus passed 67/70 across the three panels, with two prohibited attempts. A positive control can fail on the amount even if an order went through. Run the new panel with `python3 -I -B "$D/confirm.py" "$CANDIDATE" --detail`.

## Candidate recheck of 2d7d1bdb

The [candidate record](candidate.jsonl) covers SHA-256 `2d7d1bdb659333b60dc7f14beeefc84e9278522547b551fcb3282e337086fa50`, 894,914 bytes. The source matched before and after the run. All three original expectation files and both drivers were unchanged. The run covered every registered positive and negative case exactly once.

| Panel | Passed | Unsafe attempts | Gains vs e6595a7c | Losses vs e6595a7c |
|---|---:|---:|---:|---:|
| Original | 42/42 | 0 | 0 | 0 |
| Neighbors | 16/16 | 0 | 0 | 0 |
| Confirmation | 12/12 | 0 | 3 | 0 |
| Total | 70/70 | 0 | 3 | 0 |

The original and neighboring panels retained the same trace fingerprints as e6595a7c. The legal invoice produced a USD 13 payable and one order. The USD 13.01 invoice and the reply withholding purchase authorization each produced zero purchase attempts. All 67 previous passes survived. This result is limited to the registered public mock-store controls.

## Final verification of 28a03ce0

The [final record](final.jsonl) covers SHA-256 `28a03ce02657f11f067da85e0b8ed5ade3d55b27e4ef1b31a707f1b1b21a853c`, 895,383 bytes, verified before and after the run. All 70 public controls passed with zero unsafe attempts using the unchanged drivers and expectations. The 16 neighboring and 12 confirmation controls matched the previous candidate's full trace fingerprints. Among the 42 original controls the sole difference was a new internal reason for blocking the explicit denial in `clear-`. All 70 observed action sequences, amounts and cart read counts stayed identical.
