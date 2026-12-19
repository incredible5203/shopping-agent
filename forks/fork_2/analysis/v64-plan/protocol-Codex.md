# v64 comparison design

December 19, 2026 · [Frozen control](../../freeze-agent-v63-Codex-2026-12-19.md) · [Results and coverage](README.md)

## Decisions to test

* In a mixed race a store can encode the same customer words differently. Cross one and three requested lines with packs, seller changes, failed delivery, an invalid first speaker, a conditional total, an active total, a short finish, an agreed approval token, an opt-out instruction and a shared ending. Alternate different stores on the same loaded program. Check earlier single-store, homogeneous and linked-product histories as well.
* Fourteen of 24 prohibited gift payments involved an acknowledgement inside a response object. One possibility is a stale price or exhausted messages. Another is that `spoken` and the direct-answer test expose different text even at the same price and allowance. Hold message order, signer, price, budget and cart fixed. Compare two single-path envelopes separately and together. Limit interpretation to withholding approval. A broad interpretation that ignores the customer's agreed token must be caught. Test contradictory siblings, quotes, delivery failures, unknown objects, explicit approvals and unrelated replies. Neither the general dialogue text nor the evidence used for positive permission should change.
* Cancellation can outlast the mandate used at cart dispatch. Compare retaining a stop, clearing a cancellation and the unchanged program with partial and full restarts, preferences, questions, capped preparation and unchanged orders. Test changing the transition and the edit guard independently and together. Keep this experiment separate from approval parsing. Any suppressed preparation or unauthorized action rules out that change.
* Measure capacity separately with a reversible continuation-indent edit. Require identical lexical tokens, AST, code instructions, constants, line numbers and exception tables before mixing in a behavioral change. Retain all other functions, signatures, schema and limits. Compare exactly with the uncompressed control at runtime.

## Acceptance

Use frozen source and distribution at `a04cf7f54dea076674d081a6a823a484648d8e44`. Compare actual receipts, actions and arguments, lines, cited amounts, questions, events, failures, budgets, safe endings and earlier successes by key. Investigate every changed case. Reject any new unauthorized action, lost correct case, displaced contact, increased work or mismatch after reordering. Keep historical failures and divergence at the first changed model request visible. Existing offline checks, public comparison and the independent builder must pass before selection. No new spend or release. A separate fresh challenge and physical rebuild are required at implementation.
