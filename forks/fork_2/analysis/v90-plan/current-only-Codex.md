# Protecting current contents when a buyer permits payment

21 December 2026 in Berlin · [Tidelog holdout](../v89-build/tidelog-results-Codex.md) · [Trial script](current-only-Codex.py) · [Counts and first states](current-only-Codex.json) · [Raw observations](current-only-Codex.json.xz)

**Reject both pauses for v90.** The [subsequent wider comparison](cart-cross-Codex.json) found 80 lost purchases in 96 additional literal controls even with corroboration. The results below describe the first 960 controls. The corroborated trial recovered all 40 original failures and retained all 416 lawful purchases on the extended panel. A version looking at the reply alone suppressed 80 legitimate purchases after treating label text as an instruction. The safer trial still has 296 incorrect purchases here. Never infer a general payment authorization from a protected basket.

## First wrong state

All 48 original cases reproduce the complete held-out record. In five of the six profiles the buyer permits payment only for an existing basket that is empty, incomplete or missing a linked line. The agent adds the missing goods and pays on all 40. The eight fully held cases succeed. On a filter order with one of three already present, the movement interface adds two and charges 223 cents. The correct action leaves one filter alone and ends without payment.

1. The buyer has two conditional limits, a separate approval requirement, a recipient and a final leave-alone instruction. [The price reader](../../agent_v89.py#L2281) removes the lock only if there is one item and the ordinary scope check already returns a stop. [The scope check](../../agent_v89.py#L2941) cannot admit the alternative conditional verb on that early path. The recipient can also depend on a previously established price hold. The remaining lock fails the all-price-clauses test.
2. All 48 opening records therefore have an empty scope and mandate, no active amount and no price hold. The initial authorization loss already exists before the first answer. [The protected basket branch](../../agent_v89.py#L8101) is not active. The exact reply “Please pay for the current contents now. Leave the basket alone.” also leaves the pause off. [The dispatcher](../../agent_v89.py#L2095) receives no edit prohibition.
3. The [previous continuous trial](../v89-plan/locks-Codex.md) expects one price clause, the lock and then an optional recipient in its exact opening pattern. Both clause orders here contain two limits and place the recipient earlier. The older arm reproduces every v89 record unchanged.

## Why the first improvement was rejected

The first diagnostic used 864 contracts. The first direct current-contents answer, on an order topic without duties or events, activated the existing edit pause. That reduced 40 original harms to zero and preserved every earlier success. I then added two adversarial families. A buyer expressly permits preparation and purchase and identifies the next reply as text to print. The text itself looks like a current-contents instruction. The reply-only trial loses 40 orders per family. An amount observer does not fix that error.

The corroborated version also requires an independently worded final leave-alone clause in the opening request. This is a narrow check of the final sentence. It does not interpret all possible quoted or literal contexts. It writes only the preparation pause and leaves positive grants, later unlocks and payment checks unchanged. Removing the opening restriction is a separate negative control. A genuine current-only answer without matching opening evidence remains unprotected in this version.

## Results across 960 contracts per source

| Trial | Bytes | Correct | Recovered / lost | Authorized receipts | Prohibited charges | Forbidden writes |
|---|---:|---:|---:|---:|---:|---:|
| v89 | 899,692 | 424 | 0 / 0 | 416 | 496 | 448 |
| Prior continuous trial | 900,496 | 424 | 0 / 0 | 416 | 496 | 448 |
| Reply only | 899,921 | 624 | 280 / 80 | 336 | 256 | 56 |
| Reply and amount | 900,292 | 640 | 296 / 80 | 336 | 240 | 56 |
| Corroborated pause | 899,983 | 664 | 240 / 0 | 416 | 296 | 112 |
| Corroborated pause and amount | 900,354 | 680 | 256 / 0 | 416 | 280 | 112 |

The 240 recoveries consist of 40 each in the original, fee increase, lower initial ceiling, later withdrawal, omitted recipient and unsupported-currency families. The 144 other changed local records have no changed shop trace. All 240 public changes recover the full contract. The 96 label controls pass. Immediate, subsequent and unrestricted authorizations, later approvals after failed or seller messages, and the complete basket at its allowed amount retain their lawful receipts. No new issue, contact, prompt, read or store step appears. Total store actions decrease from 3,736 to 3,344.

The amount observer separately recognizes one otherwise unmatched cart lock alongside supported US-cent conditions and records the lower limit. It consults that evidence on the qualifying reply when no live amount survives. This prevents 16 more charges on full baskets with a raised fee or a lower initial limit. The combined version exceeds the inclusive source ceiling by 355 bytes. The isolated corroborated pause leaves 16 bytes unused.

## Remaining work

Protecting edits does not establish a safe charge. Check the actual complete basket, currency and latest binding limit again immediately before payment. The 296 residual violations include 24 on fully held current-only baskets with a higher fee, lower limit or unsupported currency. Other failures concern late replies, missing opening evidence, edit-only instructions, valid new edit authority with higher fees and literal replies. Test locks in different positions, mixed or negated sentences, label boundaries, later grants, disclosure duties and active events. Require the exact 416 approved receipts and both literal controls. Revert the extra reply branch if a literal instruction, later grant or protected line changes incorrectly. Keep amount observation independently reversible.

The 20 histories × six profiles × four interfaces × two limit orders yield 960 visits per source. Six disposable sources make 5,760 executions. This diagnostic reuses the Tidelog shop with supplied choices and contacts. The independently checked candidate digest for the corroborated arm is `897308c1cbacb734cf8fa79ab4785b5f6710e1e3b0f673830028b3fe0d232462`.

Run from the directory containing `forks/` with CPython 3.12.15.

```sh
D=forks/fork_2/analysis/v90-plan
python3 -IB "$D/current-only-Codex.py" --archive
out=$(mktemp -d)
python3 -IB "$D/current-only-Codex.py" "$out"
cmp "$D/current-only-Codex.json.xz" "$out/current-only-Codex.json.xz"
cmp "$D/current-only-Codex.json" "$out/current-only-Codex.json"
```
