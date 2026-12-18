# fork_2 v36 development plan after v35

December 18, 2026 in Berlin · [Study and reproduction](analysis/v36-plan/README.md) · [Decision criteria](analysis/v36-plan/protocol-Codex.md) · [Function and state inventory](analysis/v36-plan/structure-Codex.json) · [Audit](analysis/v36-plan/audit-Codex.json)

**Approve five bounded changes for the next development build. Keep release blocked.** The most consequential remaining failure is loss of independent payment instructions, sometimes before the first buyer contact. A separate diagnostic recovered 220 of 264 prohibited payments in the earlier amount tests. It needs a production design and a full regression run. Those recoveries are excluded from all five-component results below.

The control is the [v35 working build](build-log-agent-v35-Codex.md) at commit `d16f1d28c9d1d0462890857347b73049369218ed`. Its source and distribution are identical at 899,314 bytes, SHA-256 `23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e`. [Frozen v34](freeze-agent-v34-Codex-2026-12-18.md) remains the immutable fallback. No installed source, distribution, freeze, submission or service account changed in this study. All line references are to v35.

## How the failures propagate

| Boundary and evidence | Failure mechanism | Required separation |
|---|---|---|
| [Request.read_budget](agent.py#L2483), [request_scope](agent.py#L3192), [record_spending](agent.py#L2590) | A purchase with a preference, refusal and ceiling can lose the ceiling during the initial whole-sentence match. An unrelated clause can also suppress the veto. A store observation can later imitate a withdrawal. | Keep payment authority, conditional price, ordinary spending ledger and source of each instruction independently verifiable. Q covers only the observation path. |
| [Interview.send](agent.py#L8604), [note_reply](agent.py#L8627), [take_heard](agent.py#L8747) | Message count advances before delivery is checked. One answer can clear both a mandate and a price condition before ownership and question intent are known. A failed delivery can break the next valid restriction. | Count actual work. Accept a change of authority only from a successfully delivered, relevant instruction. Separate event history, ordinary replies and a cancelled order. |
| [offer_choices](agent.py#L7908), [choice_due](agent.py#L7898), [line_items](agent.py#L14095) | The right product can be selected after a reply erased permission constraints. The choice reader and the restoration predicate accept different answers. An optional attribute may have no recorded owner. | Restore the previous mandate, term and verified turn together only on a fresh, exact match with one owner. Never restore a historic grant over a later veto. |
| [run_cart](agent.py#L5017), [set_cart](agent.py#L11507), [Runtime.act](agent.py#L2301), [note_cart](agent.py#L11678) | A prepared operation can outlive a buyer reply. Permission to pay for the held item can open edits and a different purchase. Shared tools can be classified as terminal before edit handling. | Check both dispatch positions, including after a choice. Preserve valid preparation under a payment hold. A blocked payment cannot undo an earlier cart edit. |
| [approval_context](agent.py#L10967), [refusal_stands](agent.py#L10956), [approval_hold](agent.py#L11011), [purchase_hold](agent.py#L13805), [finish](agent.py#L13974) | A stale cancellation blocks a real renewal. Conversely, an observed replacement or changed fee can be paid with old consent. A missing term bypasses the price comparison on both exits. | Bind held-item permission to the observed line, quantity, total, unit, needs, fees and duty triggers. Check refusal, current proof, independent spending, conditional amount and approval again before purchase. |

The [static comparison](analysis/v36-plan/structure-Codex.py) maps 74 methods, callers of 74 targets and 54 fields of interest. The proposed AST changes five methods and one class default, `Request.held_grant = None`. All 1,282 signatures and 2,095 compiled block identities remain. The three new fields are `held_grant` for current-basket permission, `renew_at` for immediate renewal and `block_turn` for a compound stop. Their writers are confined to `note_reply`. The only new direct method call sites are three uses of `approval_context` in that reader and one in `purchase_hold`. No model, network or tool invocation site was added. Existing control flow can still use additional calls on repaired paths.

## Selected implementation sequence

Generate from the exact control using [the five transformations](analysis/v36-plan/sources-Codex.py). Keep their application order for reproducible bytes. The safety checks below apply independently of order.

| Stage | Cumulative bytes | Change | Remove from combined trial | Clean cases lost on removal / 118 |
|---|---:|---|---|---:|
| Layout | 897,475 | Reversible spacing at 688 headers saves 1,839 bytes | Revert to v35 before any behavioral edit | 0 on layout alone |
| Q | 897,671 | Protect the withdrawal check from broken quotations and bounded seller examples | `rsec` | 4 |
| R | 898,174 | Release only a linked single-order cancellation after immediate full renewal on identical observed context | `qsec` | 6 |
| S | 898,954 | Preserve event restrictions across delivery and vetoes, bind held-item grants at edit and payment | `qrec` | 14 |
| E | 899,446 | Recover compound buyer restrictions and one narrowly eligible follow-up | `qrsc` | 4 |
| C | 899,916 | Restore all three restrictions on a verified physical finish selection | `qrse` | 8 |

The [combined trial](analysis/v36-plan/sources-Codex.json) is `qrsec` at SHA-256 `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. It leaves 83 bytes under the strict ceiling of 900,000. The [isolated repository build](analysis/v36-plan/build-Codex.json) reproduced these bytes, with 38 comparisons and maximum unpublished structural and prompt similarities of 0.322002 and 0.786514. The final rerun included fork_5 at repository revision `3042c6294`. Static comparison against 354 archived public sources found zero unexplained functions or paragraphs shared with other team lines. No new logic may be squeezed in by removing a refusal check, product proof, supported tool shape or buyer question. Requalify any source change.

### Interactions that determine acceptance

1. **Q and the raw spending ledger.** [The seller and restart study](analysis/v36-plan/authority-results-Codex.md) found that masking all price text could improve a local score while adding two prohibited orders. Keep raw spending and stock evidence. Constrain only the waiver reader. Preserve genuine subsequent instructions, including a new line after an unclosed quote.
2. **R and S.** [The stock study](analysis/v36-plan/stock-results-Codex.md) isolates the one stale cancellation from permission to write or pay. On the trivet store the control reached 188/240, R alone 196, S alone 232 and both 240. S prevented 44 prohibited payments and 56 prohibited writes. R recovered eight genuine restarts. Never clear a separate cart cancellation, refusal, duty or cap. A generic restart added six prohibited payments. A permanent lock lost 20 trivet and 18 bowl paths.
3. **E and S.** The [compound reader](analysis/v36-plan/entry-results-Codex.md) owns a one-contact follow-up outside order events. S owns event-related restrictions and failed delivery continuity. An unrestricted prefix lost both genuine full-grant paths. Do not combine the two histories into a nonexpiring marker.
4. **C, E and the price reader.** The [finish study](analysis/v36-plan/choice-results-Codex.md) found that restoring the mandate alone corrected eight of 52 failures. The tuple alone corrected 20 and the tuple with turn evidence corrected 44. Restoring all three corrected 52. Accept only the fresh owner's exact displayed physical finish. Treating every exact label as evidence changed 72 ambiguous decisions. Optional owner assignment and reusing a historic answer remain separate problems.
5. **Both payment exits and the cart.** Cover attempted and successful writes, SKU, quantity, fee-inclusive total, buyer contact, recovery calls and final receipt. Protect direct checkout, automatic completion and decline. An unchanged quote check cannot reveal a store mutation that was never observed. Never count that route as verified.

## Results and release decision

| Offline test, with overlapping groups kept separate | v35 | Combined trial | Remaining concern |
|---|---:|---:|---|
| [Focused interaction checks](analysis/v36-plan/interaction-Codex.json) | 79/118 | 115/118 | Three optional-owner cases |
| [Earlier interaction checks](analysis/v36-plan/joint-Codex.json) | 222/246 | 224/246 | 22 nonpasses |
| [New seller text](analysis/v36-plan/relay-joint-Codex.json) | 78/108 | 102/108 | Four payments and two lost waivers |
| [Bowl store](analysis/v36-plan/stock-check-Codex.json) | 78/184 | 180/184 | Two silent substitutions paid and two reapprovals missed |
| [Product choices](analysis/v36-plan/choice-joint-Codex.json) | 552/752 | 704/752 | 48 prohibited purchases, including two prohibited edits |
| [Existing reply and routing checks](analysis/v36-plan/entry-joint-Codex.json) | 219/258 | 231/258 | Optional choices and shared tools |
| [Additional reply checks](analysis/v36-plan/entry-challenge-Codex.json) | 44/81 | 53/81 | 28 nonpasses including further denials |
| [Legacy matrix](analysis/v36-plan/matrix-Codex.json) | 3,177/4,156 | 3,177/4,156 | 979 nonpasses across multiple kinds of test |

The original plus all 32 subsets passed both interaction comparisons without a new fault or altered previously clean public trace. These observations cannot establish zero regression outside the sampled paths. Sixteen corrected vase routes added 16 simulated requests, $0.0048 at the fixture price. The old and additional teapot groups used four and 17 more simulated requests respectively on previously faulty paths. No resource increase on a previously clean route is accepted. [Offline replay](analysis/v36-plan/README.md) showed no new trace divergence or recorded win. Live latency, costs, the 0.55 qualification hurdle and main-race performance remain unmeasured.

## Work after the bounded build, in priority order

1. **Separate price, veto and question purpose.** The [additional causal study](analysis/v36-plan/sequence-results-Codex.md) improved 252 → 472/516 by intervening on mixed requests, approvals and waivers. Four valid explicit waivers regressed before the question was considered. The final diagnostic recovered all four and reached 64/64 on a separate question comparison, with 44 original payment failures left. Design a compact implementation and independent holdout before merging. Require the exact missed and recovered receipts, strict and inclusive limits, unit, fee, multiple owners, later refusal, new amount, failed delivery and quoted examples. No part of this diagnostic is included in `qrsec`.
2. **Protect the actual final item.** Test the last observed cart against a fresh store view and a version-bound purchase where supported. Require explicit permission after a replacement or a changed total. Measure the extra action and reserve cost. Reproduce both invisible substitutions, both missed renewals, six revision failures and 18 remaining pitcher charges. If the interface exposes no reliable change evidence, document that limit and test a safe decline without suppressing unrelated valid purchases.
3. **Resolve question ownership and operation identity.** Preserve displayed values and intervening instructions for optional attributes, earlier replies, unknown finishes and repeated denials. Verify the operation at the caller before changing shared cart, purchase and decline routing. Never infer an edit solely from item and quantity. Test ambiguous calls, refusal and legitimate checkout against identical payloads.
4. **Maintain product and recovery quality.** Preserve prior multi-item orders, ranking, replacement, budget, approval, final review and recovery. Independently validate selection and bounded retries on fresh stores. No prior replay improvement supports a claim of better competitive performance.

At implementation, regenerate the pinned trials, reproduce each individual result, build in isolation and rerun the comparison on the actual distribution. Add fresh shops before considering promotion. Roll back the responsible component and repeat all interactions on any added unauthorized operation, changed clean public trace, altered required contact, lost valid receipt, excess protected work or ungrounded instruction. Keep the release check closed until all remaining authorization faults are resolved and independently verified.
