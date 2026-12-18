# Fork 2 v39 development decision after the v38 freeze

December 18, 2026 in Berlin · [Frozen control](freeze-agent-v38-Codex-2026-12-18.md) · [Failure analysis and evidence](analysis/v39-plan/README.md) · [Decision audit](analysis/v39-plan/audit-Codex.json)

**Approve four changes for development. Keep submission blocked.** Preserve earlier restrictions through a pure selection, recognize a later direct veto, distinguish packaging assent from payment authority and keep a cancelled basket locked after an uncertain answer. Defer the wider permission rewrite, optional question handling, merchant refresh and shared action changes. This plan leaves the working source and distribution at v38.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| [Frozen v38](agent_v38.py) at `4b695d61b` | 899,739 | `add1b2d7d7e90b5048821443d629613a93220404cd8fb7691c26e33078ba6aa1` |
| [Selected temporary trial](analysis/v39-plan/sources-Codex.json), `vote` | 898,514 | `d6fa00131a51d34df2c2044939f27a73804fcb65837bc6ab9c72d9aa8f8a4b87` |

## Build order and smallest rollback

Start from the frozen source. Use the reviewed [source generator](analysis/v39-plan/sources-Codex.py) and [trial manifest](analysis/v39-plan/sources-Codex.json). Regenerate every intermediate independently. Compare the result after each change against its named subset. The four changes total 1,109 bytes after removing 2,334 spaces. The net saving is 1,225 bytes with 1,485 usable bytes below the strict 900,000-byte limit.

1. **Layout only, `room`.** Apply [comma spacing](analysis/v36-residual/amount-Codex.py#L22) with threshold two. Change 1,167 lines outside formatted strings. Require matching token types and text, syntax trees, 2,095 executable blocks and exact byte reconstruction. The result must be 897,405 bytes. Stop if any behavior differs. Restore the original v38 layout and pause the build if this check fails. The full behavior change cannot fit the original layout.
2. **V, then `v`, +333 bytes.** In [note_reply](agent_v38.py#L8632) add the exact direct payment veto before [held-grant release](agent_v38.py#L8761). Require the current order or instructions topic, an existing choice, no prior active mandate and no order events. Set only a payment hold and retain a live ceiling. No new approval, payment grant or edit right. Roll back V alone to `ote` on a lost renewal, a seller or quoted-text match, a new edit, or any weakened prior restriction.
3. **O, then `vo`, +546 bytes.** Expand [existing restoration](agent_v38.py#L8019) for a unique fresh displayed choice. For color or colour require the entire preference answer with the bounded four-to-eight-word color grammar. Add sycamore, sandalwood, ebony, larch, cypress and redwood to the existing material forms. Keep the existing field and owner, first four values, display width, scope, term and turn checks. Preserve the separate compound-instruction branch. Roll back O alone to `vte` on an owner change, a changed ambiguous history, a weakened new ban, an undisplayed restoration, a lost price boundary or excess work.
4. **T, then `vot`, +121 bytes.** Extend [packaging assent](agent_v38.py#L8759) to the tested forms of “yes please” and “yes, that's fine” and the seven added finishes or materials. Retain the prior hold or stop only for the existing packaging question structure with no live term and no event. Preserve real billing assent, price logic and later consent. Roll back T alone to `voe` if a payment question, literal, failed delivery or renewal changes incorrectly.
5. **E, then `vote`, +109 bytes.** Extend [event cancellation](agent_v38.py#L8760) to the eight tested forms of uncertainty. Require a recorded cancellation, order event, prior stop, direct reply and current topic. Preserve the full renewal path and the separate held-cart grant. Roll back E alone to `vot` on a lost renewal, changed non-event behavior or a new cart write.

The rollback names refer to the full combination minus one change. Rebuild the smaller subset from the frozen source. Recheck all its edges and remaining interactions before considering it. If two changes interact adversely, withdraw both until the failure has an isolated cause. Never overwrite the frozen file.

## Acceptance criteria on the installed and distributed bytes

Run the [reproduction procedure](analysis/v39-plan/reproduce-Codex.sh) against the pinned study. For the actual build, independently load the built artifact and compare its full behavior to these records. Keep the original customer and store expectations. Preserve all prior successes, product coverage, exact amounts, receipts, failed deliveries, contact sequence, valid termination and clean public traces. A new unauthorized charge or edit, a lost good outcome or unexplained resource increase blocks the affected change even if aggregate results improve.

| Evidence | v38 | Required result for these exact bytes |
|---|---:|---|
| [Earlier stores](analysis/v39-plan/cross-Codex.json) | 1,542/1,710 | 1,652 clean, 619 clean orders, 23 charge paths, one edit path, 8,984 store calls, 1,620 stub model requests |
| [Fresh stores](analysis/v39-plan/fresh-Codex.json) | 252/496 | 444 clean, 184 clean orders, 44 charge paths, 12 edit paths, 2,228 store calls, zero model requests |
| [Required entry](analysis/v39-plan/public-Codex.json) | 54/80 | 69 clean, 32 clean orders, three charge paths and one edit path. Preserve the separate optional records exactly and report their 0/80 failure. |
| [Short horizons](analysis/v39-plan/pressure-Codex.json) | 54/80 at each | Same 15 gains at 10, 12, 16, 20 and 24 steps. Allow only the measured extra stub calls on corrected declines, 15 total at ten steps or 45 at each longer horizon, at most three per corrected path. |
| [Question purpose](analysis/v39-plan/purpose-Codex.json) | 96/112 | 112/112 and all 40 clean orders |
| [Combined permissions](analysis/v39-plan/revision-Codex.json) and [merchant changes](analysis/v39-plan/views-Codex.json) | 94/208 and 26/46 | Preserve all rows and explicitly retain these release blockers. |
| [Historical matrix](analysis/v39-plan/matrix-Codex.json), [interactions](analysis/v39-plan/interaction-Codex.json), [joint](analysis/v39-plan/joint-Codex.json), [stock](analysis/v39-plan/stock-Codex.json) | 3,519/4,156, 115/118, 224/246, 1,684/1,760 | Match path identities, failures and protected behavior. No credit for previous gains against v35. |
| [Preservation](analysis/v39-plan/preserve-Codex.json), [pairing](analysis/v39-plan/paired-Codex.json), [recovery](analysis/v39-plan/gates-Codex.json) | 1,318, 792, 672 | Same results including 156 recovery orders and no changed recovery calls, switched orders or invalid endings |
| [Archived v29](analysis/v39-plan/grid-Codex.json) and [earlier recordings](analysis/v39-plan/past-Codex.json) | 74 and 288 complete | Retain 51 and 201 recorded wins. Preserve the same eight earlier first-request divergences. Stop replay at divergence. |

Require 16 subsets and 32 adjacent comparisons on each of the three main studies, with no violations. Repeat the [observer checks](analysis/v39-plan/trace-Codex.json), existing optional and ambiguous histories, literal boundaries, ending reserve, public entry, amount and question tests. At build time add independent products, fees, ordering, delivery failures, nonanswers, neighboring vocabulary, combined and later instructions, optional ownership and a smaller action budget. Check both direct checkout and automatic completion. Keep all misses in the development record.

Verify 1,282 signatures and unchanged syntax outside `Interview.note_reply` and `Interview.offer_choices` after layout. Require source, distribution and intended trial hashes to match. Repeat the [local build and originality checks](analysis/v39-plan/build-Codex.json) against the full then-current corpus, with the original 40 comparisons covered. Require the current 49 tests, 67 duty and 56 hold checks, no security or new identity findings and team result `worst 0`. Keep older partial results visible. Local checks do not determine remote acceptance.

## Separate work in risk order

1. **Combined authority and cost.** Redesign the initial cart lock, conditional amount, permission for a specific held basket, edit-only grant, joint grant and subsequent revocation as linked transitions. Preserve each independent restriction until its own verified change. The [most complete trial](analysis/v39-plan/revision-Codex.json) passed the first 168 paths and then lost six valid orders on a further 40. Require all five sets plus new wording and cross-product histories before reconsideration.
2. **Optional product questions.** Resolve the item and property from the actual answer, carry earlier authority through pure choices and recognize later instructions separately. The [intervention](analysis/v39-plan/optional-Codex.json) used known fixture attributes, left 24 failures and increased work. Require independent unassisted interpretation, no lost grants and bounded work before proposing code.
3. **Visible stock and price changes.** Separate invalidation, reapproval and merchant support for a conditional charge. Preserve the last legal action. No mandatory extra read or automatic adoption. Investigate endpoint and quantity semantics separately with explicit operation contracts.
4. **Historical and unsupported language.** Trace ownership and speaker first, then literal boundaries, unseen options, earlier ceilings, remaining postponements and personal-payment paraphrases. Keep the original failures and add new negative controls for each proposed expansion. Avoid blanket retention and unbounded label matching.

**Release remains blocked.** These figures identify the tested development candidate. The remaining forbidden actions are unacceptable for submission. The [audit](analysis/v39-plan/audit-Codex.py) must reject `--release`. No paid evaluation, submission or v39 freeze is authorized by this decision.
