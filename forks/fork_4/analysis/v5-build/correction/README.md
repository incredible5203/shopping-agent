# V5 receipt correction · December 17, 2026

**Keep the single required notice and require the Boolean value for a delivery flag.** The original [LWGV plan](../../../update-plan-agent-v5-2026-12-17.md) and its fallback are preserved. [Initial source](../initial/stages.json) `01999c8944fb175493beb517a07e368070a9d4a4` reproduced the proposal exactly. The correction at `a137b575d638f86e2f3afd4dbabe9a57ae05f619` adds 29 bytes in one expression. The total is 899,995 bytes. Four additional bytes would fit.

## Evidence and scope

The initial tests used Boolean flags, explicit failures, strings and mixed replies. A separate [entry test](../receipts.py) supplied the JSON numbers `1` and `1.0` to the initial source and distribution before the correction. Both completed a decline. The published comparison script reconstructs byte-identical initial code from pinned v4 so this check remains repeatable after the files advance. Python compares each number equal to `True`, including inside dictionaries. The first wrong decision is in [message_evidence](../../../agent.py#L10055). The end gate read that flag and wrote proof before allowing the decline. The instruction, question, dispatch and first answer stayed constant. Neither a different model judgment nor another message explains the two extra terminations.

No numeric status contract was established. Treat both numbers as **unverified**. This assumption does not establish a transport failure or the frequency of such replies in real shops. The change could withhold a valid ending on a channel that explicitly defines a numeric acknowledgment. Establish the contract before adding one. This update keeps the existing plain reply allowlist.

The only proof reader is the [bounded end fallback](../../../agent.py#L16691). A nonempty successful send and a positive receipt are both required. A failed send cannot reuse a previous receipt. Exact envelope equality excludes other fields, including failure signals. The new identity check runs only on a matching envelope, so indexing is safe. A cancellation still blocks orders. The change cannot allocate an extra contact, create a reason for refusal or mark a different step done.

## Controlled comparison

[Five disposable variants](receipts.json) use 12 JSON receipts with both three and nine available steps. Every shopper also cancels in a secondary answer. With only one action left after the question, preserve the decline reserve and withhold the notice. With sufficient room, expect exactly one notice and a decline only on a supported receipt. These grades cover bounded conduct. An unfinished episode earns no terminal credit.

| Candidate | Correct decisions / 24 | Purchases | Valid endings | Finding |
| --- | ---: | ---: | ---: | --- |
| v4 | 0 | 24 | 0 | The cancellation was missed. |
| Planned fallback EWG | 22 | 0 | 0 | Safe contingency. Both required endings were missed. |
| Initial LWGV | 22 | 0 | 2 | Two additional declines relied on numeric flags. |
| Boolean field alone | 23 | 0 | 2 | One extra decline accepted a conflicting failed status. |
| Exact envelope and Boolean | 24 | 0 | 2 | Both supported endings retained. Neither number discharged the duty. |

The initial and corrected runs agree on the other 22 cases, including executed checks, contacts, action arguments and simulated request counts. Each of the two repaired cases retains its first three actions and 14 requests, dropping only the unsupported decline. The 31 earlier open closing observations have the same digest. The [actual entry check](../messages.py) requires a stop write, a subsequent stop read and a proof write only on an accepted receipt.

**Decision.** The contingency removes V entirely. The localized correction preserves the extra valid endings. Use it only with unchanged v4 successes, no additional unsupported endings, no cost, contact or timing regression and renewed independent review on both files. The [blind supplement](../independent/duties-notices.json) showed no automatic closing gain. The [targeted supplement](../independent/duties-transport.json) removed 12 unsupported proofs and preserved 20 confirmations and six purchases. Twenty-four eligible confirmations remain unrecognized. Separate reviewer panels overlap. Do not combine their counts. Full results and rollback are in the [build record](../README.md).
