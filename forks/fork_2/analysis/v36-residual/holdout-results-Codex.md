# Independent checkout and waiver checks

December 18, 2026 in Berlin · [First protocol](holdout-protocol-Codex.md) · [Stationery runner](holdout-Codex.py) · [First records](holdout-Codex.json) · [Controlled contrasts](holdout-pairs-Codex.json) · [Fresh authority comparison](holdout-authority-results-Codex.md)

**Reject the first joint implementation.** It prevented 92 of 112 prohibited purchases in this shop, yet lost four previously correct orders. Reading the initial limit and preserving the limit on replies both matter. Permission to release one restriction cannot settle whether another one remains in force.

The control is frozen v36, identical to the earlier `qrsec` proposal, SHA-256 `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. The first joint trial was 899,034 bytes at `dde12df96aa4b78197b00559f64c685b7e00fbc2fe957f587fab079cdc9b47ba`. All sources were temporary. The [first alternatives](amount-Codex.py) use the same compact layout. Paths were fixed and run on the control before the new readers were examined. The later paired comparison used the first results to isolate causes. Keep those paired results separate from the independent holdout.

## Stationery shop

The stapler alone costs 770 cents including the 29-cent order fee. Adding one punch raises the total to 1,140 cents. The shop accepts the actual requested action, including an unauthorized charge. Each of 54 scripts ran for both cart sizes on both direct and automatic completion. Assertions check the independently calculated fee-inclusive quote, actual calls, delivered or failed answers, receipt, purchase amount and terminal state. The original source and all trials took 768 actions and 212 contacts each, with no model requests or live calls.

| Reader | Correct / 216 | Prohibited purchases | Authorized receipts | Newly lost orders |
|---|---:|---:|---:|---:|
| Frozen v36 | 104 | 112 | 68 | 0 |
| Intake alone | 108 | 108 | 68 | 0 |
| Replies alone | 144 | 72 | 68 | 0 |
| First joint | 192 | 20 | 64 | 4 |
| Broad intake and permanent term | 156 | 36 | 44 | 24 |

Of the 112 original violations, 72 had no conditional amount at request entry. The other 40 had a valid initial term that disappeared on a later reply. The intake trial alone fixed only the four failed-delivery paths. In 100 of its 108 remaining violations an initial term now existed but disappeared later. Reply protection alone recovered the other 40 original paths. A further 48 required both readers. They include changes to the order of the amount and refusal, a prior preference, an observed price rise, a later veto and assent to an unrelated question. A permanent ceiling lost 24 valid orders, and 36 prohibited payments still occurred with a valid monetary tuple because the closure of payment authority was separate.

The first joint result leaves five groups of four prohibited purchases. Eight entered without a term because “Wait for my approval.” or “It is a gift.” remained in the list passed to the all-conditions match in `Request.read_budget`. The other 12 lost an existing term during `Interview.note_reply`. They involved a compound last veto, a preference answering a combined question, or a strict replacement with explicit withdrawal. On the additional four lost legitimate orders, “Can I waive your checkout limit and submit this order?” received “Yes, proceed.” Both the prior hold and ceiling remained. These four changed public traces are the entire protected regression set.

## Paired causes

[The 100-path diagnostic](holdout-pairs-Codex.py) changes one aspect of an instruction at a time. Frozen v36 had 36 clean paths, 64 prohibited charges and 24 valid receipts. The first joint trial reached 64 clean paths with 32 prohibited charges, 20 valid receipts and four missed orders. The broad variant also reached 64 clean but lost eight orders. Do not select by aggregate score alone.

* **Question direction.** “May I place your order and waive your price limit?” succeeds. Reversing the two clauses, with the same verbs and reply, loses all four orders. Replacing checkout with editing, a printed label or an explicit denial of a waiver must still block payment.
* **Reply scope.** “Navy is fine.” after the ordinary checkout question retains both restrictions. The same preference after either direction of the combined question drops both. “Do not check out.” is recognized after an earlier grant, but prefixing “Wait.” defeats the simple full match. Protect a later veto independently from the price comparison.
* **Revision.** A bare strict replacement is recognized whether or not payment is held. Adding “I withdraw my prior condition.” works in the unheld case. With a hold the revision prefix is not removed and the new term is absent. The strict equality case pays incorrectly. The inclusive case happens to buy correctly, also without a saved term. Recheck a later price change before relying on such a pass.
* **Independent restrictions.** “Should the outer box be navy?” followed by assent incorrectly lifts a pure ceiling or a pure payment veto. The first joint trial protects the combined case where both are active. A missing amount must never be treated as positive evidence of permission.

All results concern local scripts. Neither the grouping nor the repeated checkout exits represent independent production events. The [flask study](holdout-authority-results-Codex.md) probes a revised implementation on new questions and separates actual edit operations from permission to pay.

## Reproduction

Run in Bash from `private/oro`. The program accepts more temporary paths after the control and identifies each by filename stem. The stored JSON uses complete control rows and per-source differences referencing `records`. Overlay each source's row references on the control before reading individual histories.

```bash
set -eo pipefail
U=forks/fork_2/analysis/v36-residual
D=$(mktemp -d)
python3 -IB "$U/amount-Codex.py" "$D/amount" > "$D/sources.json"
cmp "$D/amount/qrsec.py" forks/fork_2/agent_v36.py
for name in holdout holdout-pairs; do
    python3 -IB "$U/$name-Codex.py" "$D"/amount/{qrsec,intake,replies,joint,blanket}.py | cmp - "$U/$name-Codex.json"
done
```
