# fork_2 v50 implementation

December 19, 2026 in Berlin · [Development decision](update-plan-agent-v50-Codex-2026-12-19.md) · [Installed verification](analysis/v50-build/README.md) · [Comparison](analysis/v50-plan/README.md)

**U51 preserves a separate price ceiling when the buyer requires approval.** All three stages follow the tested generator at `83121b8dd4cb982cfdad5e05708ec4851358a1cf`. The installed bytes have SHA-256 `3224a3ab54c54c08ac553bf996f69de682c92d09e103add62d51725c3d36167c`. The source and distribution agree. There are 230 usable bytes below the exclusive 900,000-byte ceiling.

| Stage | Bytes | Effect and rollback |
|---|---:|---|
| v49 | 899,857 | Immutable starting point. Restore these exact bytes for a full rollback. |
| Layout | 899,345 | Remove spaces around 256 augmented assignments. Reverse recorded positions only after the remaining code fits. |
| G | 899,590 | When a recognized payment restriction already exists, omit supported preparation and attribute questions from the list of price terms. Roll back to the layout or generate P alone at 899,524 bytes. |
| G and P | 899,769 | Classify the complete sign-off sentence as an approval requirement during price interpretation. Return to G alone if this interpretation proves unsound. Repeat every gate after a rollback. |

[Request.read_budget](agent.py#L2483) is the only method with a changed syntax tree. The original request must already yield `hold` and the supplied brief must have no scheduled process. That check uses the brief because `read_process` runs later. Both additions are local to the list used to determine the price ceiling. They preserve the original request, goods, price units, minimum across multiple ceilings, payable fees, edit permissions, approval handling and subsequent revision rules. All 1,278 signatures remain the same. The layout stage separately preserves the tokens, syntax tree, compiled logic and exception tables.

## What the tests show

In the [624 prior basket histories](analysis/v50-plan/focused-Codex.json), clean outcomes rise from 504 to 528 while valid orders stay at 240. Unauthorized payments fall from 84 to 60. Unauthorized edits remain at 24 and missed restarts at 24. Twelve histories have both an edit and a payment error. These are scripted configurations with known products. The [full buyer-answer tests](analysis/v50-plan/replies-Codex.json) still have 168 payment errors in 288 histories. [Scheduled approvals](analysis/v50-plan/duty-Codex.json) retain six over-limit charges in 48 histories. The selected scope has no demonstrated end-to-end gain on these public probes.

The [independent verification](analysis/v50-build/README.md) includes different merchandise and buyer instructions. The planned reports are checked by task against the installed bytes. Larger changes were excluded after extra calls or loss of correct decisions. The working change does not alter the previous registration, submit an agent or incur inference charges. Outstanding authorization failures still block a release recommendation.
