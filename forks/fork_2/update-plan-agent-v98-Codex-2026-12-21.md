# fork_2 v98 implementation decision

21 December 2026 in Berlin · [Frozen control](freeze-agent-v97-Codex-2026-12-21.md) · [Failure and dependency review](analysis/v98-plan/review-Codex.md) · [Coverage and reproduction](analysis/v98-plan/README.md) · [Verified comparisons](analysis/v98-plan/verified-Codex.json)

## Scope and limits

Approve two narrow changes in Interview.note_reply after an independently reversible size reduction. The aim is to preserve a buyer's existing instruction to wait across a question, a conditional waiver, quoted merchandise text and a supported return to editing only. The control is the frozen v97 at 899,879 bytes, SHA-256 `3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288`. The working file remains v97. Every v98 alternative in this decision is disposable.

The [primary ledger](analysis/v98-plan/residual-Codex.json) contains 1,016 unresolved visits. All 30 store groups with 39,554 observations retain their full v97 digests in [the selected trial](analysis/v98-plan/screen-Codex.json). That includes the primary 33,624 of 34,640. The measured improvement is confined to additional buyer histories. The two-turn 741-cent failure remains open. This scope improves a prerequisite for handling it safely. No official qualifying or main-race gain is established.

## Alternatives and interactions

The [six-way comparison](analysis/v98-plan/contrast-Codex.json) includes 448 newly constructed visits within 1,846. Every arm receives the same requests, tools, fees, replies and budgets. The unchanged, wording and joint arms also run in grouped, mixed and reverse-mixed order. Each arm reproduces its own observations across the tested orders.

| Alternative | Bytes | Correct | Gains | Lost | Forbidden payments | Correct purchases |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v97 | 899,879 | 1,050 | 0 | 0 | 542 | 610 |
| Private rename alone | 899,153 | 1,050 | 0 | 0 | 542 | 610 |
| Wording only | 899,468 | 1,242 | 192 | 0 | 350 | 610 |
| Renewal only | 899,450 | 1,090 | 40 | 0 | 462 | 610 |
| Both | 899,765 | 1,321 | 271 | 0 | 192 | 610 |
| Broad keyword alternative | 899,183 | 1,167 | 192 | 75 | 350 | 535 |

The keyword version loses 11 earlier follow-ups, 32 language controls and 32 fresh cases. Reject it. Combining the narrow changes recovers 39 visits beyond the sum of their isolated gains. On the fresh subset 320 correct become 416 of 448. The remaining 32 describe someone else's question. None of the selected changes alters the 580 prohibited edit operations or three unfinished visits in this subset of the study. Internal attempts increase from 13,418 to 14,356. Dispatched steps stay at 11,968.

[All seven chronological groups](analysis/v98-plan/complete-Codex.json) compare 10,704 visits with v97. The control has 5,760 correct and 3,216 unapproved payments. The joint trial has 6,432 correct and 2,256 unapproved payments. It retains 2,752 valid purchases, 77,896 external steps, 5,184 forbidden writes, 336 missed purchases and 24 unfinished visits. Internal attempts rise from 86,190 to 88,242. No prior success is lost, no new fault class appears in an individual visit, and the trial adds no external action, customer contact or local inference request.

| Buyer history | v97 correct | Joint correct | Interpretation |
|---|---:|---:|---|
| Further wording | 896 / 1,280 | 1,280 / 1,280 | 128 questions, 128 conditional waivers and 128 quoted instructions recovered |
| All replies before editing | 1,440 / 3,072 | 1,728 / 3,072 | 144 recoveries each after a restarted edit followed by a question or quotation |
| Edit possible between replies | 768 / 3,072 | 768 / 3,072 | 288 fewer forbidden payments, but the earlier edits remain |
| Adverse seller and approval sequences | 576 / 1,152 | 576 / 1,152 | 240 charges and 336 missed purchases remain |
| Read recovery | 360 / 408 | 360 / 408 | 24 unfinished visits remain |
| Follow-up and crossed conditions | 640 / 640 and 1,080 / 1,080 | Unchanged | Preserve existing release and refusal behavior |

Counting only the ending would falsely call 960 staged visits successful, up from 672. The 288 additional apparent successes still have an earlier prohibited edit. Count them as failures. [Independent recombinations](analysis/v98-plan/interactions-Codex.json) give 864 to 1,104 correct in 1,152 visits when all replies arrive first. With identical instructions and an earlier edit opportunity, zero of 1,152 are correct in either version. Unapproved payments fall from 288 to 48 in each order. The remaining 48 per order quote a third person. The protected 568 visits are byte-identical with 104 legitimate purchases preserved. These studies overlap. Their improvements cannot be added.

## Implementation order and rollback

1. **Recover space first.** The [trial constructor](analysis/v98-plan/trials-Codex.py) renames only the existing private regular-expression search binding and its uses from _scan to _s. Check that the alias is absent and only the 242 expected name tokens match. Reversing the change must reproduce the syntax tree. Demand a byte-identical visit log in the rename arm. If any binding, public interface, decorator or behavior differs, remove the rename and re-budget before adding logic.
2. **Preserve an established payment wait.** Extend the prior_eta branch only for a delivered, direct response to the supported order question before processing or order events. Match complete questions about lifting a ceiling, a waiver conditioned on free delivery and a single quoted card, tag, label or sign instruction. Keep the existing price and approval gates. A separate payment clause must still be examined as an instruction. Remove only the new alternatives if a real grant is lost or if a quoted sentence starts authorizing anything.
3. **Restore the wait after edit-only permission.** Require the previous fixed-cart rule exactly two turns earlier, the immediately preceding strict price condition and a direct, eligible checkout exchange granting only a cart edit. Record delivery_turn and delivery_term from the current turn and existing active term. Do not write cart_pause, cart_rule, pay_term, held_grant, any receipt or seller state in this branch. Removing this branch leaves the wording trial. Reject the branch if a later grant cannot release the wait, a changed basket inherits an old approval or a prior quantity is rewritten.
4. **Combine only the tested edits.** Independently reconstruct the program from v97, compare with the disposable hash `f96155de47f93d79647521846282b5f08667304ac503afa325f0743f35e1e4fa` at 899,765 bytes with 234 usable bytes left, and expand the private names for independent review. Roll back to the last verified isolated arm if an interaction differs. Reopen the plan before adding behavior that changes any stored observation.

## What requires a separate study

* **Protect the earlier edit opportunity.** Separate intended edit rights from spending changes. Record the original basket, latest delivered edit grant or revocation and effective turn at Runtime.act. Require evidence before dispatch. If the sole edit opportunity was blocked, evaluate a single later proposal only after explicit authority, a fresh view and a check for uncertain writes. Compare set and relative actions, prefilled baskets, already-applied writes, lost replies, restock and constrained budgets. Earlier carry and retry trials respectively caused 324 extra misses and 216 additional charges. A blanket pause or automatic retry remains excluded.
* **Initialize and revise authority.** Test an initial arrival question with intervening delivery instructions, actor and envelope changes, literal or reported content, a product change, a price rise and a different unit separately. Bind a confirmed grant to the selected items, quantities, applicable price, currency and recipient. Never infer authority from an unchanged total. Check valid cheaper replacements and explicit fresh approvals as positive controls.
* **Recover real approvals.** Isolate outside instructions from quoted text before cancellation detection. Test a real revocation immediately after the final literal reply. Compare an absolute waiver with an offer to waive a limit conditionally. Require continued total disclosure, fee evidence and any other independent conditions. No transfer from printed text to authority.
* **Handle stock and replacement separately.** Tie rejection memory to item, requested operation, quantity and seller evidence. Require authority for a different product. A verified restock can reopen the same request. Reconcile decreases and substitutions per line before updating counts. Do not equate a verified count with a verified amount. Reserve enough steps to finish or explain an unresolved quote even after a failed read.
* **Bound work.** Inspect repeated internal attempts after a hold before changing timeouts. Compare final permitted actions, remaining steps, CPU, wall time and contacts with the same store order. Preserve existing disclosure, refusal and one-step recovery. Test difficult card and trail-lighting cases independently.

## Promotion requirements

Repeat every per-visit comparison above, the 1,097 matched schedule visits, protected cart and literal-message tests, simulator, historical checks and exact-prefix recorded requests. Stop replay at the first differing request. Compare attempts and latency independently of external steps. Reject any new prohibited action, changed required line, newly lost success, added contact, external overrun or new incomplete ending even if an aggregate improves. Re-run the common builder and independent overlap, identity, security and source-size checks against the then-current peer inventory. Keep all numbered controls unchanged. Live performance, external submission and paid inference remain outside this decision.
