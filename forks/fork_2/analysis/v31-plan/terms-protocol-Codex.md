# Amount continuity protocol for v31

December 17, 2026. Working v30 and distribution agree at 896,335 bytes, SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. Require frozen v30 to match at verification. These trials use disposable strings and local stores. No credentials, paid inference, installation or submission.

## Decision to test before implementation

[Installed v30](../v30-build/installed-Codex.json) passed only 28 of 46 amount paths. Recognition of unchanged instructions already preserves a shopping stop or payment hold. A prior conditional amount can still disappear when [the spending reader](../../agent.py#L2584) processes a new message. A new conditional approval can be skipped after a previous neutral response at [the first-turn gate](../../agent.py#L8627). The competing explanation is an incorrect receipt or boundary comparison inside [checkout](../../agent.py#L13789). Record the same actual receipt under a strict and an inclusive threshold and intervene on each state transition separately.

- **R** preserves the current conditional amount only when the shopper's entire delivered message explicitly states unchanged instructions. Do not retain it blindly across actual revisions or waivers, or extend the rule to an arbitrary store note. Avoid changes to the ordinary spending ledger, currency conversion and authority to act.
- **L** permits the existing conditional-approval parser after an uninterrupted series of explicit continuity messages under a recognized payment hold. Retain the delivery, question, envelope, unit and full-text requirements. Initially exclude earlier property replies, unrestricted requests, a second numeric revision and preceding mixed messages from expansion. Test a genuine condition after each as a residual.
- Keep the existing meaning of a full continuity phrase. Compare v30, R, L and RL on the same inputs and in both application orders. Inject a sticky limit that ignores a waiver and an incorrect equality rule. Reject any gain at the expense of a new improper charge, missed waiver, lost valid purchase, changed protected cart, incorrect price, new contact, unfinished path or unexplained resource increase.

## Evidence required

Retain the original 46 expectations and test a different amount, multiple products, new cart or quote, price movement, failed delivery, distinct envelope, item and total budgets, currency scope, literal text, explicit waiver and a later valid grant. Compare both direct and automatic completion, including an alternate receipt after a decline. Count actual charges, messages, writes, shop and simulated model calls. Compare any extra recovery work with a pre-existing control where the same condition is recorded. Keep a safe replacement opportunity. A checkout veto is useful only if it preserves allowed edits and valid authorizations.

Distinguish a controlled correction from full-agent scripted recovery and from an unknown real continuation. A changed historical request must not consume the old reply. The main review owns the archived replays, other feature interactions and build gates. Roll back R and L independently. No residual or untested extension is eligible.
