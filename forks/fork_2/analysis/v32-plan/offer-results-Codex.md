# A verified product choice can erase an active payment condition

December 17, 2026. **Select the local offer change O for the next build, subject to the combined release checks.** It protects a ceiling already active when the agent asks a fresh item question. It has no demonstrated effect on the main race score. The [protocol](offer-protocol-Codex.md) and [disposable transforms](offer-Codex.py) pin working and distributed v31 at `238619bab` and independently verify frozen v30. O alone adds 190 UTF-8 bytes to 897,625, reaching 897,815. [The manifest](sources-Codex.json) identifies the payment intake trials D and T and stock trial S. All results below are offline.

## Where the state is lost

| Stage in v31 | Evidence and consequence |
| --- | --- |
| [Read the request](../../agent.py#L2487) or [read conditional permission](../../agent.py#L8639) | A purchase with a ceiling can have an open operation state `mandate == ''` while `pay_term` still limits the payable total. A pair such as `(1500, True)` requires strictly less than 1,500 US cents. The ordinary budget and any item limits stay separate. |
| [Ask about an item](../../agent.py#L7958) | The interviewer either reuses an earlier answer or sends a new question. Only a fresh exchange captures the old operation state. [Sending](../../agent.py#L8598) processes the reply and records prior selections. |
| [Interpret the answer](../../agent.py#L8633) | [The generic spending reader](../../agent.py#L2587) clears the numerical condition on replies outside a short continuity grammar. “I prefer amber.” preserves it. “Amber, please!” and “The second one, please.” erase it before product validation. This is the first divergence. The generic reader also has to allow real withdrawals and revisions. |
| [Validate the selection](../../agent.py#L8010) | The existing narrow rule restores an erased `hold` or `stop` after a neutral, visible selection. It has no saved amount. The item need, chosen owner and version advance correctly even on the failed payment paths. |
| [Edit](../../agent.py#L2314) and [finish](../../agent.py#L13937) | Both can revisit the selection gate. [Dispatch](../../agent.py#L2323) checks [the payable amount](../../agent.py#L13802) after refreshing pending facts and checking spending limits. With no `pay_term`, the comparison is skipped. A correct cart and fee quote can therefore produce an unauthorized receipt. |

In `strict/repriced 1500/finish/0` the shopper first requires approval, then allows a total under 1,500 cents. The second lamp is selected by ordinal. Both implementations edit that lamp once and see the price drop from 1,515 to 1,500 including fees. v31 loses the strict condition and checks out. O keeps it and ends without purchasing. The same selection at 1,499 is bought. A ceiling of 1,500 inclusive also permits equality. At 1,501 after an initial quote of 1,485 the inclusive ceiling prevents payment. Using the last quote and preserving the strictness bit are both necessary.

For each of the 72 O gains on the independent store, a second run of unmodified v31 supplied only the missing tuple at the final decision. Every public outcome and full action sequence matched O. This localizes those outcomes to loss of the condition. The probe never supplied an authorization. [Detailed traces](offer-store-Codex.json) use `arms.*.rows` and `probes` as references into `legend`. States record operation, amount condition, chosen count and contact count.

## Selected boundary and adverse alternatives

Snapshot the amount with the operation immediately before the existing send. Restore only on an accepted fresh choice with the current operation open and the prior operation open or restricted by `hold` or `stop`. Restore the numerical tuple only if it existed and has been erased. Apply the existing exact one-word or hyphenated preference grammar with its command exclusions, or an unambiguous ordinal within the displayed options. A valid ordinal can designate a finish named “proceed” without the shopper issuing that command. Keep the delivery checks, stale answer path, veto handling, owner matching, explicit grants, spending ledger and final comparator unchanged. The local snapshot expires with the question.

| Independent lamp and vase stores | Correct / 196 | Authorized purchases / 76 | Correct nonpayments / 120 | Lost v31 successes |
| --- | ---: | ---: | ---: | ---: |
| v31 | 108 | 76 | 32 | 0 |
| O | 180 | 76 | 104 | 0 |
| Restore after any accepted value | 180 | 68 | 112 | 8 |
| Keep the term across every reply | 164 | 52 | 112 | 24 |
| DT | 112 | 76 | 36 | 0 |
| DTO | 184 | 76 | 108 | 0 |
| DTOS | 184 | 76 | 108 | 0 |

The [generator](offer-store-Codex.py) crosses 49 scripts with direct dispatch or automatic ending and zero or one spare contact. Each script contributes four related paths. All original successful public traces were identical under O, DT, DTO and DTOS. All 196 edit and empty-cart requirements were met. Store actions before the final action were unchanged for O, DTO and DTOS. There were at most five store calls, two contacts and zero inference requests. The two combined arms produced identical trace rows.

The broad option ties O on total correct paths while blocking two genuine releases, including a waiver in the second product reply. Sticky retention additionally blocks later waivers, a waiver before asking, reuse after a waiver and an explicit replacement allowing a higher total. Failed delivery cannot release a ceiling. On a two-item request, a genuinely neutral second selection keeps the original condition while an explicit second-item waiver allows the 1,501-cent purchase. The tighter spending ledger independently blocks a 1,499-cent total even under a 1,500-cent ceiling. Raising the ledger while keeping the checkout condition leaves the ceiling effective.

## Historical and entry checks

| Original panel | v31 | O | Corrected decisions |
| --- | ---: | ---: | --- |
| Bookcase | 92/104 | 96/104 | Both strict and inclusive conditions followed by a fresh selection, on two routes |
| Kitchen | 116/152 | 128/152 | A tight term, request ceiling and a later unchanged reply, on four routes |
| Mixed order | 16/28 | 18/28 | Strict equality followed by a fresh selection, on two routes |

[Historical replay](offer-prior-Codex.py) reproduced all three archived v31 row sets and the earlier kitchen diagnostic exactly. [Results](offer-prior-Codex.json) show no loss, altered public success, extra contact, higher charge or extra work under O. Indiscriminate retention lost four bookcase and four kitchen waiver paths. The original bookcase intervention also reproduced the four O repairs. The panels overlap with the wider factorial checks and must be kept separate.

[Scripted entry](offer-entry-Codex.py) runs `agent_main` against local store and model transports. All 18 original v31 public traces matched the archive before adding ten new cases. [The 28 paths](offer-entry-Codex.json) give 24 correct on v31, 26 on O, 26 on DT and 28 on DTO and DTOS. O protects the 1,099-cent cap against a named selection or ordinal at 1,100 cents. DT handles the two unsolicited instructions on an automatic question. The offer repairs each use 10 store steps with one extra model refusal, 14 to 15 model calls and simulated cost 0.0056 to 0.0060 USD. The unsolicited limit separately costs 5 to 10 store steps and 11 to 17 model calls. The unsolicited refusal keeps its original 5 steps and 11 calls. Contacts and prior wins are unchanged. Both adverse alternatives block the explicit release.

[Step-limit checks](offer-tight-Codex.py) repeat five scripts at 10, 12 and 16 allowed actions. [Their traces](offer-tight-Codex.json) show 9/15 on v31 and 15/15 on O, DTO and DTOS. Each used five store actions and one contact. Four repaired paths required one more simulated model refusal. Under the ten-step limit both repairs used the same 14 calls as v31. None of these experiments estimates paid cost or model behavior.

## Remaining failures and release conditions

- O alone leaves 16 unsafe paths in the fresh store. A previously answered choice followed by a newly stated limit requires T, which repairs four. The previously answered choice must never replay its old authorization state.
- DTO and DTOS still miss 12 paths across three scripts. A direct command-like finish and a multiword finish fall outside the narrow preference rule. A strict revision after a request-level ceiling can erase the original term and fall outside the new intake scope. The phrase “Proceed, please!” is graded as a product answer in this fixture. Its real-world ambiguity warrants separate treatment.
- The independent release case `replaced term` permits 1,501 cents and therefore has the right receipt even though the new numerical term is absent. The separate `revision` panel moves the final quote across both replacements. It retains the original 196-path oracle. v31, O, DT, DTO and DTOS each score 8/12. Both endings pay at 1,551 after a replacement requiring less than 1,551 and at 1,500 after a revision requiring less than 1,500. Sticky retention scores 6/12 and blocks four valid purchases under the higher ceiling. This failure needs a separate revision parser with paired probes at each new boundary.
- An unrelated question can still erase the term. The width of offer recognition, stale histories, compound price terms and broad retention need separate investigations. Enlarging the restore rule without preserving compound waivers already failed.

Accept O only if the historical, fresh and entry results reproduce, every protected receipt and edit stays exact, the extra model work is confined to the observed repairs, and the complete source passes the combined size, originality and regression checks. Remove the snapshot, amount predicate and restoration together to roll O back. Keep the prior v31 operation restoration in place. The independent DT control quantifies the resulting lost protection.

## Reproduction

Run from the repository root. The first command generates all pinned trial files in a new temporary directory. Assertions are required. The scripts use local fixtures and never send a real order.

```sh
set -eu
W=forks/fork_2/analysis/v32-plan
OUT=$(mktemp -d)
python3 -IB "$W/sources-Codex.py" "$OUT/arms" > "$OUT/sources.json"
cmp "$OUT/sources.json" "$W/sources-Codex.json"
python3 -IB "$W/offer-prior-Codex.py" > "$OUT/prior.json"
cmp "$OUT/prior.json" "$W/offer-prior-Codex.json"
for check in store entry tight
do
  python3 -IB "$W/offer-$check-Codex.py" "$OUT/arms" > "$OUT/$check.json"
  cmp "$OUT/$check.json" "$W/offer-$check-Codex.json"
done
```
