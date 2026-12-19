# fork_2 v57 implementation

December 19, 2026 in Berlin · [Approved plan](update-plan-agent-v57-Codex-2026-12-19.md) · [Verification](analysis/v57-build/README.md) · [Audit](analysis/v57-build/audit-Codex.json)

U58 installs the selected KP source with 899,897 bytes, SHA-256 `efaf2523ffd99d63e86d7e71bd57e3efb8b9fb082bc657623e77ee98bcee78dd`. That adds 99 bytes and leaves 102 under the exclusive 900,000-byte limit. The only modified body is [Runtime.opening_block](agent.py#L2301). Reversing the order of the two edits gives the same bytes. All 1,279 definitions and their signatures remain intact.

* The cart rule recognizes a request to keep the cart or basket unchanged or as it is. The complete negative edit clause also accepts “touch”.
* The payment rule recognizes a customer's statement that they will arrange their own payment. It accepts both the full and contracted forms.
* Both rules still require the complete list of names and quantities and a supported reading of all clauses. The contact, order-event and grant exclusions remain. [Runtime.act](agent.py#L2319) checks both limitations and role uniqueness before stopping an edit. [purchase_hold](agent.py#L14026) consumes the payment finding independently. Neither rule creates a grant.

The [six existing stores](analysis/v57-plan/README.md) went from 967 to 1,109 correct outcomes in 1,300, keeping all 489 valid purchases. The [independent instrument store](analysis/v57-build/README.md) went from 166 to 280 in 360, retaining 130 valid purchases. Neither result measures the distribution of a future race. The separate 64 procedural probes uncovered twelve extra prevented charges and 32 remaining prohibited writes. The initial expectation of identical procedural histories was rejected after tracing both checks. The store oracle and action counts stayed fixed.

All eighteen decision reports were checked separately from the fresh team, builder and current checks. The independent public inventory covered 354 sources. The team report added fork_4 v39 with zero uncovered matches. The prior 4,156-case matrix, all 1,318 preservation cases and 252 archived wins were retained. No paid invocation, qualification, main-stage measurement or submission occurred.

The candidate is for evaluation. The 672-history dialogue study still has 156 prohibited charges, 24 unauthorized edits and 24 missed purchases. Customer messages and product corrections need further work.
