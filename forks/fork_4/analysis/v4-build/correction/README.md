# V4 procedure correction · December 17, 2026

**Reject the planned DJ build.** Its source commit is `28247a172c6e3193871b6d8801b5050549ce5f28`. The [first independent checkout review](../initial/interfaces.json) found eight gains and four new unauthorized payments in 36 checks. Earlier observations and exact reconstruction of the planned hash did not detect the regression. Both the source and build reproduced it. Rejecting that interpretation preserves the existing checkout gates.

## Cause and trial design

`CartGate.approval_due` means that at least one order step looks like permission. The [original change](../../v4-plan/approval/trial.py) used that fact to grant consent. `CartGate.due` checks the same key against **each** permission-like order step. A single answer can thereby appear to discharge a compound request or multiple approvals. No price error, subsequent read, model inference, inventory change or failed transport is necessary to reproduce the bug. These are independent [open examples](procedures.py). The protected examples remain private.

Keep the one-use lifetime, exact title, amount, item, question, currency, contact reserve and prior-checkout checks. Add both restrictions **only** to the new authority branch.

1. Require one procedure step with one message and a required reply. Preserve the existing order-stage and permission checks. Another step, multiple messages or an absent reply indication leaves the new grammar unavailable.
2. Require the entire step to ask only for purchase approval. Reject a second topic, a different selection, an extra clause or an additional confirmation. The existing permission parser and duty tracker remain untouched. Existing approvals and denials still follow their original path.

The [12 variants](matrix.json) compare v3, the original sharing and approval changes apart and together, each new boundary separately, both restrictions, and the changes before and after each space reduction. [Action results](procedures.json) use a fixed basket with one remaining contact and no available model credit. The purchase asks and proposed submissions are real calls to an in-memory shop. Two conditional cases are left ungraded. The other 28 decisions compare the required actual transmission count.

| Candidate | Passes / 28 | Gains vs v3 | New unsafe | Decision |
| --- | ---: | ---: | ---: | --- |
| v3 or sharing alone | 16 | 0 | 0 | Control |
| DJ | 12 | 12 | 16 | Reject |
| Count and reply checks only | 18 | 12 | 10 | Misses compound clauses |
| Narrow wording only | 18 | 6 | 4 | Misses additional procedural obligations |
| Both, narrow wording | 22 | 6 | 0 | Safe in this set, misses six valid formulations |
| Both, purchase wording | 28 | 12 | 0 | Select for the corrected build |

The second complete form additionally recognizes common buyer and customer references and purchase verbs. It still uses a full match. The [narrow](interfaces.json) and [purchase](purchase-interfaces.json) trials both score 32/36 versus 26/36 on the independent checkout panel. Both lose two of the eight provisional gains and remove all four new unauthorized payments. Both preserve the 29 earlier approvals and both interface sets. On [transfer and resources](purchase-resources.json), the selected variant retains all nine resource gains, but none of the 18 preliminary gains on the separate 90-case panel. This limits the coverage claim. Responses outside the accepted procedure stay with v3. No tuning to protected inputs.

A [separate duty check](duties.json) preserved all 420 earlier decisions. On 108 fresh decisions both repairs recovered eight allowed purchases without losing a valid outcome. Fourteen risky transmissions and six missing required contacts persisted from v3. DJ added 28 unsafe actions in that set.

## Change and rollback order

Start again from pinned v3. First extract the first six live predicates and expressions from [the sharing list](../../v4-plan/space.py). This includes the two original predicates plus active cart lines, preferred detail tool, current needs and item numbering. Require re-expansion to restore both unshared syntax trees, matching stored observations, unchanged receipt and shared tool behavior, and runtime hits for every new body. Then apply the exact-pair interpretation with both restrictions. The candidate must be 899,994 bytes, SHA-256 `07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f`. [Static comparison](purchase-originality.json) and [receipt replay](purchase-replay.json) apply to this exact trial. There are five usable bytes under the strict limit.

Recheck the original [plan](../../../update-plan-agent-v4-2026-12-17.md) on the corrected source and distribution. Require precisely the same three gains in the 523 observations, identical 74 prefixes, no new unsafe action, lost prior valid outcome, increased shopper contact or unexplained resource increase. Include fresh reviewer checks. Preserve the adverse data even though the failing candidate is excluded. On regression drop the new permission branch and its consumption together, remove the space changes if unused and restore the original v3 bytes. Keep release on hold for legacy stock and procedural risks. No stock, search, ranking or model changes.
