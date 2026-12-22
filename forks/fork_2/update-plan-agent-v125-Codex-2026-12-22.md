# Train v125 decision following the v124 freeze

22 December 2026 in Berlin · [Frozen control](freeze-agent-v124-Codex-2026-12-22.md) · [Failure and dependency review](analysis/v125-plan/review-Codex.md) · [Reproduction](analysis/v125-plan/README-Codex.md) · [Decision record](analysis/v125-plan/decision-Codex.json)

## Scope and implementation order

Select `final/combined` for the next implementation. Keep the approved replacement, the customer's authority to pay and the applicable financial condition distinct. Correct one narrowly measured monetary comparison in a separate step. The working and distribution files remain v124. This decision authorizes an engineering scope for the next version. The experiments use disposable programs and local fixtures.

| Input | Bytes | SHA-256 |
|---|---:|---|
| v124 at `fa4a58965a329458a4f007ad4ea1dd8cb3101d75` | 899,992 | `4adb786399735c7315838b9a1d3993125616cfe63e35d89f9c18682d5952b0a4` |
| Factoring control | 898,984 | `bef39bcdfb4b502ac022f4db5daede82a5742037d3f232842a20c8ae3445216d` |
| Selected reference | 899,989 | `b4ff9c7e3417fbc7cc66d1013094260904c4f965b5474e4798ae9e003c41953d` |

1. **Recover 1,008 bytes before changing decisions.** Use the [reversible extraction](analysis/v125-plan/trials-Codex.py). `Runtime.dept` delegates to `category_key` at 67 sites, `one` tests the current item count at 27, `form` delegates to `value_template` at 25 and `slots` to `item_numbers` at 31. Evaluate the original expression on each invocation. Preserve empty inputs, caller grouping, exceptions, runtime dispatch and the original evaluation order. Reverse expansion must reproduce v124 byte for byte. Verify the [field paths](analysis/v125-plan/dependencies-Codex.tsv), [bindings](analysis/v125-plan/bindings-Codex.tsv.xz) and every factoring control first.
2. **Restore the applicable condition.** In `Interview.apply_instruction` immediately before the existing swap marker write, require the existing eligible direct buyer response, a live pending decision from the prior turn, matching replacement and current cart revisions, and the previous nonempty condition. Check explicit waiver and withdrawal before restoring anything. If the response already supplied a valid replacement term, retain it. Otherwise preserve the previous term. Never infer payment authority from the existence of this tuple. Preserve scheduled instructions, cancellations, lost messages, literal copy, seller responses and distinct quote rules.
3. **Carry an unresolved decision forward.** Under the same guard, distinguish postponement, refusal, questions, reported speech and limited approval of a property. Update `delivery_turn` only when the old pending decision still applies. Respect an unambiguous later personal decision after a quotation or a previous wait. Leave the existing conditional-total branch, mandate checks, refusal checks, fee evidence and final seller gate in force. An apparent positive match only skips the additional hold. It creates no authority. The model may suggest spans for actor, text, target, time and condition. The code checks delivery, question type, provenance, scope, revision and proof. This change adds no model call.
4. **Fix equality at strict cent boundaries independently.** At `Request.spending_hold` preserve unknown, ambiguous, per-item and aggregate handling. For an original USD amount and a required cent unit, recognize equality only for a nonnegative integral cap through 999,999,999 and `value == cap / 100`. Use the original cap in that case, then apply the existing strict or inclusive decision. All other conversions continue through `convert_money`. Keep the tolerance, receipt, fee and physical measurement policies unchanged. [The independent oracle](analysis/v125-plan/money-Codex.py) uses the decimal input text, including distinct amounts extremely close to the threshold.
5. **Rebuild the exact [selected reference](analysis/v125-plan/decision-source-Codex.py).** First compare the separate permission, terms and money arms. Then repeat the combined effects, sender, scope, resource, revision, receipt and historical checks below. Ten bytes remain below the exclusive size ceiling. A changed reference needs fresh validation. Recreate the static indexes, trace the actual build, check hashes and independently run the common gate before freezing. No source or trace may depend on fixture identities, price examples or competition labels.

## Coverage and measured tradeoffs

Each line counts local cases. Several panels reuse a starting transaction with different replies or prices. Do not combine them into a race score. The [experiment table](analysis/v125-plan/experiments-Codex.tsv) includes discarded variants. [Per-case differences](analysis/v125-plan/effects-Codex.tsv) distinguish stopped payments, new misses, cost and action changes.

| Replacement panel | v124 | Term alone | Hold alone | Joint including exact price |
|---|---:|---:|---:|---:|
| Additional approval, authority and refusal forms | 164/288 | 216 | 272 | 288/288 |
| Alternative approval and limitation language | 148/288 | 216 | 256 | 288/288 |
| Message loss, seller, buyer, renewed answers and stricter conditions | 92/144 | 120 | 140 | 144/144 |
| Prior positive, negative, quotation, waiver and reversal controls | 384/384 | 384 | 384 | 384/384 |
| Other targets, questions and personal authorization | 204/384 | 296 | 336 | 384/384 |
| Additional transaction verbs, speakers and deferrals | 128/288 | 208 | 248 | 288/288 |
| Further paraphrases, reported speech and decisions | 92/240 | 168 | 200 | 240/240 |

The sequence of experiments is material. Holding every reply stopped all 124 improper charges in the first panel but lost 64 valid orders. A fixed list of grants lost 192 of 3,880 mixed visits. Broad adverse wording lost 48, and an action-word test lost 176. A sentence test lost eight after closing quotes. Recognizing the quoted boundary preserved mixed visits, but the next 240 cases exposed 40 new misses in expressions such as “I have decided. Go ahead.” Narrowing the opening clauses exposed eight remaining improper charges for size-only approval because two alternatives were accidentally joined in the trial. The final separate alternatives recovered these cases. Later panels informed revisions and therefore no longer constitute an untouched holdout.

| Required control | Acceptance on the tested fixtures |
|---|---|
| Source, mixed and isolated worlds | Exact selected hash. Preserve 3,880/3,880 in each ordering across eleven seller groups. Reconcile all 520 differing snapshots against the older mixed reference, including 956 guard and 924 ceiling changes. Require exact agreement on accepted edits, cart, payment, receipt, contacts, actions and cost. |
| Direct entry and formal duties | Keep 192/192, 384/384, 480/480, 256/256 and 96/96. Include zero allowance, one required question, prior procedure, direct and finish routes, sparse and full descriptions, delta and absolute operations. |
| Money and cart operations | 1,249 to 1,256 of 1,288 helper boundaries, 210 to 215 of 240 decimal cases and 64/64 movement checks. The broad tolerance alternative lost 23 genuine near-boundary cases. |
| Simulated tariffs | Keep 320/384 at 2,112 calls, 192 contacts and $2.1792, and 224/240 at 1,488 calls, 160 contacts and $1.7752. Preserve direct, normal and expensive 232-visit controls at 206, 206 and 172. |
| Known imperfections | Preserve each correct case and prohibit a new error category on a previously failing case. Compare every trace, including 488 timing, 112 later, 192 transition and 104 retry controls. Keep the incomplete 432 and 384 reply, 464 condition, 384 appliance, 384 crossed, 384 restart, 288 omission and 70 merchant panels visible. |
| History | Reconcile all seven historical series with the v124 record, including metadata changes and the complete 3,080-visit revision expansion. Of 160 visits with changed internal states, 496 guard changes, 452 restorations of the starting ceiling and 28 empty-to-hold mandate changes occurred. The last group occurs in cancellation continuations. Compare accepted actions, attempts, terminal results, receipt, steps and model use separately. |

Reject any new unintended charge or edit, newly lost correct result, changed ownership, extra question, additional seller action, increased modeled spending or newly unaccounted state transition. Preserve the v124 archive as rollback. Correct a faulty component in isolation and repeat combined checks before adoption.

## Subsequent work and separation criteria

| Priority and owner | Implementation boundary | Required experiment before inclusion |
|---|---|---|
| 1. Cart operation and permission | Resolve operation, target, old quantity and requested quantity before sending. Prove an increase has authority and current matching evidence. Keep in-basket edits separate from payment. | Reconcile zero, absent and stale baselines, coupled quantity and operation fields, absolute decreases, resets, bundles and unrelated lines. A blanket veto loses four of 70. Empty-only evidence gains two while leaving other schemas unresolved. |
| 2. Product identity and changed evidence | Own each property by seller, item, variant, path, source and revision. Invalidate display, search, fit, eligibility and approval consistently on mutation. Isolate spelling state by episode. | Compare document replacement, partial update, tombstone, repeated ID, changed variant, conflicting price and inventory. Test cold and warm caches, page order, single and linked purchases, mixed shops and both exit paths. |
| 3. Completion after cancellation | Retain unresolved obligations across restart and require current evidence for every selected line. Keep cart preparation distinct from payment. | Broad renewal adds 40 and 32 payment errors. The tested single-item proof gains 40 and 32 without those errors. Require conflict, missing detail, unknown alias, quantity, linked item, fee and stale-revision counterexamples before generalizing. |
| 4. Request decomposition and dimensions | Preserve explicit count, units per pack, distinct item spans, link targets and condition owner. Reconcile local and model readings before merging. Track dimensions, scales and case per quantity. | Reverse item and key order, remove a unit, insert a seller shipping property, vary the package basis and distinguish incompatible quantities, including MB versus Mb. Recheck all 32 remaining helper failures and the 25 decimal discrepancies separately. |
| 5. Questions, resources and terminal truth | Track the unresolved fact and its proof revision before repeating a question. Estimate the next mandatory read, decision and terminal action. Require line-level receipt coverage. | Compare paraphrase, correction, new price, expensive inference, lost delivery, partial receipt and delayed settlement. A global retry cut lost 28/104. Measure misses and prohibited operations separately from model usage. |

The retained replacement rule is still lexical and local to an established pending decision with a prior price condition. The cart revision can be a sentinel before the first write. Unfamiliar speakers, embedded clauses and multiple simultaneous replacements still need independent validation. No evidence here establishes a production win rate or a general solution to authorization.
