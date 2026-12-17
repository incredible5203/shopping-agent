# Mixed payment instructions and delivered refusals

The [protocol](amounts-protocol-Codex.md) separates three decisions. Does a price term belong to the shopper's request? Does the reply actually answer a payment question? Can a different product meet the resulting condition? This experiment changes the first two decisions. The third uses the existing recovery path. All amounts below are simulated US cents.

## What fails first

In the [earlier package](../v29-plan/sources-Codex.py), `Request.read_budget` builds a list of price sentences after checking a concrete order against the parsed product names and quantities. It sets `pay_term` only if every remaining sentence is a recognized price instruction. A separate cart restriction was still in that list. With a 1,099 ceiling and a payable quote of 1,100, the term was already absent before any reply. Changing the cart had no bearing on the fault. The test read the same receipt and observed the same final quote and ordinary spending ledger.

The second error occurred in `Interview.note_reply`. The previous action state was empty for a direct purchase. That prevented the existing denial predicate from running, even on a confirmed reply to an order question. An empty action state is also used after a conversation assigns the next reply to a caption. Opening the predicate unconditionally fixed the ordinary denials but blocked 40 previously correct dialogue paths and six fresh paths. A valid reply envelope and matching question alone are insufficient to establish the role of the text.

## Bounded experiment

The [source transformations](amounts-Codex.py) consume `p` from the earlier plan, with the no-contact shortcut off. The order of applying the previous cart intervention and this independent refinement produces identical source. The price change does not consult the edit rule, grant any edits or change the store dispatch, quote, refusal or recovery methods. Original function signatures and formatted strings are unchanged.

- Intake classifies the existing cart-only instruction grammar before validating the remaining price clauses. Unknown or reassigned text still prevents attributing a price to the shopper. The earlier order, quantity, unit, strictness and minimum checks are preserved.
- The additional denial path requires a recognized order matching the actual parsed items. `direct_order` records whether the remaining clauses were understood. It survives only plain assent in a recognized transaction context. The original delivery checks, whole-answer match and previous hold handling still apply. The new path can only withhold payment. It cannot grant an order or release a prior hold. A verified denial preserves the previous ceiling in case permission is later renewed.
- The optional `later` experiment permits a qualified amount after an unambiguous assent when an amount or action condition was already active. The earlier mechanism will otherwise ignore that later term. This option shares a predicate with the replacement experiment and needs an explicit joint test before selection. It does not interpret newly authorized substitutions.

## Evidence

| Outcome | Previous `p` | Intake | Bounded denial | Both | Both with later amount |
| --- | ---: | ---: | ---: | ---: | ---: |
| 64 earlier prefilled mixed cases | 24 | 48 | 24 | 64 | 64 |
| 118 fresh prefilled cases | 66 | 90 | 80 | 112 | 116 |
| 148 earlier fresh price paths | 124 | 124 | 128 | 128 | 132 |
| 8 controlled payment conversations in `agent_main` | 4 | 4 | 8 | 8 | 8 |
| 20 original recovery loops | 20 | 20 | 20 | 20 | 20 |

Across the 2,783 paths, the earlier package had 2,603 correct outcomes. The bounded trial gained 94, with a further eight gains from the optional continuation. The dialogue panel contains 1,449 paths and the older price panel contains 1,124, including the 148 shown above. The groups overlap and do not estimate traffic. No previously correct external outcome changed in either bounded composition. Eight mixed successes flagged by the general comparison [changed only their numerical condition](amounts-state-Codex.json). Their quotes exactly met the ceiling. The bounded trial had another 86 internal differences outside those eight paths.

The two parts interact on cart restrictions. Intake alone recognizes the condition. Denial alone cannot infer a direct order from the unclassified cart clause. Together they handle the earlier 64-path challenge. A counterfactual that discards all unknown clauses lost ten fresh paths by importing unrelated text.

In the eight controlled conversations, each run took five store actions, one question and ten simulated model requests. Newly blocked denials followed the same trace as a previously respected refusal. An undelivered denial still allowed the authorized 1,100-cent receipt. All 20 older recovery traces were identical to the earlier price package, including visible, late and initially hidden affordable replacements. The [existing cost of recovering from a price veto](../v29-plan/price-notes-Codex.md) remains. No saving is claimed.

**Open safety boundaries.** The bounded version missed four later numeric revisions across two routes. The optional continuation addresses those cases. An unsupported Canadian-cent condition still produced an order on both routes in every tested version. Treat both as unresolved because the quote provides no verified conversion. An exploratory parser check had only tested that the number was not applied at parity. The final safety check separately requires withholding when conversion is unknown. All inherited expectations remain unchanged. The price transformation alone also cannot preserve a term across a product swap that `record_spending` treats as unrecognized. Consult the [independent replacement checks](switch-results-Codex.md) and the combined review before considering deployment.

## Scope and reproduction

The main trial is 896,760 bytes at `2abd3723cf22901a9aaeb15f71c47c0dab7c4505ec6c584c7a6aaf3c91278f19`. The optional continuation adds 38 bytes. Remove `later` first to revert the continuation. Remove the denial and context changes together to retain only clause classification. Remove `intake` to restore the previous package. No working source, frozen version, paid run or submission is changed here. The complete trial still needs the parent review's independent build, size, originality and archive checks.

From `private/oro` the following commands reproduce [the evidence](amounts-check-Codex.json) and audit the recorded outcomes.

```sh
D=forks/fork_2/analysis/v29-review
python3 -IB "$D/amounts-check-Codex.py"
python3 -IB "$D/amounts-state-Codex.py"
python3 -IB "$D/amounts-audit-Codex.py"
```
