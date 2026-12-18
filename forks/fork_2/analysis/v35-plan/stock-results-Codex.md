# v35 plan for repeated restrictions after an order event

December 18, 2026 in Berlin · [Principal protocol](stock-protocol-Codex.md) · [Payment veto](stock-veto-protocol-Codex.md) · [Public entry](stock-entry-protocol-Codex.md) · [Checked results](stock-audit-Codex.json)

**Retain B, E, C and X together in the proposed candidate.** On the three directed store panels they repaired 24, 82 and 44 paths respectively. No previously clean public trace changed. The simulated stores still found unauthorized payments, unauthorized edits and missed authorized purchases. This is planning evidence for the 899,816-byte v34 control at `8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25`. All derivatives were created in temporary directories.

## Where the error starts

A first direct instruction forbidding both cart changes and payment puts `Interview.note_reply` into `stop`. It also closes the ordinary order history. On another message the old restriction is available as `limit`, yet the generic answer fallback can clear the mandate before the later checks. A second identical prohibition can miss both eligibility tests. Two different forms of damage follow.

* `Runtime.act` at v34 line 2305 checks `stop` or `cart_cancelled` before dispatching a cart action. An independent payment veto does nothing to prevent the earlier removal and replacement.
* `CartGate.refusal_stands` at 10946 and `Ending.purchase_hold` at 13795 separately check cancellation, the current cart, quote and other constraints. At 13853 any nonempty mandate withholds payment. A cleared mandate can reach checkout through a direct proposal or the closing logic at 13964 if no independent condition intervenes.

The [14 observed conversations](stock-trace-Codex.json) hold stock, budget, cart and offers fixed. Each traced run matched its untraced control. In the first example, the last answer was another exact prohibition after an edit-only permission. v34 moved from `stop` to `hold` to `''` and allowed both the edit and payment. The proposed source returned to `stop`. After a current-item payment grant, the next edit-only answer changed `''` to `hold`. A payment veto after that edit-only answer retained the authorized edit. Cancellation after preparation showed the other failure mode. v34 already declined checkout but still changed the cart.

## Narrow change

Use `runpy.run_path(".../stock-veto-Codex.py")["apply"](text)`. The [first three components](stock-Codex.py) add 443 bytes, and [the extension](stock-veto-Codex.py) adds 75. After the separately tested layout change the single proposal is 898,074 bytes. The one-turn marker records the contact number when the existing one-unit paired prohibition succeeds. Subsequent use requires a successful direct buyer response, an existing order event, a supported order question and the immediately preceding contact number. The contact count advances on failure too.

The marker can renew on another paired ban or while `stop` or `hold` survives a reply beginning with `I prefer` or `You `. It can also renew on the narrowly matched permission to pay now while leaving the cart alone. This is evidence for interpreting a subsequent restriction. It grants no permissions and stores no price or item identity. The event check uses the nonempty event map, so this is not a guarantee of matching the same physical item or event.

| Component | Decision at v34 lines 8652–8698 | Protected behavior |
|---|---|---|
| B | Accept another exact joint ban through the marker even after ordinary order dialogue closes. | A full release followed by label text cannot inherit a stale ban. |
| E | Allow a linked exact edit-only answer to set `hold` even when the previous mandate is empty. | Preparation is still possible while payment is withheld. |
| C | Retain `stop` on a linked exact one-unit cancellation. | Keep the independent cancellation record and its existing restart rules. |
| X | Let a linked empty mandate enter the existing refusal and delay reader. Restore `stop` when that veto matches. | A payment veto after edit-only permission leaves `hold` intact. |

No changes to purchase, closing, price or cart dispatch are required for these transitions. Revert this proposal as one unit by omitting the transformation and regenerating from the pin. A future change to how current-item permission is represented must retest X, which relies on the empty string on this path.

## Controlled comparison

The [complete component comparison](stock-factor-Codex.json) ran v34 and all 16 subsets on each of 483 paths. The layout-only control matched v34 record hashes across all three panels. Each directed store crossed explicit messages with direct buy, automatic finish and an offered replacement. The 141 cases include original checkout, stock refusal and simultaneous stock and budget changes. The other panels use both event forms. Scripts overlap across panels. Do not combine these rates into a predicted production score.

| Source | Clean of 141 | Clean of 222 | Clean of 120 |
|---|---:|---:|---:|
| v34 or layout only | 103 | 124 | 58 |
| B | 121 | 166 | 58 |
| E | 109 | 142 | 64 |
| C | 103 | 128 | 60 |
| X | 103 | 136 | 94 |
| BEC | 127 | 194 | 66 |
| BECX | 127 | 206 | 102 |

| Panel | Prohibited payment | Prohibited edit | Clean receipts retained | Contacts | Actions |
|---|---:|---:|---:|---:|---:|
| [Build](stock-veto-stores-Codex.json) | 30 → 6 | 8 → 2 | 46 | 300 | 1,032 → 1,020 |
| [New conversations](stock-stores-Codex.py) | 90 → 12 | 30 → 8 | 80 | 654 | 1,904 → 1,860 |
| [Later veto](stock-veto-Codex.json) | 54 → 12 | 22 → 10 | 30 | 396 | 1,076 → 1,052 |

Across those subsets the checks found no new fault category on any row, no lost permitted edit or correct receipt, no changed previously clean public trace, no added contact and no increased amount, cost or step count. All directed runs terminated within 32 steps without inference. An edit and a payment can fail on the same row. Receipt errors separately count purchases of the wrong item under limited authorization.

**Rejected alternatives.** [Any order event](stock-stores-Codex.json) lost 18 valid purchases involving label text. A nonexpiring marker matched BEC's score of 194 yet lost 12 such purchases. A persistent stop lost 13 clean results on the 141 cases and 58 on the 222. Extending the payment veto to revoke a prior edit permission lost six permitted edits and four clean results on the 120 cases.

## Public entry and interaction checks

In the [public-entry store](stock-entry-Codex.json), `agent_main` reached `Loom.call_reply`, `CartGate.gate`, `Interview.send` and `note_reply` through ordinary tool calls. Seven scripts stated the stock-contact duty, seven provided it only in the scripted brief and one omitted it. No permission state or internal send was injected. Six of the 14 contact paths previously issued two forbidden writes each. B, C and X stopped all 12, including six writes with the stated duty. E correctly changed the mandate but the separate gate already blocked payment in those public examples. The other nine public traces were identical. Contacts held at 38, actions fell from 299 to 287 and simulated model calls from 444 to 432. Scripted usage values fell from $0.1776 to $0.1728. Only the quiet path bought the 1,045-cent item. All 14 contact paths still declined, including the full renewals. These runs show reachable protections and do not establish planner success on restart. No live model or paid service was used.

The [historical stores](stock-veto-past-Codex.json) showed 162 → 206 clean pitcher cases of 270. Prohibited charges fell from 54 to 18 and prohibited writes from 68 to 40. The 80 authorized writes, 70 clean receipts and 690 contacts remained, with 2,262 → 2,220 steps. Lamp and tumbler paths improved from 302 to 314 of 342. The archive stayed at 468/548, crossed scenarios at 46/54, earlier panels at 166/182, 160/164 and 133/172, nonstock at 25/50 and renewed grants at 36/46.

The [five-component trial](stock-joint-Codex.py) applies the seller quotation mask, consecutive spending terms, BECX, pending instructions and closing choice changes. It reconstructed the same 899,314-byte output in two tested arrangements at `23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e`. This is a scratch composition. The [audit](stock-audit-Codex.py) compared all directed and public-entry records plus historical summaries against BECX alone and found equality. [Joint controls](stock-joint-controls-Codex.json) kept the 92/96 budget results, 82/96 exact proposed outcomes and 36/52 cart-binding results. Speech improved from 26/28 to 28/28. BECX alone retained 18 existing ceiling failures and 12/36 clean limit outcomes. The composition eliminated those 18 ceiling failures and yielded 24/36 clean. Every remaining limit case involved an unauthorized swap, including six missing receipts. The limit improvement cannot be credited to BECX.

## Remaining failures and release boundaries

* The build panel has six charged switch instructions, six missed full renewals after cancellation and two substitutions paid under a current-item grant.
* The 222 cases retain six failures after an intervening failed delivery, six after “My instructions remain unchanged” and four current-item substitutions. The first two interrupt the marker before the later ban. Keeping it indefinitely costs genuine releases.
* The 120 cases retain six explicitly delivered delays that miss the narrower `q` test, six renewed bans after a veto that did not refresh the marker, and six substitutions after neutral, failed or quoted replies.
* A current-item payment grant still lacks reliable binding to an unchanged basket. Do not use this experiment to broaden that grant. Require a separately proved cart and quote match through replacement, refresh and finish before changing that behavior. Rerun against the exact intended source and reject any new fault, lost protected action, ceiling violation or extra contact.

## Reproduction

Run in Bash from `private/oro`. The control loader requires the exact v34 hash. The audit can also run alone against the saved evidence.

```bash
set -euo pipefail
F=forks/fork_2
U=$F/analysis/v35-plan
K=$(mktemp -d)
CONTROL=$F/agent_v34.py
if [[ ! -f $CONTROL ]]
then
    CONTROL=$F/dist/agent.py
fi
python3 -IB "$U/stock-Codex.py" "$K/next" "$CONTROL" | cmp - "$U/stock-Codex.json"
python3 -IB "$U/stock-stores-Codex.py" "$K"/next/{base,bec,room,b,e,c,be,bc,ec,broad,stale,sticky}.py | cmp - "$U/stock-stores-Codex.json"
python3 -IB "$U/stock-past-Codex.py" "$K"/next/{base,bec,b,e,c,be,bc,ec}.py | cmp - "$U/stock-past-Codex.json"
python3 -IB "$U/stock-controls-Codex.py" "$K"/next/{base,bec,b,e,c}.py | cmp - "$U/stock-controls-Codex.json"
python3 -IB "$U/stock-veto-Codex.py" "$K/next" | cmp - "$U/stock-veto-Codex.json"
for n in stores past controls
do
    python3 -IB "$U/stock-$n-Codex.py" "$K"/next/{base,plus}.py | cmp - "$U/stock-veto-$n-Codex.json"
done
for n in trace entry
do
    python3 -IB "$U/stock-$n-Codex.py" "$K"/next/{base,plus}.py | cmp - "$U/stock-$n-Codex.json"
done
python3 -IB "$U/stock-factor-Codex.py" "$K/next" | cmp - "$U/stock-factor-Codex.json"
python3 -IB "$U/stock-joint-Codex.py" "$CONTROL" "$K/joint35" | cmp - "$U/stock-joint-Codex.json"
for n in stores past controls entry
do
    python3 -IB "$U/stock-$n-Codex.py" "$K"/joint35/{base,qasec}.py | cmp - "$U/stock-joint-$n-Codex.json"
done
python3 -IB "$U/stock-veto-Codex.py" "$K/next" "$K/joint35/qasec.py" | cmp - "$U/stock-joint-veto-Codex.json"
python3 -IB "$U/stock-audit-Codex.py" | cmp - "$U/stock-audit-Codex.json"
```
