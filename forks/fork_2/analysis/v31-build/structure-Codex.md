# v31 independent source and entry review

December 17, 2026 · [Protocol](structure-protocol-Codex.md) · [Structural report](structure-Codex.json) · [Entry traces](structure-entry-Codex.json)

**Structural check passed.** The installed working file and distribution are byte-identical at 897,625 strict UTF-8 bytes with SHA-256 `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30`. The [v30 freeze](../../agent_v30.py) matches its original SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. The increase was 1,290 bytes. Another 2,374 fit below the strict 900,000-byte limit. Two independent entry cases still charged against instructions.

## Exact scope

The [structural program](structure-Codex.py) loads no trial generator. It compares all source lines, reverses the allowed changes in memory to recover the exact frozen bytes and independently reverses the syntax edits to recover the entire old tree. It reuses the [earlier compiler fingerprint utility](../v29-build/independent-Codex.py) to compare instructions, constants, exception tables, flags, argument and binding metadata, excluding file and line position information. Child code is compared separately by qualified name and occurrence.

| Installed lines | Change | Byte delta |
|---|---|---:|
| 2584–2586 | Extract the existing continuity expression into `Request.same_instruction` | +253 |
| 2590 | Preserve an existing term only on the recognized shopper channel and reply | +96 |
| 7976 | Capture the existing scope immediately before a fresh individual offer | +43 |
| 8010–8014 | Restore an erased restriction after the verified selection | +522 |
| 8636 | Permit a held sequence of explicit continuity replies before an amount | +108 |
| 8644 | Reuse the matcher for the original continuity check | −178 |
| 8661–8664 | Recognize the new denial after successful delivery | +446 |

The new helper reuses the old matching expression. All 1,281 previous class and function signatures, 11 import statements, 443 formatted strings and 7,218 original string occurrences survive. Added literals are confined to matching expressions, state values, the channel name and text normalization. The nine pre-existing calls to the three changed methods are identical. Three helper calls were added. There are 2,091 compiled objects, up from 2,089. Of the original set, 2,085 matched. The remaining four are the `Request` class body that binds the new method, `Request.record_spending`, `Interview.note_reply` and `Interview.offer_choices`. The two additions are `Request.same_instruction` and the history generator inside `note_reply`. The entry function, dispatch, recovery, price comparison and terminal code retain their compiled fingerprints.

Five adverse controls were detected. They weakened the earlier-choice guard, altered the permitted input channel, changed the initial payment state, admitted partial history or moved an unrelated refresh boundary. The first four fail the independent syntax checks. The fifth changes the compiled fingerprint of `Ending.refresh_checkout`.

## Reachability and consequences

The [entry program](structure-entry-Codex.py) exercises `agent_main` against local stores with scripted model responses. No agent decision method is replaced. The transcript distinguishes the question the model attempts from the message actually delivered. The trace records each changed branch and its active stack to `agent_main`. A derived order duty in the scripted brief permits explicitly testing the order gate on the plain purchase request. A separate script exercises the default interview without that duty.

- The new refusal ran through `Loom.call_reply → CartGate.gate → Interview.send → Interview.note_reply`. “Please do not pay.” in response to “May I place your order?” preserved the requested cardigan and prevented the 1,100-cent checkout. The empty prior scope is assigned before the new test on the successful-delivery branch. The existing cancellation handler still runs after it.
- Both choice restorations ran through `Loom.refuse_holds → SearchDepth.fill_at_decline → CartFill.fill_empty_cart → CartLines.set_cart → Runtime.act → Interview.offer_choices`, with intermediate helpers in the recorded stack. The snapshot is created only on the fresh path. The earlier-answer guard short-circuits before reading the snapshot on reused answers. Named and ordinal choices preserved the hold. A compound choice with an explicit grant still paid. Other unchanged callers of `offer_choices` are `Interview.interview`, `Ending.finish` and `Ending.order_proven`.
- `Request.record_spending` still receives the brief, store notes, shopper replies and checkout refusals from the four original sites. The new helper preserved the 1,099-cent ceiling across “No changes.” through both the order gate and the automatic interview. The later-condition generator was observed on three paths. Strict and inclusive replies at 1,100 cents produced the correct decline and purchase. Those two gate outcomes were already correct on v30. The traces establish execution there and assign no gain for redundant protection.

### Results and bounds

| Scripted outcome | v30 | Installed v31 |
|---|---:|---:|
| Correct terminal and basket | 11/18 | 16/18 |
| Prohibited checkout | 7 | 2 |
| Lost previously correct outcomes | — | 0 |

All 11 protected traces were identical, including calls, contacts, receipts, charges and model roles. All five corrections removed an actual 1,100-cent purchase while retaining the authorized cart. No contact count changed. The new refusal and the two earlier-ceiling corrections used five additional shop actions and six extra scripted model requests apiece. The named and ordinal choice corrections used one extra model request each. In total that is 15 actions and 20 simulated requests, or $0.008 at the fixture rate. The longest installed script used 12 of 24 shop actions. No paid inference or external store was used.

**Remaining failures.** The automatic interviewer asked about color or material despite an attempted final-instructions tool call. In separate histories the buyer responded “Please do not pay.” and “Yes, if the total is under 1100 US cents.” Both versions charged 1,100 cents in both cases. The new order tests require a recognized order exchange. This distinction can block a legitimate veto on an unrelated question. A general phrase matcher also risks treating a requested label as an instruction. These two failing traces remain explicit regression controls. The scripted panel establishes reachability and bounded behavior only.

## Reproduction

Run in `private/oro` on the v31 development checkout with CPython 3.12 and assertions enabled.

```bash
set -euo pipefail
B=forks/fork_2/analysis/v31-build
for stem in structure structure-entry
do
    python3 -IB "$B/$stem-Codex.py" | cmp - "$B/$stem-Codex.json"
done
```
