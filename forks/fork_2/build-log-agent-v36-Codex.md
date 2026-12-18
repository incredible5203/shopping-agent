# Fork 2 v36 development build

December 18, 2026 in Berlin · [Approved changes](update-plan-agent-v36-Codex-2026-12-18.md) · [Verification](analysis/v36-build/README.md) · [Repository build](analysis/v36-build/build-Codex.json)

**The five approved changes are installed for evaluation. Submission remains blocked by observed unauthorized actions.** The immutable comparison for the incoming code is v35 Git commit `d16f1d28c9d1d0462890857347b73049369218ed`. That development version had no separate freeze. The most recent numbered snapshot before this build was v34.

The [approved generator](analysis/v36-plan/sources-Codex.py) reproduced the full manifest from `30f5be19b`. Its `qrsec` output, the [working source](agent.py) and the [distribution](dist/agent.py) have 899,916 UTF-8 bytes at SHA-256 `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. Removing spaces in 688 headers saved 1,839 bytes. The five changes add 2,441 bytes, a net increase of 602 bytes. A further 83 bytes would fit under the strict ceiling. The [structural report](analysis/v36-plan/structure-Codex.json) identifies five changed methods, one class default and no signature changes.

## Installed behavior

* [Request.record_spending](agent.py#L2590) limits the effect of an open quote or introduced example on condition withdrawal. The ordinary spending ledger still receives the original message.
* [Interview.note_reply](agent.py#L8702) can clear one recorded cancellation on the next verified action after a complete grant for the same observed order. It retains separate limits and refusals.
* The same reader preserves event restrictions, recognizes direct postponements and records permission for the held basket. [Runtime.act](agent.py#L2301) checks both dispatch positions. [Ending.purchase_hold](agent.py#L13817) compares the observed approval context before payment.
* [Compound restrictions](agent.py#L8724) include a wider but bounded preference and a personal-payment instruction. The follow-up marker applies only to the next eligible contact outside an order event.
* [Interview.offer_choices](agent.py#L8015) restores the former mandate, conditional price and verified turn after a fresh, exact physical finish choice with one owner.

The additional diagnosis of mixed initial limits and approval questions has no code in this build. No change was made to model selection, credentials, inference settings or earlier snapshots.

## Evaluation boundary

The [independent shop records](analysis/v36-build/README.md) include 639 local paths. Clean outcomes improved from 428 to 577. No previously clean public trace changed. The new shops still recorded 46 unauthorized purchases and nine paths with prohibited edits. In the public banner test the five extra simulated model calls occurred on repaired routes. The separate 4,156-case comparison remained at 3,177 correct outcomes. The qualification threshold of 0.55 and main-race performance require separate evidence. No live evaluation, submission or registration was performed.
