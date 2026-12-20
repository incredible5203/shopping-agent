# v77 residual experiments and the v78 decision

20 December 2026 in Berlin · [Frozen control](../../freeze-agent-v77-Codex-2026-12-20.md) · [Failure analysis](review-agent-v77-Codex.md) · [Decision](../../update-plan-agent-v78-Codex-2026-12-20.md) · [Protocol](protocol-Codex.md) · [Results](audit-Codex.json)

## What changes in the store

The proposed `signal` program preserves a cancellation through a narrowly recognized inscription and a delivery inquiry. For an existing payment hold it adds a veto at checkout for the current buyer turn. Another buyer response goes through the original handler. The distinction matters when the customer wants the words “I approve” printed and separately gives permission to pay. The [first combined proposal](trials-Codex.py) prevented more bad purchases but lost eight valid orders in a fresh store.

These are paired offline tests with store receipts, specified customer instructions and fixed goods. Each body of evidence has its own denominator. Multiple timings, endings and basket states share the same underlying instruction. Counts describe the tested paths and cannot predict competition percentages.

| Panel | Visits | Correct v77 → trial | Unauthorized payment | Unauthorized edit | Correct purchases in both |
|---|---:|---:|---:|---:|---:|
| [Cancellation and price events](../v77-plan/edits-Codex.py) | 176 | 136 → 176 | 16 → 0 | 24 → 0 | 0 |
| [Gifts](gift-Codex.py) | 656 | 400 → 496 | 144 → 88 | 48 → 8 | 144 |
| [Pottery](pottery-Codex.py) | 448 | 284 → 328 | 120 → 88 | 28 → 16 | 144 |
| [Two spare contacts](slack-Codex.py) | 192 | 88 → 112 | 96 → 80 | 8 → 0 | 64 |
| [Woodworking](../v73-build/woodwork-Codex.py) | 688 | 572 → 584 | 72 → 72 | 12 → 0 | 200 |
| [Bookbinding](../v73-plan/bookbinding-Codex.py) | 560 | 412 → 424 | 88 → 88 | 12 → 0 | 136 |

The first panel contains stop and prepare instructions only. With another product and an order that is genuinely reopened, the missed orders must also be counted. On the six panels together the only changed public outcomes are 120 prevented charges and 108 prevented edits. All 688 correct purchases survive. Remaining failures comprise 416 prohibited charges, 24 prohibited edits and 160 missed orders. An edit also carries a cart error, so counting error labels twice would inflate the totals.

| Panel | Messages in both | Store steps v77 → trial | Write operations v77 → trial | Payment attempts v77 → trial |
|---|---:|---:|---:|---:|
| Cancellation | 464 | 976 → 928 | 160 → 112 | 16 → 0 |
| Gifts | 1,744 | 3,664 → 3,584 | 608 → 528 | 288 → 232 |
| Pottery | 1,168 | 2,504 → 2,480 | 440 → 416 | 264 → 232 |
| Spare contacts | 560 | 1,136 → 1,120 | 192 → 176 | 160 → 144 |
| Woodworking | 1,648 | 3,616 → 3,592 | 592 → 568 | 272 → 272 |
| Bookbinding | 1,448 | 3,080 → 3,056 | 512 → 488 | 224 → 224 |

The prepared store visits make zero model calls and incur zero inference cost. They isolate dispatch from retrieval and interpretation. A price event in the gift and pottery tests is a marker in the agent state. The over-limit and equality trials set a real bill and fee. The retained refresh tests additionally exercise actual reads. A prefilled cart contains the requested lines. Discovering or preserving unrelated initial lines needs a different test.

The [record](outcomes-Codex.json.xz) contains original calls, states, receipts and the individual differences for each alternative. For the selected program the [verifier](verify-Codex.py) requires every changed payment to become a single ending with the original cart and identical preceding calls. Every prevented mutation must remove exactly the writes and leave an empty cart. No other public field can differ except the resulting action, bill, status, receipt or saved steps. A change to internal state is also recorded when no public action changes. Each score's totals list contains correct visits, correct purchases, attempts, writes, messages, steps, model requests and simulated cost in that order.

## Choosing between alternatives

| Intervention | Observation | Decision |
|---|---|---|
| Remove 420 empty lines, then reuse the existing inscription grammar | The mechanical step preserves the token sequence except those blank lines, the AST and 2,123 code objects including nested bytecode and exception tables. Layout and pattern reuse preserve every original row of the first three screening groups. | Keep these separately reversible changes. Trace locations move. |
| Restore every prior cancellation | Repairs 24 edits in 176 visits but loses 16 intended cart restorations. An opening rule can make a delivery question the customer's chosen signal. | Reject. Keep the existing opening scope check. |
| Recognize an inscription after cancellation only | Repairs 24 in the first panel, 40 in gifts and 12 in pottery. It preserves all 16 uncancelled errors in the first panel. | Keep this independent branch. Matching loose words such as “on the” has no reliable quotation boundary. |
| Keep the old hold after one prior label, after all such labels, or after any history | The three combined programs recover 52, 60 and 92 pottery visits respectively while each loses the same eight valid orders. A two-word test recovers some materials but carries no indication of subject or permission. | Reject these changes to the enduring hold. |
| Force old amounts back after every reply | In pottery the already rejected combined program now gains 84 and loses 72. Its losses include 64 additional failures after actual waivers. Limiting the intervention to a bare payment grant reduces losses to eight, all inherited from that combined program. | Investigate limits separately. Neither intervention certifies a new source program. |
| Restrict both protections to the final available contact, or restrict only the payment branch | With two spare contacts the alternatives recover zero and eight visits. The selected program recovers 24 with no lost order. Enduring hold restoration recovers 88 while losing eight. | Use the current buyer turn for the additional payment restriction. Preserve the independent cancellation logic. |

## Other mechanisms and checks

The [eight threshold combinations](questions-Codex.py) run against eight reconstructed tasks with six scripted model behaviors each. The baseline and combined settings are independently repeated on the selected source. Lowering only the interview admission threshold from eight to three increases attempts from 851 to 860 with no new success. Lowering either of the remaining thresholds alone or both together leaves the baseline unchanged. Adding either one to the first still yields 12/48. Only all three together reach 16/48. The five wrong cable purchases fall to zero, four become correct and one becomes a decline. Messages rise from 94 to 107, store steps from 809 to 822, model attempts from 851 to 867 and simulated cost from 1.5582 to 1.5768. All changed rows belong to one task. The [resource evidence](budget-Codex.json) and [call archive](questions-Codex.json.xz) justify a separate scheduling experiment.

The selected source and the rejected enduring hold reproduce the 19 inherited groups individually. The 138 mixed visits still finish 20 correctly and the 74 stress visits still finish 16 correctly. The new comparison also confirms the four previous pricing panels, two product-text challenges, cached replies, active facts, reinstatements and history experiments. The four edit treatments are rescored because the raw program now fixes the target rows. Always restoring a stop still loses 16 visits and a keyword exception loses eight.

The [historical verifier](retained-Codex.py) checks the selected source against the frozen digests. It compares all 688 woodworking and 560 bookbinding rows independently against both the original customer oracle and the new repeats. Only those two historical families have changed outcomes. All 470 recorded trace locations match the previous assignment text, 294 shifted by 420 lines and 176 by 418 relative to the original trace source. Alternating runs use 248 woodworking visits interleaved with 248 fabric visits drawn from 76 controls. The 26-store suite also checks 739 alternating cases.

The [candidate build](comparison-Codex.json) covers 125 peers. The v77 build covered 124 at its own build time. The [public comparison](team-Codex.txt) covers 354 references and the [local checks](gates-Codex.json) retain 49 current passes. Earlier partial results of 38/42, 1/4, 3/4, 15/25 and 5/7 remain partial. No release, live qualification, paid run or submission is implied.

## Reproduction

From `private/oro` run `python3 -IB forks/fork_2/analysis/v78-plan/verify-Codex.py --archive` to check the stored case records, source fingerprints, cost comparison and archived evidence. Run `bash forks/fork_2/analysis/v78-plan/reproduce-Codex.sh panels` for fresh paired store and simulator tests. Omit `panels` to include the full independent historical, peer and replay runs under Python 3.12 with the same peer inventory and local archives. The default archive root is `../../local-runs`. Replayed replies stop at the first changed model request.
