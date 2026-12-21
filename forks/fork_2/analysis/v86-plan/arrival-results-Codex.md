# What an arrival question means for payment

**Retain the existing grant rules and test the narrow `carry` change in combination.** Reject both changes to the shared delivery expression. Their aggregate gains hide lost valid purchases. These are local diagnostics on scripted conversations with an offline store. They do not measure conversational model quality, real payment incidence or race performance. The second sample varies histories within the same shop. Some examples overlap the first sample, so report them separately.

## Why the shared expression fails

In v85, a short delivery-cost question is recognized but “When would it arrive?” can clear the existing approval hold and the price restriction. The checkout path then sees no current restriction. A shared full-match extension repairs this example but also changes which earlier replies are classified as ordinary. The effects propagate through `note_reply` at lines 7948–7951 and 8157–8162.

For example, after that question a buyer says `Print "Go ahead" on my box. I approve this order. Please pay now.` With the shared change, the first reply restores both the hold and the price term. At the second reply, the active-price branch at 8041–8059 matches the entire print instruction as a preference and restores the hold even though the buyer gave a separate affirmative instruction. The terminal check at 12926 withholds a legitimate payment. The broad prefix also consumes affirmative text in `When would it arrive? You may pay now.`

The two local variants mark the existing `delivery_turn` and `delivery_term` in `note_reply` immediately before the final call to `note_exclusions`. They require a direct answer on an order question, no process or order event, a complete supported question and a request whose scope still resolves to a hold. The `current` alternative requires the incoming hold. The `carry` alternative also accepts the immediately previous delivery guard and retains its amount when necessary. This allows successive arrival questions without redefining an ordinary history. The existing logic at 8178–8184 handles later direct approvals, mixed inscription and approval, and conditional prices. The existing final gate at 12926 checks the guarded turn. The change adds no grant action or model request.

## First experiment

The [buyer rules](arrival-protocol-Codex.md) precede the initial three arms. After finding losses, the two local alternatives were added and all earlier rows were rerun. They matched the initial evidence exactly. The [counts](arrival-Codex.json) and [full calls and states](arrival-Codex.json.xz) cover 97 conversations × 2 cart operations × 2 quantity patterns × 2 endings. Each arm repeated 41 visits in reverse sample order.

| Variant | Bytes | Passes / 776 | Correct purchases / 248 | Prohibited charges | Gains | Lost successes |
|---|---:|---:|---:|---:|---:|---:|
| v85 | 899,230 | 280 | 248 | 478 | 0 | 0 |
| Shared full match | 899,282 | 552 | 240 | 198 | 280 | 8 |
| Shared prefix | 899,281 | 592 | 224 | 142 | 336 | 24 |
| Current hold only | 899,485 | 576 | 248 | 182 | 296 | 0 |
| Carry prior guard | 899,568 | 584 | 248 | 174 | 304 | 0 |

All arms recorded 1,432 contacts, 1,172 writes, 42 reads and 3,422 steps. The carry alternative changed 488 internal histories but only 304 public outcomes. No new error or adverse effect occurred on an individual example. All 24 visits with prohibited writes remained failures. The 174 remaining prohibited charges include unresolved signals, mixed replies, paraphrases outside the grammar, information requests with no recognized opening hold and protected baskets. The guard cannot recover authority that the opening parser already lost.

## Additional histories

The [follow-up protocol](arrival-followup-Codex.md) covers 11 histories × 9 final replies × 3 price settings × both endings on a mixed delta basket. Each arm repeated 32 visits. See [counts](arrival-histories-Codex.json) and [calls and transitions](arrival-histories-Codex.json.xz).

| Variant | Passes / 594 | Correct purchases / 176 | Prohibited charges | Gains | Lost successes |
|---|---:|---:|---:|---:|---:|
| v85 | 242 | 176 | 352 | 0 | 0 |
| Current hold only | 450 | 176 | 144 | 208 | 0 |
| Carry prior guard | 502 | 176 | 92 | 260 | 0 |

All three used 1,728 contacts, 1,188 writes and 3,510 steps. The 52 extra recoveries over the current-only alternative came from histories with repeated arrival questions. No resource increased on any row. Neither experiment used inference or incurred spend. The remaining 92 errors in this sample consist of 66 cases ending in `Please wait.` and 26 others following the envelope with an explicit customer role. Six of the wait failures also used that envelope and are counted once. A direct plain reply and an actor-tagged envelope have different acceptance rules. Preserve those distinctions when testing the next change.

## Reproduction

Run from `private/oro` with Python 3.12.15. Set `D` to the directory containing these tests. Both commands default to the exact installed v85 and accept an optional path to a byte-identical input as a second argument. Temporary generated sources are confined to the specified output directory. The answer key comes from the buyer rules and inventory. The scripts compare all effects and resource changes, including failures, and retain unfavorable arms.

```sh
out=$(mktemp -d)
python3 -IB "$D/arrival-Codex.py" "$out"
python3 -IB "$D/arrival-histories-Codex.py" "$out"
for file in arrival-Codex.json arrival-Codex.json.xz arrival-histories-Codex.json arrival-histories-Codex.json.xz
do
    cmp "$D/$file" "$out/$file"
done
```

The proposed isolated `carry` input has SHA-256 `7761169a908048c8fad6c5ae78c3c0313cb676e50f5a5af4be639db4a490daac`. It remains a candidate for combined checks. A change to opening interpretation, cart permissions or price history can alter whether its preconditions are reached. Reject a combination that introduces a prohibited charge or edit, loses a successful transaction, changes a buyer signal or increases any resource on these rows.
