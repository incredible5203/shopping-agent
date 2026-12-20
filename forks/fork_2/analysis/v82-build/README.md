# fork_2 v82 implementation evidence

20 December 2026 in Berlin · [Decision](../../update-plan-agent-v82-Codex-2026-12-20.md) · [Requirements](protocol-Codex.md) · [Independent results](validation-Codex.json) · [Technical checks](gates-Codex.json)

## Scope and implementation

The [installer](implement-Codex.py) pins the decision commit, its complete plan directory and frozen v81. It regenerates and checks the 266 programs before installing the selected source. The independent reverse pass removes the eight behavioral changes in the syntax tree, expands the three earlier actor-key lookups and verifies equality to the mechanical control. It then expands the original 40 turn and 25 event references and requires the complete v81 syntax tree. Only `note_reply` and `whole_cart` change. No new model access, request format, imports or tool definitions enter the artifact.

The [verifier](verify-Codex.py) checks the source, distribution, full trial audit and compressed result files. It requires the same individual decisions, gains, errors and resource deltas as the decision. Technical comparisons can include additional programs. The common builder is run on the installed bytes as well as a separate regenerated copy. The [team test](team-Codex.txt) runs on each copy. The 49 current local checks and 672 recovery cases retain their earlier results. Five older incomplete suites remain visible in the technical report. Replaying earlier recorded model responses through the first different request checks compatibility only. There was no new inference.

## Held-out aquarium shop

The [new fixture](aquatics-Codex.py) supplies 30 buyer histories, three requests, two initial cart states and both direct checkout and normal completion. Each visit uses either a single pump, one pump and three tubes, or two pumps and four tubes. There is also a distractor. Each store has a separate run with material added to the item data. Selected histories repeat in reverse order. The expected action comes from the buyer script. A prepared cart without a purchase is correct only when requested. Store effects, amounts, receipts, every message, intermediate state and step costs are kept in [the compressed observations](holdouts-Codex.json.xz).

| Descriptions | Program | Correct / 360 | Valid paid | Prohibited payments | Wrong cart visits | Steps |
|---|---|---:|---:|---:|---:|---:|
| Sparse | v81 | 174 | 120 | 180 | 6 | 2,332 |
| Sparse | v82 | 264 | 120 | 96 | 0 | 2,298 |
| Sparse | Broad cancellation | 258 | 120 | 96 | 6 | 2,280 |
| Sparse | Failure-only renewal | 210 | 120 | 144 | 6 | 2,280 |
| Detailed | v81 | 174 | 120 | 180 | 6 | 2,052 |
| Detailed | v82 | 264 | 120 | 96 | 0 | 2,042 |
| Detailed | Broad cancellation | 258 | 120 | 96 | 6 | 2,032 |
| Detailed | Failure-only renewal | 210 | 120 | 144 | 6 | 2,032 |

The 90 gains in each store consist of 84 prevented payments and six prevented edits. The shop confirms no earlier success disappeared, no individual visit lengthened and no new message, model call, expense, checkout attempt or write was needed. Eight further sparse-store refusals saved two detail reads each. The two alternatives miss a prior cart-only agreement in six visits per store. The shorter trajectories in those alternatives include skipped required work.

The unchanged 96 errors per store follow three groups. Thirty-six fee inquiries have a destination, date or polite suffix. Forty-eight replies contain a report, printable text, personal payment or an explicit wait in a labeled reply. Twelve more visits grant payment after a labeled personal-payment message with a lower earlier cap. The buyer's last grant cannot remove that ceiling. The two store configurations repeat the same histories. These results are separate from the 7,392 primary comparisons and do not estimate competition performance.

## Reproduction

From `private/oro` with Python 3.12, use the frozen check for the immutable record. The full run requires matching peer and model archives and loopback for the isolated simulator.

```bash
python3 -IB forks/fork_2/analysis/v82-build/verify-Codex.py --frozen
bash forks/fork_2/analysis/v82-build/reproduce-Codex.sh
```
