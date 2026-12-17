# Choice holds and repeated preparation in frozen v29

December 17, 2026 · [Protocol](choice-protocol-Codex.md) · [Frozen control](../../agent_v29.py) · [Paid observations](../v29-paid/choices-Codex.json)

**Decision.** Accept only local spelling reuse and earlier empty-pool refusal for the combined checks. Keep offer ownership, evidence requirements, customer authority and retries intact. These edits reduce local computation. All 69 blocked cart proposals remain. This is a low-priority efficiency change. Scores and billed calls do not improve on the fixed histories.

## Where the holds begin

[Choice extraction](../../agent_v29.py#L2938) compares a model-generated process step with the original shopper instruction. [Process registration](../../agent_v29.py#L2975) retains the duty, the need for an answer and the requirement to show alternatives. An unresolved choice consumes [contact and action reserve](../../agent_v29.py#L2087). The [initial interview](../../agent_v29.py#L8059) cannot proceed to ordinary questions if the offer fails.

At [cart dispatch](../../agent_v29.py#L2312) an unsuccessful offer or a conflicting line can suppress an edit before it reaches the shop. The local reason is distinct from a network failure. [Ownership](../../agent_v29.py#L7909) comes before [candidate proof](../../agent_v29.py#L14057), [field selection](../../agent_v29.py#L7930), display, answer interpretation and [conflict detection](../../agent_v29.py#L8011). A proposal for a different known item may continue without discharging the choice. A future [purchase hold](../../agent_v29.py#L13750) still sees the unresolved obligation. [Finishing](../../agent_v29.py#L13919) and [ordering proven lines](../../agent_v29.py#L14581) also consult it.

The [complete replay](choice-history-Codex.json) found nine histories with a pending duty at offer entry. Four earned full credit. There were 85 such evaluations. Of 74 at cart dispatch, 69 returned false and five continued for other lines. There were also nine interviews, one finish and one order attempt outside that dispatch path. Only three of the 85 evaluations sent messages. Of 65 adjacent pairs of blocked proposals within the four failed episodes, just seven shared the observed step, revision, proposed lines, due steps, candidate counts and detail count. Even these inputs do not establish identical evidence. Caching a rejection across attempts could suppress a legitimate retry.

| Group and first task ID | Blocked edits | Earliest observed cause and provenance |
|---|---:|---|
| Ordinary, `t-fa3dff6e42` | 15 | The shopper invited ordinary questions. The summary added a timing obligation. At the final offer 8 of 40 named products qualified, but the duty specified neither a property nor recognized wording for alternatives. [The field guard](../../agent_v29.py#L7950) stopped presentation. |
| Event single, same ID | 8 | Another timing summary of the same invitation. At the final offer 18 of 38 named products lacked detail. All 20 detailed products failed `fastening: slip-on`. No property could be constructed. |
| Six products, `t-56b3551396` | 19 | The duty matched item 4. At the final offer 33 of 47 named products lacked detail. All 14 remaining products failed `sugar: sugar free`. The shopper's wording classified that value as a dietary need. |
| Event six, same prefix | 27 | The step identified cola while the item name included sugar free. The full-name test found no owner. The [group path](../../agent_v29.py#L7911) stops above four items. No candidate check was reached. |

The [candidate trace](choice-proof-Codex.json) records the first failed condition for each examined listing, aggregated per invocation. Missing detail and failed strict evidence checks are distinct from unavailable inventory. The four-item sibling of the six-product histories matched item 4 immediately, offered six eligible products and earned full credit. Both correct declines beginning `t-43bc201724` had an empty pool. Two products failed the packaging requirement and two exceeded the budget. The ordinary and event versions of `t-6fd2a792df` both sent an offer with four candidates, yet only one received credit. Offering is not proof of correct selection.

## Controlled branches

At the first verified offer, the [isolated field experiment](choice-field-Codex.json) changed only one property label while keeping its value, observed listings, other requirements and price limits. Each original count was reproduced on restoration. No branch sent a request, wrote a cart line or received a continuation score.

- Six-product cola candidates increased from zero to eight when the sugar-free value was checked as a dietary need. Reversing the label on the successful four-product case removed all six candidates. In the event six-product case the complete item name matched item 4 uniquely. Examining that item separately found 24 eligible under the dietary requirement and zero under the sugar label. The actual history stopped before this check.
- On ordinary footwear, changing closure to fastening reduced two candidates to zero. On the event history, changing fastening to closure still produced zero at the first opportunity. Attribute translation alone does not ensure discovery. A generic synonym table would also affect [strict item tests](../../agent_v29.py#L12012), stock recovery and final basket validation. This probe grants no authority to adopt one.

The [timing experiment](choice-timing-Codex.json) covered all nine recorded summaries with a choice. Broadening which generic summaries are treated as an invitation, with or without the earlier v26 restrictions, changed the third model request on both footwear assignments before any store action. No later recorded response was reused. The other seven histories matched. The [fresh controls](choice-check-Codex.json) show why this is unsafe. The guarded version passed all 36 earlier invitation cases, up from 34, and recovered two simple invitations. It also exposed ten purchases with an additional mandatory customer step, such as a prior message, size verification or a go-ahead. Each charged 1,100 simulated cents with no contact. The broad variant exposed 14. Combining the guarded change with the local edits preserved all ten failures. Reject both timing variants.

## Supported scope and rollback

[The transformations](choice-Codex.py) operate on a disposable v29 string. Reuse the spelling of the current step only within that step. Keep per-product and per-property evidence fresh. If the already collected candidate list is empty, the field loop has zero iterations and even the topic fallback requires a candidate. Return the original refusal before spending work on that fallback. Re-run proof at every subsequent call. Keep stale-choice removal, message reserves, exclusions, prior answers and cart checks in their existing order.

| Variant | Bytes | Step spelling calls | Complete histories | Retained successes |
|---|---:|---:|---:|---:|
| v29 | 895,921 | 1,195 | 74 | 51 |
| Spelling only | 896,019 | 74 | 74 | 51 |
| Earlier refusal only | 895,958 | 1,195 | 74 | 51 |
| Both | 896,056 | 74 | 74 | 51 |

Both application orders yield SHA-256 `950373a2dba966583790bec9d4ee35de0e8253b9ded55a8d7c93c3df7379d042`. The 31 single-owner empty pools skip the later topic check. All three safe variants reproduced every checked offer trace and all 1,392 inference requests, 2,569 shop actions, 204 contacts and recorded terminal outcomes. Counts describe operations on the original histories. No latency or score benefit has been measured.

The fixture comparison preserved all 62 local duty cases, 27 choice examples, the results of 19 ownership probes and the outcomes of 36 invitation checks. On 18 new retry histories the first three proposed edits must be held without a write or a contact. The original, each component and both together passed all 18, retaining eight purchases, ten declines and 11,200 simulated cents. An intentionally unsafe empty-field bypass sent 36 early writes. It failed all 18 cases despite retaining the same terminal counts and aggregate charge. On the recorded inputs the bypass diverged on four histories, including two correct declines. Their later outcomes are unknown.

For integration, require the same non-increase in spelling work per episode, identical contact and state traces, all fresh gates and the combined source checks. Remove either local edit independently if it changes any protected result. Restore both for a complete choice rollback. Future behavioral work should separately establish the scope of the shopper instruction, identify a unique owner and verify compatible property semantics with conflicting-field controls. No paid calls used these trials.

## Reproduction

Run in `private/oro` with assertions enabled. Use a temporary output directory. The proof and field scripts verify the stored history against fresh native observations. The raw archive stays outside Git.

```bash
set -eu
Y=forks/fork_2/analysis/v30-plan
N=../../local-runs/fork2-v29-2026-12-17/paid
T=$(mktemp -d)
python3 -IB "$Y/choice-Codex.py"
python3 -IB "$Y/choice-check-Codex.py" > "$T/choice-check-Codex.json"
for n in history proof field timing
do
    python3 -IB "$Y/choice-$n-Codex.py" "$N" > "$T/choice-$n-Codex.json"
done
for n in check history proof field timing
do
    cmp "$Y/choice-$n-Codex.json" "$T/choice-$n-Codex.json"
done
```
