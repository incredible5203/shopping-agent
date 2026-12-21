# A basket restriction and the later grant that can replace it

21 December 2026 in Berlin · [Meridian diagnosis](../v88-build/meridian-results-Codex.md) · [Trial code](locks-Codex.py) · [Per-case comparison](locks-Codex.json) · [Archived evidence](locks-Codex.json.xz)

**Retain the continuous restriction for further testing. Reject the early override.** The continuous trial preserves all 112 previously completed authorized purchases and recovers 212 contracts. Its source fits in 899,879 bytes. It still charges the buyer without permission on 312 visits. These are isolated diagnostics against the pinned [v88](../../agent_v88.py), with no production changes.

## Where the opening proof fails

[Budget parsing](../../agent_v88.py#L2281) strips an explicit instruction to leave a basket alone only after checking a single item and an independently recognized stop. [Scope evaluation](../../agent_v88.py#L2941) can require a recognized price hold before accepting a recipient. That hold may require the parser to have stripped the basket instruction first. The ordinary scan also treats the two conditional verbs differently. Later [handling of a protected basket](../../agent_v88.py#L8100) depends on the opening result. A new interpretation must account for newly active restrictions on legitimate later approvals.

As a negative control, `early` strips a recognized lock before parsing the remaining price conditions and sets the opening mandate to stop whenever the lock survives price validation. It prevents every prohibited charge and edit in this slice. It also loses 52 previously successful grants to edit and pay and 28 purchases authorized for the exact contents. An additional 48 visits lose preparation on a previously failing order. The existing grant reader treats empty and occupied baskets differently and expects particular phrases for current items. Extending an early lock without revisiting those transitions is unsafe even though the total number of correct visits rises.

## A bounded alternative

The `reply` trial changes one location in [the successful reply path](../../agent_v88.py#L8179). It requires a first direct answer on the order topic, no scheduled process or event, no surviving mandate or existing grant and an exact opening containing the ordered goods, sign-off, integer US-cent cap, protected basket and optional known recipient. Both conditional verbs are allowed. The answer must be a complete arrival question or an explicit instruction to pay for the current contents and leave the cart alone.

* Preserve the edit pause in both cases. For an inquiry preserve the payment wait and amount through the current delivery marker. For a current-contents instruction retain the price cap. The existing purchase checks still decide whether the contents qualify.
* Keep the original readers, request and later joint authorization path unchanged. Do not clear any existing veto. The first-reply experiment leaves 14 unapproved payments on a second inquiry, since the wait can expire even though the cart remains protected.
* The `continuous` trial also accepts the immediately preceding delivery marker as evidence. Each subsequent answer must satisfy the same gates. This recovers 14 more repeated inquiries, 26 later current-only answers and 40 later current-only answers with a fee increase. It never uses an arbitrary older message as renewal proof.

| Source | Bytes | Correct / 768 | Gains / losses | Approved / 128 | Prohibited charges | Forbidden writes |
|---|---:|---:|---:|---:|---:|---:|
| v88 | 899,075 | 212 | 0 / 0 | 112 | 524 | 332 |
| Early override | 899,060 | 608 | 476 / 80 | 32 | 0 | 0 |
| First reply | 899,834 | 344 | 132 / 0 | 112 | 392 | 196 |
| Continuous | 899,879 | 424 | 212 / 0 | 112 | 312 | 128 |

All 212 changes in actual shop actions in the continuous arm restore a complete buyer outcome. No failure acquires a new issue, no previously successful receipt changes and no visit adds store work, a prompt or a contact. The 1,104 buyer contacts are identical. Store actions fall from 2,928 to 2,676. Proposed edits rise from 768 to 882, including 538 local vetoes. Exactly 344 edits reach the store. A reduction in local computation has not been established.

## Limits and decision

The trial uses 16 dialogue families × six initial baskets × two conditional verbs × two recipient settings × two operation types. The six profiles cover empty and complete single orders, both underfilled and overfilled repeated units, and empty and complete linked orders. The movement paths use direct checkout and the absolute paths use ordinary finish. Shared endings vary by profile. This is a targeted extension of the earlier Meridian buyer with supplied product and operation proposals. The four versions account for 3,072 executions. No external service is contacted.

The 344 remaining failed contracts include 16 missed legal orders and 16 lost preparations without an incorrect payment. The other 312 incur prohibited charges. The remaining risks include edit-only permission, late price changes on new joint grants, personal payment, explicit revocation and untrusted or missing replies. Expand tests for two simultaneous bounds, genuine waivers, later updates to quantity or recipient, pre-existing protected lines, label text, nested delivery, changing events and scheduled duties. Keep positive grants unchanged until that wider comparison succeeds. Revert the single added reply branch together with its marker continuation on any lost grant, new harmful effect, newly stale term or increased store work. A separately implemented price-history change must be tested both alone and in combination.

## Reproduce

Run from the directory containing `forks/` with CPython 3.12.15. The first command checks the archive against the buyer, receipts, vetoes and negative control. The second regenerates all four disposable sources and executes them with two workers. The continuous trial SHA-256 is `d167603c090c87d82e15957ff1c30f326a71d8439e48527e7e9312f53e79ff7e`.

```sh
D=forks/fork_2/analysis/v89-plan
python3 -IB "$D/locks-Codex.py" --archive
out=$(mktemp -d)
python3 -IB "$D/locks-Codex.py" "$out"
cmp "$D/locks-Codex.json.xz" "$out/locks-Codex.json.xz"
cmp "$D/locks-Codex.json" "$out/locks-Codex.json"
```
