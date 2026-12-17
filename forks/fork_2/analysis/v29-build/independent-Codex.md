# V29 independent build audit

**Result.** The working and distribution files both have 895,921 bytes and SHA-256 `d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014`. The pinned v28 control has 893,601 bytes. This leaves 4,078 additional bytes before reaching the largest size strictly below 900,000. The audit uses the final installed files and does not import the source generator or previous reserve gate. The [protocol](independent-protocol-Codex.md) preserves rejection decisions from earlier revisions.

## Source and compiled boundaries

The [structural audit](independent-Codex.json) found three changes.

| Method | Bytes added | Verified boundary |
|---|---:|---|
| [Runtime.act](../../agent.py#L2305) | 42 | Extend the existing cart-write stop. Preserve the prior stop, role check and refusal exception. |
| [Interview.note_reply](../../agent.py#L8643) | 2,188 | Insert within successful reply handling, after the existing cancellation signal and before exclusions. The only new instance fields written are `cart_cancelled` and `order_dialogue`. |
| [Ending.refresh_checkout](../../agent.py#L14420) | 90 | Add one return before tool and basket preparation. Preserve everything after that guard. |

Reversing only those parsed statements and the predicate operand reproduces the full v28 syntax tree. The audit preserved 1,281 module and class declaration signatures, 11 import nodes, 443 formatted strings and all 7,192 original string occurrences. All 29 existing direct call sites to the three affected methods remained identical. The 23 added string occurrences are confined to the verified predicate and reply block. A deliberate prompt mutation and an altered reserve threshold both triggered the independent detectors.

On CPython 3.12, each file compiles to 2,089 code objects. No objects were added or removed. Exactly the three named methods differ and 2,086 units match. The comparison covers instructions, exception tables, constant values, nested object references, stack sizes, parameters, flags, local names and closures. It omits filenames and source-location metadata. This is a structural boundary check. It cannot prove the meaning of arbitrary shopper language.

## Reserve, dispatch and cart permission

The [independent matrix](independent-reserve-Codex.json) contains 399 cases per arm, 1,995 executions across v28, the reserve alone, cancellation alone, the installed combination and a deliberately unsafe two-action cutoff. The two isolated controls were made independently by adding or subtracting the single reserve line. Their byte hashes match the respective candidate files. The [store fixture](../v21-instruments/fixture_store.py) serves deterministic responses. Every model attempt receives a local failure and all billed inference costs are zero.

The original [tail](../../agent.py#L2090) is exactly one when no process remains to calculate or the message allowance is exhausted. The old loop tests this boundary before forming a refresh attempt. Its preceding role lookup, cart read, identifier filtering and schema lookup cannot dispatch. The new guard skips only that preparation under the same condition. A live conversational duty leaves the old order and reserve calculation intact. No caller receives permission to purchase stale data.

| Observation | Result |
|---|---:|
| Calls to refresh through the combined arm | 341 |
| Direct probe / purchase guard / forced finish / pending edit / order gate | 105 / 112 / 69 / 39 / 16 |
| Preparations skipped with no dispatch possible | 118 |
| Live-duty boundary preparations retained | 41 |
| Changed outcomes or checked state from the reserve alone, in either pairing | 0 |
| Purchases lost by extending the cutoff to two actions | 10 |

With two remaining actions and an unresolved stock check, the working file used an item read and a 450-unit checkout. The faulty cutoff instead left stock pending and ended without buying. The price-increase case refreshed a 1,300-unit total against a 1,200-unit ceiling and withheld payment. The live-approval case with three actions refreshed the quote, asked and purchased only after the supplied assent. The check compares all recorded store calls, local model-attempt input hashes, receipts, failed and successful edits, pending reads, approval and quote state, contacts, action balance, and event kinds. The combined arm made 88 local failed inference attempts. The reserve itself did not reduce store traffic or model use.

Both v28 and the installed build completed the same 32 purchases with a total of 14,400 in fixture charges. Across the 399 cases, store calls fell from 737 to 717. The cancellation branch prevented 12 disallowed additions and avoided eight now-unnecessary quote reads before blocked pending edits. Immediate and delayed explicit cart-only restarts permitted preparation without releasing payment. Failed delivery, a different product and bare assent could not reactivate an existing stop. Negated, quoted, unrelated and unconfirmed cancellation controls retained their baseline behavior. Two-item and two-unit reinstatements kept the v28 cart actions. These cases protect existing behavior outside the new scope. They do not establish that v28 handles all multi-item cancellations safely.

## Reproduction and limits

Run the scripts from `private/oro`. They check the pinned bytes before saving the local evidence.

```bash
D=forks/fork_2/analysis/v29-build
python3 -IB "$D/independent-Codex.py"
python3 -IB "$D/independent-reserve-Codex.py"
```

The arm order for the per-case digests appears in `order`. For a discrepancy, replay the named case with `observe` and the indicated arm. Revert the reserve by removing its single return. Revert the cart authority change by restoring the original write predicate and removing the inserted reply block together. This audit does not replace the historical gates, a live evaluation, submission checks or release authorization.
