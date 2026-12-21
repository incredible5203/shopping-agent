# fork_2 v88 build record

21 December 2026 in Berlin · U89 · [Approved changes](update-plan-agent-v88-Codex-2026-12-21.md) · [Validation](analysis/v88-build/README.md) · [Independent results](analysis/v88-build/meridian-results-Codex.md)

The selected `terms88` source contains **899,075 bytes** with SHA-256 `1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6`. The two behavior checks add 143 bytes. Sharing 241 private argument and return annotations saves 948, leaving 924 bytes to the inclusive maximum. The public signature stays fixed. The new private binding and the affected raw annotation strings are visible to introspection. [Reversal](analysis/v88-build/implement-Codex.py) recovers frozen v87 byte for byte.

## Functional boundary

An order can require sign-off and state “Do not pay if the total exceeds 542 US cents.” The amount reader accepts that condition. A subsequent scope check formerly lost it when the verb differed from “check out”. The new optional interpretation runs inside the existing whole-clause checks with an already parsed price hold. Only the cancellation and payment-wait transitions in `note_reply` request it. All other callers retain the default interpretation. This preserves a restriction without authorizing a purchase or a cart change.

| Local buyer contracts | v87 | v88 | Lost successes |
|---|---:|---:|---:|
| Conditional wording | 2,968 / 4,576 | 3,720 / 4,576 | 0 |
| Transfer across an earlier catalog | 344 / 660 | 440 / 660 | 0 |
| Existing basket | 204 / 400 | 204 / 400 | 0 |
| Changed product | 96 / 152 | 96 / 152 | 0 |
| Independent field supply | 1,824 / 3,072 | 2,400 / 3,072 | 0 |
| Main regression panel | 7,024 / 7,392 | 7,024 / 7,392 | 0 |

The independent test removed 480 prohibited charges and 112 forbidden writes across 96 further visits. Both versions fulfilled 656 of 720 lawful orders. Internal proposals increased while actual shop calls fell. The test still contains 560 prohibited payments and 144 visits with prohibited writes, including 96 with both. This build remains for local evaluation. No live competition, submission or paid inference was run.
