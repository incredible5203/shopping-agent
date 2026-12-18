# Fork 2 v35 development build

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v35-Codex-2026-12-18.md) · [Verification](analysis/v35-build/README.md) · [Audit](analysis/v35-build/audit-Codex.json)

**The v35 working pair is ready for further evaluation. Unauthorized payments and edits still prevent submission.** The immutable evaluation version remains [v34](freeze-agent-v34-Codex-2026-12-18.md). This build did not freeze a version, run paid inference, register or submit an agent.

## Changes and provenance

At `a0eddfd3a` both working files matched the 899,816-byte v34 control. The [approved generator](analysis/v35-plan/sources-Codex.py) reproduced all 33 sources. The [working file](agent.py) and [repository distribution](dist/agent.py) now both contain 899,314 UTF-8 bytes with SHA-256 `23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e`. The strict limit leaves 685 usable bytes. Header whitespace saved 2,260 bytes, five behavior changes added 1,758 and the net reduction was 502. All 1,282 signatures survived. The [structure check](analysis/v35-plan/structure-Codex.json) compared the layout with v34 across 2,095 compiled blocks and isolated the subsequent behavior changes to four methods.

1. [Request.record_spending](agent.py#L2590) ignores balanced quoted spans when testing whether a non-buyer observation releases an existing checkout condition. The original observation still reaches the spending ledger.
2. [Interview.note_reply](agent.py#L8717) restores the previous amount and strictness on supported buyer restrictions, short preferences and payment grants after an order event when a replacement is absent.
3. [The same reader](agent.py#L8663) uses the last matching contact number to recognize consecutive restrictions, cancellation, delay and edit-only permission after a partial grant. The marker cannot authorize a purchase.
4. [The compound answer reader](agent.py#L8718) distinguishes the buyer paying personally from a ban on both payment and changes. [Runtime.act](agent.py#L2320) checks the updated stop after a nested selection and before the pending edit reaches the shop.
5. [Interview.offer_choices](agent.py#L8014) also restores prior restrictions on verified short surface finishes. Exact displayed values, ownership, explicit commands and earlier limits still matter.

The [repository build](analysis/v35-build/build-Codex.json) passed 36 comparisons. Peak unpublished structural and prompt similarities were 0.322393 and 0.708569. The isolated report differed only in its artifact path. The [additional checks](analysis/v35-plan/gates-Codex.json) matched the plan, including 672 recovery cases with no invalid or unfinished result and a team comparison of `worst 0`. Historical weaknesses in the older controls remain recorded.

## Effect and limitations

All 46 retained JSON reports reproduced exactly. The 49-group comparison preserved 3,177 of 4,156, and 792 paired checks stayed identical. The v29 replay completed 74 of 74 with 51 recorded wins. In v24 through v27, 288 of 296 completed with 201 recorded wins. The same eight histories diverged in v24 and v25. Their unseen continuations remain ungraded.

The four [additional shops](analysis/v35-build/README.md) improved individually with no changed prior clean public trace. In particular, 16 compass cases required both the observation change and later condition restoration. A broad hold would lose real releases. A cart snapshot could cause a different limit violation. Neither alternative entered the build. In the teapot shop the fixes cost 18 additional scripted model calls on corrected paths, or $0.00684 at the fixture rate. The plan's short-episode tests also show extra work. No live cost or score was measured.

The most serious remaining failures include buying a different item under payment-only authorization, accepting a waiver inside an unclosed quotation, losing restrictions on unsupported product descriptions and missing a renewed order after cancellation. Independent stores still observed prohibited checkout and cart writes. The release check rejects this version. Neither qualification at 0.55 nor main-race performance has been established.
