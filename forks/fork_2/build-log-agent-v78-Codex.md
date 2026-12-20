# fork_2 v78 implementation

20 December 2026 in Berlin · [Approved scope](update-plan-agent-v78-Codex-2026-12-20.md) · [Independent results](analysis/v78-build/README.md)

A buyer may ask for the words “Approved” on a flask, then ask what delivery will cost. Neither instruction reopens a canceled order or authorizes a payment. v78 reuses the existing inscription grammar when checking the buyer's earlier messages. It retains the original cancellation safeguards and adds a payment veto for the current buyer turn. A later real authorization can still be evaluated normally.

The changes are confined to the history checks in `Interview.note_reply` and the existing payment check in `Ending.purchase_hold`. Existing questions, model routing, budgets, approval evidence, cart and payment tools remain in place. The [implementation check](analysis/v78-build/implement-Codex.py) starts from v77, verifies the mechanical reduction, then reverses the behavioral changes to prove AST equivalence of the remaining code.

The selected source is 899,883 UTF-8 bytes with 116 usable bytes and SHA-256 `832aca56b61966dcc0ce22627e4f11b8967a3af12436a02d30183b098971be81`. The two independent store studies preserve all 68 legitimate purchases and avoid 44 payments and 34 edits. Other prohibited charges, cart changes and missed purchases remain. Only an offline evaluation freeze is justified.
