# Fork 2 v46 development decision

December 18, 2026 in Berlin · [Frozen control](freeze-agent-v45-Codex-2026-12-18.md) · [Failure analysis](analysis/v46-plan/review-agent-v45-Codex.md) · [Protocol](analysis/v46-plan/protocol-Codex.md) · [Reproduction and remaining risks](analysis/v46-plan/README.md)

**Approve J, K and the restricted H for development only. Keep submission blocked.** The working source and frozen artifact remain at v45. The disposable candidate has no version file. Further work on opening requests, contradictory speakers, valid replacement orders, product identity and changed quotes stays outside this decision.

## Why these changes belong together

Buyer attribution must run before the same text can change spending terms, edit authority or checkout. A live cancellation has to stop both edits and payment. An explicit withdrawal of payment authority can leave cart preparation valid. All three decisions are local to [Interview.note_reply](agent_v45.py#L8637). Changing the global text extractor or the final payment function would affect unrelated replies or allow the first forbidden write to happen. The [dependency index](analysis/v46-plan/links-Codex.json) and [trial source](analysis/v46-plan/finalists-Codex.py) identify the exact boundary.

Use freeze commit `82eeadf8f16c7a768233af5563b55583ae31a073`. Require SHA-256 `123d20b480a77cc2dd409e49c2d26b7386f54f9e8fa270ab9e211b685e27d8d0` and 896,848 bytes on the version file, working source and distribution. Reconstruct [the exact manifest](analysis/v46-plan/finalists-Codex.json) in a fresh directory. The trial verifies that all additions commute. Install only the fully qualified combination in a later development task.

| Order | Cumulative bytes | Change and safeguard | Smallest rollback to retest |
| --- | ---: | --- | --- |
| J | 898,304 | Expand explicit intermediary and author checks. Inspect nested response fields and delivery failures up to the text extractor's depth when a restriction or approval duty applies. Keep direct precedence and avoid treating ordinary shipping values as replies. Count failed contacts. | Remove J and rerun `kh` if a valid buyer or mandatory notice is lost, a stale grant is used, or a retry crowds out completion. |
| K | 899,114 | In a direct preference exchange, recognize a whole cancellation or a complete live cancellation beside a preference or quoted print clause. Preserve the active cancellation, set the cart stop and retain the existing renewal checks. Exclude copy requests and mandatory order dialogue. | Remove K and rerun `jh` for a lost authorized write, a false cancellation, an order after cancellation or copied text treated as a command. |
| H | 899,525 | Require an immediately preceding explicit payment instruction, open incoming and current authority, an order question, a matching top-level reply and a complete “do not pay”, “do not check out” or “do not place the order” instruction, including the supported variants. Return to payment hold. Leave edit permission and price checks alone. | Remove H and rerun `jk` if a valid renewal, stated ceiling, delivery failure or first-turn outcome changes. Keep ambiguous refusals on the safety register. |

The candidate adds 2,677 bytes and leaves **474 usable bytes** below the strict 900,000-byte limit. SHA-256 is `18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b`. The [isolated builder](analysis/v46-plan/build-Codex.json) compared 58 inputs. Maximum unpublished similarities were 0.319 structurally and 0.76979 for prompts against 0.98. Recheck the then-current inventory, team identity, entry point, prohibited identifiers, explanatory text and security. Require the same 1,278 signatures and the same syntax tree outside the reply body. Keep the existing checkout math, product search, model prompts, retry limits and cart revision semantics. Every rollback needs full qualification. Restore frozen v45 if a reduced combination has not passed it.

## What the interventions changed

All numbers below are counts of clean scripted histories. The control and the three single-change columns use the same starting source. [All eight subsets](analysis/v46-plan/complete-Codex.json) were evaluated on the same inputs. Each immediate parent was compared with its child, including cases already failing for another reason.

| Study | Cases | v45 | J | K | H | JK | JH | KH | JKH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Shifted basket and buyer messages | 504 | 432 | 480 | 456 | 432 | 504 | 480 | 456 | 504 |
| Independent shop before preparation | 320 | 192 | 288 | 216 | 192 | 312 | 288 | 216 | 312 |
| New single- and two-line orders | 640 | 216 | 408 | 424 | 224 | 616 | 416 | 432 | 624 |
| Competing fields and old authority | 192 | 104 | 144 | 128 | 112 | 168 | 152 | 136 | 176 |
| Question purpose and withdrawal | 64 | 28 | 28 | 40 | 44 | 40 | 44 | 56 | 56 |
| Verbatim labels and metadata | 80 | 52 | 56 | 68 | 52 | 72 | 56 | 68 | 72 |

The 640 histories retain 168 valid receipts. Operations fall from 2,588 to 2,132 with 1,024 contacts in both. The independent panel retains 104 valid receipts and 456 contacts. Operations fall from 1,172 to 1,064. The [separate reversal study](analysis/v46-plan/history-Codex.json) goes from 24 to 44 of 64 with 20 valid receipts preserved. The broader H reached 60 but lost four earlier expected purchases in the [unmodified regression matrix](analysis/v46-plan/broad-matrix-Codex.json). Keep both interpretations of the duplicated refusal visible. First-answer ambiguity remains a release blocker.

## Gates for implementation

1. **Check the first change in state.** Regenerate the control, each isolated change, each pair and the proposed source. Compare every receipt, item ID, quantity, fee-inclusive amount, attempted payment, cart write and contact. No new unsafe action, added error, unexplained changed success or lost order is acceptable on any edge. Re-run each input order and each finish route. Inspect fresh examples with different actors, catalog fields, instructions and horizons.
2. **Check contact costs.** Keep 54/54 retry outcomes and 16 genuine payments. The 120 notice-and-consent decisions must remain correct. Allow only the 36 documented transitions from a safe refusal to a valid 1,772-cent purchase. Require the total first and actual buyer consent, at most three contacts each, 288 contacts and 408 operations overall with no new model request. The additional 36 contacts are a real trade-off. Never borrow a reserved contact or exceed a step limit.
3. **Check all other functions.** Require the same public and internal results on the 12 [historical store panels](analysis/v46-plan/README.md), 344 grant histories, 64 held-out consent checks, 192 reserve checks, the 4,156-case matrix, endpoint and interaction controls, the 36 pending-read, 88 continuity, 112 observation and 160 populated-cart tests, plus 85, 36 and 18 product tests. The 1,318-case preservation comparison admits only 11 recovered failures and ten existing safe declines that shed prohibited edits. Check the two avoided charges, nine shorter failure-recovery paths, unchanged contact history, 95 fewer operations and 84 fewer mock requests. Require unchanged product, amount, budget and contact evidence. Do not waive a loss because another task improved.
4. **Protect the evidence boundary.** Reproduce the [audit](analysis/v46-plan/audit-Codex.json), the frozen implementation checks and prior failures. Stop archived reuse at the first changed model request. Preserve the 362 completed histories and 252 historical wins with zero changed requests. Recheck all eight incomplete cases as unresolved. Run an independent installed-source store study before any new freeze. Keep the release check failing while any unsafe action remains. No paid evaluation, public registration or submission is authorized by this plan.

## Work after this scope

**First priority for safety** is to distinguish explicit refusal, failed delivery, contradictory speakers and quoted content even without a recent grant. Repair the initial request separately. Track restrictions clause by clause with a clear amendment path. The current [opening experiment](analysis/v46-plan/opening-Codex.json) rejects skipping all unknown text. Recheck prior successful renewals, mixed duties and buyer-managed payment.

**Highest plausible performance opportunity** is to retain a grounded product preference while preserving explicit fallback, cheaper alternatives and the contact reserve. Instrument the point before the first unnecessary lookup. The [two product trials](analysis/v46-plan/product-Codex.json) still insert extra work on six correct cheaper-item paths. Their mock recoveries cannot predict main-race gain.

**Separate recovery work** should distinguish a new complete order after cancellation from a printed cancellation, then distinguish confirmed pending writes from actual revision changes. Keep invalid delivery, changed prices, stale grants and multi-item coverage as negative controls. The [cart experiment](analysis/v46-plan/cart-Codex.json) does not justify removing approval context. Reclaim space through a separately reversible and verified transformation before adding further behavior that would exceed the available margin.
