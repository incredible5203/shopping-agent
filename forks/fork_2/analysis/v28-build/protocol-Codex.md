# Fork 2 v28 development protocol

December 17, 2026 · [Committed plan](../../update-plan-agent-v28-Codex-2026-12-17.md) · [Frozen control](../../agent_v27.py)

Start from `f2efc774f` and SHA-256 `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940`. The 899,961-byte control is identical in the distribution and working tree. Do not edit the frozen artifacts. Work offline.

## First decision to repair

A transaction restriction in the customer's original request can disappear when the model emits no order duty. The current `purchase_duty_hold` returns without an order check in that case. `choice_steps` can correctly treat a generic invitation as optional, but the absence of a question cannot then authorize payment. The five earlier omitted-instruction fixtures all paid. A different explanation for apparent prohibitions is that the customer is quoting product text, applying a condition, limiting a payment method, or changing their mind.

Test an independent, negative-only interpretation of the original request. Restrict its scope to whole, unambiguous instructions and separate a withdrawn request from a restriction on payment. Check a current permission through the existing approval path, never from a selection alone. Leave reply-only interpretation, new questions, positive grants, role inference, approval reuse, repricing, substitution and retry order alone. Contrast a loose sentence search, a narrower complete request and changes in later dialogue. Keep uncertain cases visible. A new customer directive must never be treated as an agent instruction from a listing or model summary.

## Isolation and decision criteria

- Compare v27, space alone, behavior alone on scratch bytes, and the combined source. Check strict size and originality on the candidate before accepting results. Test eliminating duplicate terminal guards with preserved short-circuit order as an alternative to introducing extra type calls. Require exact restoration, structural and execution checks. Reject any new evaluation of a skipped expression.
- Exercise `read_request → read_process → act → purchase_hold` and automatic recovery. Check state both before cart dispatch and after any selection contact. A payment restriction must leave an expressly requested cart intact. Cancellation must stop subsequent edits. Preserve valid, revised and conditional purchases, real prior approvals, rejections, failed delivery and distinct item ownership. Reject any new unauthorized transaction, contact, lost valid order, added charge, unsafe end or resource overrun.
- Preserve the original test programs and expected data. The old decision runner asserts equality with five known bad endings. Run it unaltered and separately compare all unaffected decisions and each changed omission by action and receipt. Do not describe an expected historical mismatch as a pass. Run independent and adversarial checks before promotion. Reject a proposal if its gains require overriding a current allowance or interpreting literal text as payment intent.
- Replay all four paid archives. Stop reuse at changed input, preserve all recorded success paths and report inherited differences. Retest authority, stock, price, coverage, response schemas and timing together. Do not infer a live score gain or freeze, register, submit or charge for the development study.
