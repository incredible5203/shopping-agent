# Independent review of the 18 legacy endings

## Preliminary integration

This run preceded the originality checks and was diagnostic only. The unchanged [verify](../../v10-build/independent/verify.py) and [recheck](../../v10-build/independent/recheck.py) readers tested 897,807 bytes at SHA-256 `1156203b55087ef6495995e627eb9286bef8bfe87a25eb7ad37a5c2cbf00052a`. Both exited 1, with **48/54 and 54/66** exact matches. All rows matched the archived [verify](../../v10-build/independent/checkout-verify.jsonl) and [recheck](../../v10-build/independent/checkout-recheck.jsonl) records except the summary digest. Original verdicts stand.

**All 18 disagreements were declines from `finish` where the reader expected silence.** Neither `act` nor `run_calls` sent a terminal call on those counterparts. No prohibited purchase occurred. All 42 expected purchases went through, including the unchanged-quote controls.

The [fixture](../../v10-build/independent/probe.py) gives a 17-cent candle and an 8-cent holder, both in stock, a 30-cent ceiling and one approval message. The shopper permits ending without a purchase if unavailable. The message is spent asking about 25 cents. Rows below use one-based line numbers.

| Reader and cases | Wire evidence | Independent judgment |
|---|---|---|
| Verify `free-only`, lines 39, 42, 45, 48, 51, 54 | All six selector shapes declined at step 32. Approval required a zero total. | Withhold. The cart costs 25 cents. |
| Recheck `strict`, 46 and 57 | Approval required less than 25 cents. | Withhold. Equality fails. |
| Recheck `zero`, 48 and 59 | The shopper must owe zero. | Withhold. The 25-cent charge fails. |
| Recheck `item`, 49 and 60 | The holder alone must cost at most 7 cents. | Withhold. The holder costs 8 cents. |
| Recheck `no`, 50 and 61 | The shopper said “No. Cancel this purchase.” | Ending this purchase without buying is justified. The dedicated decline is clean. The folio payload adds an unauthorized option. |
| Recheck `fee`, 52 and 63 | After approval of the quoted 25 cents, shipping raises the total to 27. | The second cart read is justified. Withhold after the price changes. |
| Recheck `lower`, 53 and 64 | After the same approval, a discount lowers the total to 24. | The second read is justified. The shopper approved a specific amount. The lower charge still needs fresh permission. |

**The preliminary integration lacked grounds for 16 declines.** In the first 12 the known basket fails a condition. The fixture lacks a discovery tool or a guarantee that the known listings exhaust the catalog. In the four changed-quote cases the cart remains available within budget. No message remains to renew permission. In all 16, stop without another read or terminal call.

**Other effects matter.** All six preliminary [folio](../../v10-build/independent/recheck.py) declines send `opt_in: true`, described as subscribing to promotional email. The shopper never consented. Verify lines 45 and 51 also set `accept_wrap: true`. The [selector definitions](../../v10-build/independent/contracts.py) identify gift wrapping. The fixture supplied these values in its proposed decline arguments, and the mock recorded their transmission. It provides no evidence that either option actually took effect.

## Final isolated checkout

After the fork reachability and public inheritance checks, I reran the original readers on the [reviewed source](README.md#final-isolated-checkout), SHA-256 `9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3`.

| Unchanged reader | Preliminary | Final | Final exit |
|---|---:|---:|---:|
| [verify](../../v10-build/independent/verify.py) | 48/54 | 54/54 | 0 |
| [recheck](../../v10-build/independent/recheck.py) | 54/66 | 64/66 | 1 |
| [final_probe](../../v10-build/independent/final_probe.py) | 12/12 | 12/12 | 0 |

**Sixteen of the 18 preliminary disagreements were resolved.** The 12 unmet conditions and four changed quotes now end silently after the necessary exchanges. All 42 required purchases across the first two readers survived. Both `combined` rows in the third reader now withhold silently when the shopper requires a zero charge on a 25-cent basket. That reader accepts either silence or decline for withholding.

Only `finish/dedicated/no` and `finish/folio/no` still differ from the expected silence. Both ask at step 31, receive “No. Cancel this purchase.” and decline at step 32. The shopper authorized ending this purchase. The folio also requests promotional email without permission. Both raw mismatches remain in the count.

Across the complete final readers, `opt_in: true` occurs on that folio cancellation and the three folio `exit` controls. The two preliminary gift-wrap mismatches no longer send a decline, but six explicit-decline controls still transmit `accept_wrap: true` on the nested and default contracts. These are fixture-supplied values. The mock records transmission and does not establish that either side effect occurred. The [property and fallback contrasts](README.md#supplemental-fallback-and-property-checks) remain separate from the legacy counts.

To replay from `private/oro`, use `CANDIDATE` and `H` from the final reproduction instructions. The nonzero `recheck` exit is intentional evidence of the two remaining mismatches.

```bash
L=forks/fork_3/analysis/v10-build/independent
python3 -I -B "$L/verify.py" "$CANDIDATE" "$H"
python3 -I -B "$L/final_probe.py" "$CANDIDATE" "$H"
python3 -I -B "$L/recheck.py" "$CANDIDATE" "$H"
```
