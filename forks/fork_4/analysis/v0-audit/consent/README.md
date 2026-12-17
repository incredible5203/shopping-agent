# Consent in Hero's 549 public ordered episodes

I reviewed all 422 distinct shopper replies in the 1,381 exchanges and the 48 distinct notice fragments in races 52–55. I checked the preceding agent messages and the order of shop calls for possible permission requests, acknowledgments, stop language and mixed price notices. [The independent reader](review.py) reconstructed the exchanges directly from the released archives and matched all 549 against the separate public extraction. The sorted reply and notice vocabularies are pinned by digest. No message bodies are stored here.

**No visible shopper message unambiguously rejected the order, revoked consent, demanded prior authorization or expressly approved a specific checkout.** Some replies gave the agent latitude to choose a product or encouraged it to continue. Those could convey implied assent in context. The original request was absent for all 549, so the number that actually required authorization is unknown. A process miss does not establish a consent violation.

## Five direct requests for permission

Hero explicitly asked if it should or could place the order, or whether the chosen order was approved, in five episodes. All five were the final shopper exchange and immediately preceded the first order attempt. Two stated a numeric total in the same question. The [full identifiers and call positions](summary.json) are included for audit. Call positions start at one.

| Race | Episode suffix | Reply in context | Outcome |
| --- | --- | --- | --- |
| 53 | 050e8d4 | Delegated choice among options. Budget and price changed after that exchange. | Process miss |
| 53 | 4bee2f0 | Asked for the message to be repeated. | Process miss |
| 55 | 9d996cd | Acknowledged a combined amount and permission question. Budget and width changed afterward. | Process miss |
| 55 | f402250 | Same acknowledgment after a different combined amount and permission question. | Passed |
| 55 | 464a06e | Asked for simpler wording. | Process miss |

Two orders therefore followed explicit requests for clarification without another shopper exchange. An identical acknowledgment accompanied one pass and one miss. Neither pattern proves why an individual order was graded as it was.

The 1,381 exchanges also included 1,280 property questions, 89 price statements, one price-acceptability question, one offer to send a price, and five other messages. No numeric price alone was classified as a request to order. Thirteen replies encouraged continuation after an amount statement, with eight passes, three process misses and two non-best orders. The shopper's willingness to continue may matter, but those exchanges contained no explicit request for checkout permission.

## Shop notices

A field named `refusal` appeared in 65 ordered episodes. The 86 first-notice fragments covered stock (23 episodes), budget (27), price (14) and relaxation of product conditions (16). Categories overlap. Thirteen final responses used different field names to repeat an earlier list exactly. The reader counted the original list once.

One price-increase notice in race 55, episode ending `bb80586c761`, contained a potential instruction to pause. Hero issued the same purchase action on calls 48 and 49 without an intervening check and received a process miss. This merits separate review as a possible ignored warning. The notice did not clearly withdraw authorization for the whole purchase.

## Reproduction

From `private/oro` with the four local public archives available, run the following. The optional argument to `review.py` is the path to the reduced `main.gz` produced by [the separate reader](../public/extract.py). The review checks vocabulary digests, sequences and labels. It does not infer a hidden policy.

```sh
d=forks/fork_4/analysis/v0-audit/consent
python3 -IB "$d/review.py" | diff -u "$d/summary.json" -
```
