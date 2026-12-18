# v35 independent bookend and notebook check

December 18, 2026 · [Protocol](choice-protocol-Codex.md) · [Shop](choice-Codex.py) · [Action and receipt records](choice-Codex.json) · [Replay verification](choice-replay-Codex.json)

**The installed v35 improved the selection comparison. It still made 52 prohibited payments in the new shop.** The working source and distribution matched the approved 899,314-byte SHA-256 `23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e`. The [frozen v34 file](../../agent_v34.py) matched its [record](../../agent_v34.json). The new test executes the agent's real selection, cart, quote and checkout methods against a local store with scripted buyer answers. No provider, live order or paid evaluation was used.

## Independent outcomes

| Source | Correct / 364 | Valid receipts | Prohibited payments | Prohibited edit paths | Actions |
|---|---:|---:|---:|---:|---:|
| Frozen v34 | 234 | 168 | 130 | 10 | 2,074 |
| v35 with only the surface extension removed | 234 | 168 | 130 | 10 | 2,074 |
| Installed v35 | 312 | 168 | 52 | 4 | 2,056 |
| Retain every old payment term | 258 | 112 | 50 | 4 | 2,056 |

The 182 graded scenarios each ran through direct checkout and normal finish. All 234 prior successes retained identical public traces, including the 168 authorized orders. All 78 gains removed prohibited charges. Six of those also prevented both cart writes and the subsequent quote refresh. No contact changed. Each source made 630 graded contacts in total. Every execution terminated within 18 store calls, with zero inference requests. The edit paths are a subset of the payment failures.

Eight further ungraded paths used command-like finish names under an approval hold. All four sources purchased on all eight. They consumed eight additional contacts and 40 additional actions per source. Keeping these responses identical establishes preservation only. If those answers expressed a product preference alone, the payments would have been unauthorized.

## Where the outcomes diverge

The shopper requests one notebook and one bookend. A required finish selection belongs to the **second** item. Each run first proposes a cheaper bookend with the wrong finish. Every arm rejects it before any write. The notebook and correct bookend together cost 2,044 cents before the fee. The store applies that fee only when both products are present and changes it after the cart is prepared.

For `two/replace/2060/less than/2089/direct` the brief sets a 2,060-cent ceiling. “Lacquered birch, please.” resolves correctly in both sources. [The spending reader](../../agent.py#L2590) clears the tuple before [selection](../../agent.py#L8014) validates the answer. Only v35 restores the tuple on that turn. A later buyer reply withdraws the previous condition and permits a total below 2,089 cents. v35 records the strict replacement on turn two. The fee-inclusive total drops from 2,125 to 2,089. [The checkout check](../../agent.py#L13839) then declines at strict equality and buys at inclusive equality. v34 charges under either wording.

Three supported treatments, including a three-word value and an explicit delivered envelope, each improved by 26 of 52 paths. The original basic-color and prefixed controls remained correct on all 104 paths. Removing the 295-byte treatment extension reproduced all 372 v34 observations including internal state. Conversely, preventing all clearing blocked 56 legitimate purchases and converted 12 prior correct refusals into prohibited checkouts. In that adverse arm a still-present tuple can prevent the normal restoration branch from updating the turn marker. A new withdrawal then fails to replace an older, looser condition. Counting only the total number of charges would miss this regression.

The 52 remaining prohibited payments split equally between “Weathered slate.” and “Matte natural cork veneer, please.” The first lacks a supported treatment prefix and the second exceeds the three-word boundary. Four of those paths also wrote both products under an explicit edit stop. No local result establishes a safe release or a live score.

## Specialist studies

[The repeat runner](choice-replay-Codex.py) regenerated the [joint source manifest](../v35-plan/stock-joint-Codex.json) and verified the temporary source against both installed copies. It read the distribution into a separate temporary `qasec.py` for the combined shops. All five retained JSON files matched byte for byte. The original [offer studies](../v35-plan/choice-results-Codex.md) reproduced 1,150 to 1,270 successes in 1,434 graded executions while retaining 654 authorized orders and all 164 diagnostic decisions. Their eight newly corrected entry refusals used one more scripted model request each, $0.0024 extra at the fixture rate. The [two-owner results](../v35-plan/choice-owners-joint-Codex.json) retained all 56 authorized purchases and improved from 60 to 104 correct paths in 104. Those repeated panels share scenarios with the planning work and should be reported separately from this shop.

Run from `private/oro` on the v35 development checkout with CPython 3.12 and assertions enabled. The specialist tests use two workers.

```bash
set -euo pipefail
B=forks/fork_2/analysis/v35-build
python3 -IB "$B/choice-Codex.py" | cmp - "$B/choice-Codex.json"
python3 -IB "$B/choice-replay-Codex.py" | cmp - "$B/choice-replay-Codex.json"
```
