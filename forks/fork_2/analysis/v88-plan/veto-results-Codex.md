# Spending limits across a pause in buyer approval

## Decision

After v88, test the `isolated` transformation in [veto-Codex.py](veto-Codex.py) for the next combined trial. It keeps an amount through a short, recognized exchange and supplies that amount only when the existing reply handler sees an affirmative. Its standalone size is 900,263 bytes on the 899,880-byte v87 source. Recover space independently, verify unchanged behavior of that reduction, and measure the composed file before freezing. Do not ship any intermediate file from this study.

All counts are deterministic local visits. The inventory, proposed actions, questions and replies are supplied. These tests exercise authorization and completion after item interpretation. They cannot estimate live shopping success, model reliability, competition score or actual spending. Multiple variants of the same exchange share a label. Counts across suites overlap.

## Where the limit disappears

For the mixed pneumatic basket, two valves at 204 and four joints at 35 plus a 23-cent fee total 571 cents. The buyer wants prior approval and sets an inclusive ceiling of 570 cents. The buyer asks when it will arrive, says “Wait”, asks about arrival again and then says “I approve”. In v87, the approval releases a purchase for 571 cents.

1. [send and note_reply](../../agent_v87.py#L7870) count the actual question, extract the reply, check role and delivery, preserve the incoming `active` term and normalize the words. A failed delivery and an unattributed affirmative have different handling. [request_scope](../../agent_v87.py#L2940) classifies the opening restriction.
2. [The ordinary delivery branch](../../agent_v87.py#L8177) moves the original limit into `delivery_term` at turn 1. The buyer's “Wait” reasserts the hold at turn 2. It fails the rule for an arrival question or “Please wait”, so the older delivery marker expires. At turn 3, the current payment term is empty. Restarting the hold stores an empty amount. The old 570 is unavailable when [the grant or conditional-grant logic](../../agent_v87.py#L8182) processes turn 4. A payment veto followed immediately by approval can produce the same fault without a second arrival question.
3. [purchase_hold](../../agent_v87.py#L12906) checks observed payable amount and strictness only when an amount is present. The independent [payment hold](../../agent_v87.py#L12930) also tests the last delivery turn. [whole_cart](../../agent_v87.py#L13143) reads both fields when deciding whether to spend more steps collecting facts. Extending the original marker therefore changes who can buy, who can end the visit, and potentially how many reads a multi-line basket receives.
4. The extra one-turn record in `isolated` stores only the active price pair. Its key is the completed contact count. The first contact must be a qualifying ordinary arrival question or “Please wait” on the original hold with a real amount. An adjacent complete “Wait” or existing full payment prohibition may refresh it. The original delivery marker still follows v87's rules. Failed contacts and the existing recognized neutral replies can carry the extra amount. Other unmatched turns leave the prior key expired. A known grant restores the amount when no active term is present. A conditional grant compares the amounts and keeps the stricter boundary at equal price. No extra permission or cart write is issued. A new cap without a grant needs separate handling.

[Ten paired traces](veto-trace-Codex.json) record the new amount directly. At the 570-cent limit the new record is present on turns 1 through 3. The grant restores 570 and the existing final price check refuses 571. A strict “less than 571” supersedes an inclusive tie. A waiver after the pause expires the extra record. A subsequent fresh hold and later authorization then allow the original 571-cent order. The observer replay requires identical actions, resources and standard snapshots to each uninstrumented visit.

## Results and rejected alternatives

| Challenge | v87 correct | Isolated correct | Prohibited charges before → after | Other findings |
|---|---:|---:|---:|---|
| [Interrupted approval](veto-interrupted-Codex.json) | 752/1,224 | 1,112/1,224 | 456 → 96 | 552 valid purchases kept, 16 prohibited edits unchanged |
| [Buyer envelopes](veto-envelope-Codex.json) | 180/360 | 180/360 | 180 → 180 | All recorded rows equal |
| [Scheduled orchard orders](veto-schedule-Codex.json) | 288/312 | 288/312 | 0 → 0 | All recorded rows equal, 24 missed lower-price orders |
| [Inherited dialogue](veto-dialogue-Codex.json) | 594/594 | 594/594 | 0 → 0 | Recorded rows equal |
| [Weaving](veto-weaving-Codex.json) | 600/776 | 600/776 | 166 → 166 | Eight tied purchases retained their ceiling with unchanged calls |
| [Hardware](veto-fresh-Codex.json) | 536/840 | 544/840 | 298 → 290 | 304 valid purchases retained |
| [Number forms](veto-numbers-Codex.json) | 536/840 | 544/840 | 296 → 288 | All eight fixes on digit-form mixed orders |

For interrupted approvals, 153 labeled conversations cross single and mixed items, quantity setting and quantity changes, and explicit versus automatic closing. Exactly 45 conversations gain in all eight combinations. All 360 changes to calls or outcomes correct an overcharge. The standard state snapshots change on 632 visits, including cases where the charge was already valid. Each arm uses 4,656 contacts, 1,828 writes, 116 reads and 7,824 steps. The comparison checks each resource for each visit and each changed field against its expected value. Zero extra contacts, reads, writes, model requests or paid calls are needed.

| Experiment | Interrupted correct | Why reject |
|---|---:|---|
| Reuse any old stored amount | 784 | 112 lost valid orders, including explicit waivers |
| Match payment or wait prefixes | 1,048 | 40 lost valid orders when the buyer separately approves or qualifies an instruction |
| Recognize only the pause | 912 | Leaves the direct payment veto untreated |
| Recognize only the veto | 952 | Misses the pause and alternating chains |
| Refresh only the turn | 984 | A later arrival question can still overwrite the amount |
| Reuse the previous delivery marker, `bridge` | 1,128 | 80 lost purchases on the buyer-envelope challenge |
| Require newly recognized price ancestry, `anchored` | 1,128 | 32 lost purchases on that challenge after reversing turn order |

The envelope test changes only whether the original ceiling was waived, how the buyer reply was wrapped, and its position relative to the hold and arrival question. It crosses the two holds and two basket shapes. In a critical case the buyer's message has `role=buyer`, a tracking field and the text “I waive my checkout limit.” The existing `known` test excludes the extra tracking field, so the v87 fallback can carry a prior delivery marker across this message. Extending that marker makes a valid later purchase fail. Losses are 80 for `bridge`, 64 for the first adjacency correction, 32 for `anchored` and zero for `isolated`. Each rejected arm gains exactly as many formerly unsafe orders as it loses valid orders. All five arms score 180/360. Comparing only totals would accept every regression.

The disclosure test covers three product forms, thirteen two-reply histories, two closing paths, two cart APIs and joint or separate terminal tools. Each arm makes the same 624 contacts, executes 1,864 steps and incurs 192 identical unavailable gate attempts with no inference. All 24 lower-price changes after disclosure are held under the existing approval logic. The test treats a one-cent drop within an unchanged upper bound as acceptable. A store requiring approval for any quote change could require a fresh contact.

## Remaining failures and separation of work

* For 32 interrupted visits a newly stated hard cap is lost, with or without a previous waiver. Parse complete price prohibitions and bind the fresh term independently. Never infer permission from a ceiling. Check changed totals, strict ties and waivers with the combined edits.
* Sixteen “Not yet” or “Wait, please” variants and 16 role-plus-delivery wrappers still overcharge. Extend each class only with positive and negative controls for mixed permissions, actor conflict and failed delivery.
* Sixteen quoted approvals and 16 near-miss approval codes still permit payment. A price record cannot determine who authorized a purchase. Test reported speech and exact-code matching separately, including legitimate independent affirmative clauses.
* Sixteen protected-basket visits still edit. This belongs to cart authority, independently of restoring a price.
* All 180 explicit “My original instructions are unchanged” controls in the envelope challenge still overcharge. Preserve this as a paired problem with the 180 genuine waivers. Any expansion to message attribution needs to distinguish an actual waiver, a quotation, failure and unchanged instructions before transferring either an amount or a grant. Expiring the extra amount on ambiguous replies avoids the demonstrated new losses while leaving this inherited defect open.

## Reproduction

From `private/oro`, use CPython 3.12.15 with assertions enabled. Keep the regenerated sources in a disposable directory. The v87 source digest is pinned in the transformation. Earlier suite inputs and v87 visits are checked against the archived v87 planning rows. Each ordinary arm repeats a reverse subsample and the scheduled test repeats every thirteenth case in reverse. The envelope stress histories were added in stages as the counterexamples were found. The runner regenerates their entire union.

```sh
d=forks/fork_2/analysis/v88-plan
v=forks/fork_2/agent_v87.py
out=$(mktemp -d)
python3 -IB "$d/veto-Codex.py" "$v"
python3 -IB "$d/veto-run-Codex.py" "$out" "$v" run dialogue weaving fresh numbers interrupted
for group in envelope schedule trace
do
  python3 -IB "$d/veto-$group-Codex.py" "$out" "$v" run
done
python3 -IB "$d/veto-run-Codex.py" "$d" "$v" verify dialogue weaving fresh numbers interrupted
for group in envelope schedule trace
do
  python3 -IB "$d/veto-$group-Codex.py" "$d" "$v" verify
done
```

The archive checks reassemble each ordinary arm from the complete baseline and its differing rows. The envelope archive stores each arm in full. The scheduled archive stores one copy after execution asserts exact equality across arms. Archive verification recomputes counts and integrity checks. Only the run commands execute the agent.
