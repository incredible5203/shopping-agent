# fork_2 v81 implementation

20 December 2026 in Berlin · [Decision](update-plan-agent-v81-Codex-2026-12-20.md) · [Independent results](analysis/v81-build/README.md) · [Source checks](analysis/v81-build/implement-Codex.py)

U82 implements the six selected changes from frozen v80. The working and distribution files contain 899,316 UTF-8 bytes, 555 fewer than v80. The SHA-256 is `638a5d367ebd9fde9faaea157508779150d3daa8a462087429cb7fc3777cbd94`. There are 683 usable bytes under the exclusive limit.

1. `Runtime.order_pattern` supplies the exact item and unit pattern to `opening_block` and `read_budget`. An explicit initial ceiling can apply when the request names multiple units.
2. `request_scope` uses that same pattern for initial restrictions. A count mismatch or another product cannot satisfy the tested order pattern.
3. `note_reply` recognizes the tested complete plaque instruction and preserves its literal content under known scope.
4. The cost question reader covers “what would shipping, delivery or postage cost” in current and earlier replies.
5. The cancellation check respects an identified literal. Engraving a cancellation message alone need not cancel a real order.
6. A prior wait can survive the tested changed recipient, reported approval and renewed budget check. A genuine later grant still faces active price limits.

The mechanical change binds `re.fullmatch` within `note_reply`. The model, tools, retry policy and shared finish procedure retain the v80 implementation. The [audit](analysis/v81-build/validation-Codex.json) reproduces the planned trials. On the additional 544 sparse-store visits, 80 prohibited charges and eight unauthorized edits remain, and 64 prevented charges cost two extra detail reads each. The broader per-visit step condition fails. Keep the exact selected program as an evaluation freeze. I do not recommend submitting it. No paid evaluation, credential operation or upload was performed.

## Local comparison for the operator's prior submission settings

The [historical inventory](../../notes/submissions/fork2-v48-emerald-hot2-2026-12-18/README.md) places `train` on `emerald/hot2` and `cruz` on hot1. The operator reported a later submission of fork_2 v68. Against the known hot1 files, full-file measurements using the common builder and the [team check](analysis/v81-build/team-Codex.txt) give the following values. Containment uses the candidate and then the peer as denominator.

| Known peer | Structural Jaccard | Containment | Prompt Jaccard | Identical functions | Residual long paragraphs |
|---|---:|---:|---:|---:|---:|
| fork_1 v0 | 0.003560 | 0.003823 / 0.049211 | 0.007403 | 0 | 0 |
| fork_1 v8 | 0.006122 | 0.007152 / 0.040765 | 0.005984 | 0 | 0 |

This comparison covers historical local files. Live inventory, registration, submission eligibility, cooldown and provider status were not queried. The local checks cannot guarantee backend acceptance.
