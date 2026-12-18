# v36 lamp shop results

December 18, 2026 · [Protocol](choice-protocol-Codex.md) · [Test](choice-Codex.py) · [States and calls](choice-Codex.json)

**The v36 build preserved the 154 previously correct public traces and repaired 56 unsafe paths. Twenty-eight prohibited payments remain.** Four of those also involved a prohibited cart write. These outcomes prevent a claim that checkout is safe across all requested finishes.

The test reads v35 directly from Git at `d16f1d28c9d1d0462890857347b73049369218ed` and verifies the supplied v36 source at 899,916 bytes, SHA-256 `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. Seven finishes cross 17 instruction and price combinations on direct checkout and automatic completion. The simulated lamp shop presents a cheaper alternative, asks the buyer to choose and varies the visible fee before payment. Actual store calls, the final line, paid amount, questions and terminal decision were compared. No model or merchant service was contacted.

| Measurement | v35 | v36 |
|---|---:|---:|
| Clean paths | 154/238 | 210/238 |
| Valid purchases | 126 | 126 |
| Missed valid purchases | 0 | 0 |
| Prohibited payments | 84 | 28 |
| Prohibited cart writes | 12 | 4 |
| Store actions | 1,088 | 1,072 |
| Buyer contacts | 378 | 378 |

The cheaper wrong line never reached the store. No new fault appeared and no path used more actions. All four improved labels, “weathered ceramic”, “oiled bamboo”, “waxed solid walnut finish” and “distressed natural steel grain”, recovered 14 outcomes each. The prior control “matte ivory” retained all 34 correct outcomes.

On the waxed walnut choice, v35 lost the initial 1,810-cent limit on the first answer. A later strict replacement at 1,783 cents therefore went unrecorded and an observed drop from 1,818 to 1,783 led to payment at equality. v36 carried the term and verified reply turn through selection, recorded the strict replacement and declined. An inclusive replacement for “weathered ceramic” retained the valid 1,783-cent receipt. An explicit grant during selection, a later delivered grant, a waiver, a failed waiver and cancellation have separate control paths.

“Antiqued brass” and “sandblasted granite” each produced 14 prohibited payments. Neither substrate belongs to the v36 physical recognition set. `Interview.offer_choices` accepted the correct SKU but did not restore the hold, stop or price term cleared in `Interview.note_reply`. For a stopped granite order the restriction changed from `stop` to empty during selection, followed by a write and checkout at 1,784 cents on both exits. Product eligibility alone cannot justify either operation.

Run from `private/oro`. Supply any copy of the exact v36 source in place of the frozen file. In the report, overlay the v36 row references on the v35 references before looking up complete observations in `records`.

```bash
set -eo pipefail
H=forks/fork_2/analysis/v36-build
python3 -IB "$H/choice-Codex.py" forks/fork_2/agent_v36.py | cmp - "$H/choice-Codex.json"
```
