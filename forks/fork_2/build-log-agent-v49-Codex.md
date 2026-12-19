# fork_2 v49 implementation

December 19, 2026 in Berlin · [Approved plan](update-plan-agent-v49-Codex-2026-12-18.md) · [Verification](analysis/v49-build/README.md) · [Audit](analysis/v49-build/audit-Codex.json)

**U50 is the selected development build for local evaluation.** The [v48 control](agent_v48.py) and the [approved trial records](analysis/v49-plan/sources-Codex.json) are pinned by commit `e5e46d5487e54d36594e44ff90c5e6a80c971a92`. Working, distribution and versioned v48 files agreed at the start. The implementation uses exactly the selected `cyp` text. It has 899,857 bytes with 142 usable bytes left below 900,000. SHA-256 is `97f23527da74332b0e51100edf87129f914c0bfe8fab08ca07ebced640f40dfc`.

| Stage | Bytes | Effect and rollback |
|---|---:|---|
| v48 | 899,352 | Immutable source and prior registration remain available. |
| Layout | 897,720 | Remove 1,632 spaces around 816 assignments. Reversal, token stream, syntax tree, nested bytecode, exception tables and executed lines agree. Columns may move. Revert to v48 on any discrepancy. |
| C | 898,495 | Keep a stronger incoming stop when a supported direct answer postpones payment. Extend explicit failed-contact wording at the same time. Keep a live price condition. Preserve the existing optional exit. Remove both parts together using `yp` on any lost authorized fallback. |
| CY | 899,722 | Recognize a bounded buyer refusal in the primary reply. Check compatible speaker markers and exclude assigned display text. A failure on genuine renewal or conflicting roles calls for `cp`. |
| CYP | 899,857 | Preserve an approval requirement around a preparation instruction or an explicit choice of material, color, size or finish. Recognize direct sign-off. Roll back to `cy` on lost preparation or incorrect payment. |

The only method bodies changed are [Request.request_scope](agent.py#L3201) and [Interview.note_reply](agent.py#L8640). The verification compares 1,278 signatures and the full remaining syntax tree. The changes do not revise the model configuration, prompt text, price arithmetic, product evidence, approval revision, scheduling, final dispatch or cancellation policy. The wider literal-copy rule remains excluded after the [four lost preparations](analysis/v49-plan/expanded-prior-Codex.json).

## Evidence and limits

The installed regression replays the approved comparisons for every subset on the targeted panels. The [27 matched reports](analysis/v49-build/audit-Codex.json) include 3,531 passes retained in 4,156 cases, 1,318 preservation checks, 540 product and 292 checkout controls, the cart and approval probes, and 362 complete archived histories with 252 recorded wins. Eight histories already diverge from their original recordings. The v49 replay creates no new divergence. The [current checks](analysis/v49-build/gates-Codex.json) retain historical misses. The [development builder](analysis/v49-build/development-Codex.json) and [comparison inventory](analysis/v49-build/corpus-Codex.json) are recorded separately.

In the [new store](analysis/v49-build/independent-Codex.json), clean histories move from 312 to 504 out of 624 with the same 240 authorized orders. All 18 public entry histories finish as required. There are still 84 prohibited payments, 24 prohibited cart changes with twelve overlapping payments, and 24 missed restarts on the store panel. Improving the first 924 histories to 900 clean does not establish safety on these other requests. The release check therefore rejects a submission recommendation. No registration change or paid evaluation was made.
