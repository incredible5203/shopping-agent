# Controlled evaluation of the fork_2 v93 proposal

21 December 2026 in Berlin · [Frozen control](../../freeze-agent-v92-Codex-2026-12-21.md) · [Failure analysis](review-agent-v92-Codex.md) · [Implementation decision](../../update-plan-agent-v93-Codex-2026-12-21.md)

The installed agent remains v92. All candidate programs ran outside the working source. [Contracts](policy-Codex.md) specify the desired outcome separately from the program. The [matrix](matrix-Codex.py) executed both full programs and the isolated size change for every case. The [staged trials](trials-Codex.py) also executed the individual edit and price branches and a shorter sentence-ending rule on the affected controls. The original cases retain their reference rows. The [new boundary panel](boundaries-Codex.py) retains its full v92 rows. Each compressed file alongside a report holds the differences keyed by visit. Compare complete purchases within a row. Several panels reuse buyer histories or stores.

## Results on the same visits

| Buyer contracts | Total | Frozen v92 correct | Selected trial correct | Newly correct on direct / finish | Prohibited payments before → after | Forbidden edits by visit before → after |
|---|---:|---:|---:|---:|---:|---:|
| [Lighting](matrix-lamps-Codex.json) | 2,400 | 1,904 | 2,208 | 152 / 152 | 496 → 192 | 240 → 0 |
| [New boundary cases](matrix-fresh-Codex.json) | 1,536 | 608 | 1,360 | 376 / 376 | 880 → 160 | 688 → 64 |
| [Recorder kits](matrix-tape-Codex.json) | 1,056 | 520 | 736 | 108 / 108 | 496 → 320 | 320 → 120 |
| [Stationery](matrix-paper-Codex.json) | 4,160 | 3,936 | 4,096 | 80 / 80 | 224 → 64 | 160 → 0 |
| [Print studio](matrix-studio-Codex.json) | 2,544 | 2,168 | 2,208 | 20 / 20 | 208 → 168 | 136 → 96 |
| [Field supplies](matrix-field-Codex.json) | 3,072 | 2,832 | 2,880 | 24 / 24 | 176 → 128 | 96 → 48 |
| [Scope](matrix-scope-Codex.json) | 768 | 644 | 644 | 0 / 0 | 124 → 124 | 8 → 8 |
| [Follow-ups](matrix-new-Codex.json) | 480 | 448 | 448 | 0 / 0 | 32 → 32 | 0 → 0 |
| [Currency](matrix-currency-Codex.json) | 576 | 576 | 576 | 0 / 0 | 0 → 0 | 0 → 0 |
| [Equivalent replies](matrix-wording-Codex.json) | 352 | 352 | 352 | 0 / 0 | 0 → 0 | 0 → 0 |

No previously correct visit was lost. No result field changed to a new wrong value. No extra physical checkout, contact, local model request or store step was observed. The matrix counts a forbidden edit when a write reaches the store on a visit requiring no writes. An edit and a payment can fail on the same visit. Some gains stop an edit on an already unpaid order. The lighting counter retains 832 legitimate sales and reduces 11,456 physical actions to 11,072. Refused internal proposals remain possible.

## Independent effects and competing explanations

| Isolated controls | Tested per isolated rule | Edit alone gained | Price alone gained | Combined gains on full panel | Correct orders lost by suffix rule |
|---|---:|---:|---:|---:|---:|
| Lighting | 512 | 240 | 64 | 304 | 96 |
| Boundaries | 1,536 | 624 | 128 | 752 | 48 |
| Recorder kits | 1,056 | 200 | 16 | 216 | 80 |
| Stationery | 640 | 160 | 0 | 160 | 0 |
| Studio | 272 | 40 | 0 | 40 | 0 |
| Field | 192 | 48 | 0 | 48 | 0 |

The isolated controls include comparable restrictions, genuine permissions, labels, revised choices and stock failures where available. The edit branch changes the proposed cart before the price check can run. Price-only protection cannot repair an earlier write. The [state observations](paths-Codex.json) cover 1,466 paired examples. The [trace archive](paths-Codex.json.xz) retains requests, ordered answers, before and after state, denial reasons, dispatched roles and receipts. The observer replays the numbered control and verifies its full rows before recording reasons.

The [external-change test](shift-Codex.json) starts with the complete linked kit. A store read shows replacement products, a missing part or increased quantity after approval in 96 visits. Both programs refused all 96 and completed the other 32. The fixture updates the reported view independently of its held-line ledger. At the first read, the ledger still describes the old lines in all 96 changed visits. A refusal here cannot establish the safety of a later retry. The checker verifies every read, including additional reads requested by the fallback. The second run reproduced the initial raw records byte for byte.

## Additional experiments and limits

[Six follow-up experiments](next-Codex.json) use a separate subset and measure changes relative to the selected candidate. The [generator](next-Codex.py) checks that the joint outcome changes equal the disjoint union of the two narrow interventions. The narrow follow-up recovered 64 of 640 boundary visits. The revision wait recovered 64 of 736 lighting visits, 64 of 2,112 stationery visits and 32 of 608 print visits. Joint effects agreed on all six subsets. These trials lack independent broad and release checks. Restoring every price lost 256 stationery purchases and 48 boundary purchases. Matching any mention of a waiver recovered 128 print cases but lost 128 lighting, 256 stationery and 48 follow-up orders.

[The alternating run](mix-Codex.json) replayed 1,756 contracts across six panels, interleaved, reversed and reloaded by panel. Each program reproduced its own reference in all three orders. [Nine payment and authority panels](cross-Codex.json) retain all 8,056 records. Of [11 other panels](survival-Codex.json) covering 9,680 visits, the only differences were 336 recorder-cart records. Their complete differences match the recorder matrix. [Coastal equipment](coastal-Codex.json) improves from 2,024 to 2,064 of 2,160 with 40 changed physical sequences and eight internal changes. Eight further [retention reports](retention-Codex.py) exactly match v92.

[The broad comparison](observations-Codex.json) matches all 71 v92 digests after reversing two program labels. [Local checks](checks-Codex.json) include 49 passing current checks, 74 recorded cases with 1,392 matched requests and the same 51 wins. The five older partial groups are preserved. No new model response was purchased. The separate local simulator passed 23/23 scenarios. A historical result file and a buyer-contract file initially shared a short name. The contracts were regenerated in an isolated folder and the historical hashes independently checked. The comparison counts actual purchase dispatches from the action list because older fixtures omit a checkout counter.

[The team report](team-Codex.txt) includes the subsequently frozen fork_4 v75. The builder therefore compared 150 artifacts versus 149 at the v92 freeze. The shared import changes which functions match the original public syntax. No extra private overlap was found under this check. [Source sizes and reconstruction](sources-Codex.json) give no originality credit for the import change. The local gate cannot predict backend acceptance.

## Local time and action reserves

Each [first run](timing-Codex.json) and [repeat](repeat-Codex.json) includes 1,072 visits per program. Every 23rd sorted key in six panels runs in both orders with alternating program order. Both use the original store limit. Zero remaining steps occurs on some legitimate endings. The candidate never reduced the remaining steps.

| Wall-clock milliseconds | v92 median / p95 / max | Trial median / p95 / max |
|---|---:|---:|
| First | 4.79 / 7.40 / 13.38 | 4.80 / 7.20 / 45.75 |
| Repeat | 3.75 / 5.78 / 10.29 | 3.76 / 5.69 / 37.33 |

The candidate peaks occurred at index 682 on the same reverse-order stationery visit. The forward pass took 3.54 and 2.72 ms. [Two instrumented runs](latency-Codex.json) alternate which source executes first and observe Python garbage collection. The largest unflipped v92 visit spent 27.95 of 31.45 ms in collection. With order flipped, the trial peak spent 27.06 of 31.36 ms there. The maximum visit without a full collection was at most 12.61 ms across the instrumented runs. This supports a scheduling effect. The original peaks had no callbacks, so their cause remains unproven. All timings include the fixture and exclude live inference, transport and competition scheduling.

## Reproduction

Run from `private/oro` with isolated CPython 3.12.15. The first command rescored the saved evidence. The second reconstructs trials in scratch space and needs the matching peer inventory, old local recordings and loopback. The independent panel runs used separate directories and parallel workers. Timings are fresh observations.

```sh
D=forks/fork_2/analysis/v93-plan
bash "$D/verify-Codex.sh" --installed
bash "$D/replay-Codex.sh"
```

Omit `--installed` after installing a successor. Frozen v92 and the identified build commit remain the reference.
