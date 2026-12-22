# Train v122 decision after the v121 evaluation freeze

22 December 2026 in Berlin · [Frozen control](freeze-agent-v121-Codex-2026-12-22.md) · [Failure analysis and dependency paths](analysis/v122-plan/review-Codex.md) · [Per-case effects](analysis/v122-plan/effects-Codex.tsv) · [Experiment table](analysis/v122-plan/experiments-Codex.tsv) · [Verification](analysis/v122-plan/README-Codex.md)

## Decision

Use `limit → combined` as the v122 implementation reference. The three behavior changes are mandatory-property recovery in a partly useful brief, an evidence check before an explicit cart addition, and retention of an existing ceiling on one additional compound approval. Keep the last change independently reversible. The proposal is uninstalled. Train v121 remains the working and frozen version. No submission or paid evaluation is part of this decision.

| Source | Bytes | SHA-256 |
|---|---:|---|
| v121 at `777c1d89b3b1dd161fe5d28994da492666af1ad9` | 899,975 | `091ab1a6429f1547193fc89ce71410ae1324acb3e44bee43b8fde90cef96a4fd` |
| [Reproducible v122 reference](analysis/v122-plan/decision-Codex.json) | 899,974 | `26f6990315c1551e40eea21318cd9c6626b5d811db8e6956074b8ed0d8b33ef3` |

## Change order, dependencies and rollback

1. **Recover space first.** [Five common computations](analysis/v122-plan/trials-Codex.py) save 431 bytes. `Item.active` preserves order and repeats. `Request.live_set` recomputes membership after a change. `CatalogRows.seen_ids` retains observation order. `stored_rows` retrieves the marked read on every use. `Runtime.clean_request` applies only the existing normalized form, with the original punctuation trimming. Do not apply it to copied text or raw matching. [Two more extractions](analysis/v122-plan/bounded-Codex.py) bring total savings to 646 bytes. `SearchStore.stated_wanted(item,both=True)` supplies the unfiltered and filtered lists to `opening_queries`. Existing callers get the filtered list. `Ending.default_end` reevaluates the current role and arguments. These helpers introduce no shared cache or persistent field. Reverse the edits and require identical source and syntax. Block dependent additions if factoring alone changes any observation, request, duty or receipt.
2. **Restore omitted literal requirements.** In [Request.read_items](agent_v121.py#L2857), retain the single named item, missing hard list, complete request match, exclusion words and lookup guard. Allow recovery when a wish exists. Keep that wish, the subsequent merge and the ordinary preference rules. Leave the existing recognized numeric grammar intact. Do not promote generic preferences. The model may suggest a property. A matching original span supplies the restored hard condition. Revert this branch if an optional, excluded, multi-owner or superseded value becomes mandatory or a valid purchase is lost.
3. **Block only a demonstrated contradiction before dispatch.** In [Runtime.act](agent_v121.py#L2172), after the existing pause, uncertain write, opening and choice checks, require a single requested item and a tool used exclusively as a cart role. Find the supplied `add` argument through a two-way add/remove enum using `_movement`. Inspect the positive identifiers from `cart_moves`. Require a nonempty `observed_attrs` map equal to `_g(record(i))`, the exact property key present in that map, and an active single-word property and value found literally in the request. Veto only the existing `review_requirement` result `CONFIRMED`, which denotes an objection. Set `edit_hold=CART_VETO` and return before `env.call`. Do not record a write, fabricate a read, set a customer cancellation or skip any normal checkout gate. Preserve set quantities, unknown movement, reductions, removals, sparse evidence, shared roles and multiple requests for separate proof. Revert this rule if any valid action is blocked, owner evidence conflicts or a new inappropriate action occurs.
4. **Preserve the monetary constraint independently.** [The reply change](analysis/v122-plan/authority-Codex.py) extends the existing eligible, priced, empty-current-term branch in [Interview.apply_instruction](agent_v121.py#L8101) to the normalized form “I approve. Please pay now.” Keep the preceding amount and strictness. This branch neither creates permission nor changes a more recent term. Preserve explicit waiver, cancellation, copied phrases, delivery failure, merchant messages and separate approval duties. Roll back only this extension if a real new limit or authorized waiver is overwritten. On its own it occupies 899,997 bytes. The fully factored combination leaves 25 bytes below the strict ceiling.
5. **Validate the actual build again.** Reconcile each compiled scope, field, nested key, caller and variable against the numbered control and the `limit/relations-combined` graph. Repeat the per-store, mixed, reversed, adverse, full-entry, simulated budget, interrupted, historical, chronology, dialogue, property, numeric and originality checks. Require working, distribution and versioned copies to match. Reject unexplained endpoint changes, lost correct outcomes, new unauthorized actions, additional contacts, unfinished visits or resource breaches. If the combination fails, retain frozen v121 and retest any smaller subset before adopting it.

## Measured acceptance criteria

These are floors for the identical local inputs. An improvement on one panel cannot compensate for a new failure on another. Approval, product, amount and chronological errors overlap.

| Local test | v121 correct | Trial correct | What still fails in the trial |
|---|---:|---:|---|
| Eleven interleaved stores and each isolated store | 3,880/3,880 | 3,880/3,880 | Require identical observations and no carryover |
| Workshop transitions after reapproval | 192/192 | 192/192 | Same-ID changes and delayed updates remain unproven |
| Whole entry with explicit approval duties | 128/128 | 128/128 | Preserve contacts and completion |
| Whole entry with product conditions | 52/104 | 78/104 | 26 unsuitable edits |
| Conditions, fees and approval | 316/464 | 384/464 | 68 edits and 32 payments, including 20 with both |
| Different appliance and seller | 200/384 | 286/384 | 90 edits and 42 payments, including 34 with both |
| Stop, restart and material | 136/384 | 220/384 | 84 edits and 80 omissions |
| Missing property and unrelated wish | 80/288 | 152/288 | 72 edits and 64 omissions |
| Independently crossed properties, detail, operation and ending | 256/384 | 288/384 | 96 edits, 32 also paid |
| Quantity direction, revisions and seller namespaces | 55/70 | 57/70 | 13 unsafe actions |
| Valid alternative after repeated suggestions | 26/104 | 104/104 | Require 56 valid payments and no early abandonment |
| Price and permission after changes | 360/432 | 364/432 | 68 missed purchases |
| New compound replies and counterexamples | 72/108 | 76/108 | 32 improper payments |

The 232 whole-entry tasks also ran at two simulated tariffs. With ordinary accounting, 26 cases recovered, contacts fell from 248 to 232 and total calls from 2,016 to 2,010. Eight recovered cases individually required up to five extra requests. Keep that tradeoff restricted to those cases, at most $0.00075 extra per such simulation, no extra requests on previously valid outcomes and no total increase on that panel. At the higher tariff preserve at least 172/232 and the existing call and cost limits. Model output in these tests is scripted. Live performance, latency and ranking remain unknown.

## Work that must stay separate

| Priority and issue | Next experiment, risk and exclusion rule |
|---|---|
| P0. Question, hold, waiver and compound intent | Classify speaker, delivery, quotation, question, negation, stop, wait and grant at clause level. Apply the last applicable instruction to the right action. Keep the price independently until a qualified amendment. Test both clause orders, the 32 residual wording payments, the four repaired cases and the [188 permission and price witnesses](analysis/v121-plan/remaining-Codex.tsv). Reject generic assent after a stop and any new charge. |
| P0. Set quantity, stale data and authorization | Prove the old quantity from the current seller view before computing a positive difference. Resolve patches, explicit withdrawals, namespace conflicts, variants and out-of-band changes before checking the product. Bind approval to the verified line revision. Test reductions from three to one, already empty carts, partial writes and same-size substitutions. The broad objection lost ten valid actions. The read-first variant lost eleven. Keep both out. |
| P0. Missing purchases after legitimate restart | Reconcile the current item, quantity, outstanding approval duties, changed fee, original refusal and fresh grant before narrowing the structured-request exclusion. Cross all 80 restart misses with correct, wrong and unavailable items. No unconditional clearing of `cancelled_order` or `refused_baskets`. Separate this trial from purchase wording changes. |
| P1. Repeat cost and clarification | Key attempts by buyer purpose, owner, fact revision and candidate. Reuse an answer only while all four agree. A changed offer must still be considered. A two-proposal cutoff lost 28 valid purchases. Require fewer repeated requests without losing the 104 recovery controls, consuming the last required question or changing delivery accounting. |
| P1. Money, units, packs and owners | Test exact cents, fee inclusion and conflicting quotes independently of physical dimensions. Keep case and conversion direction for bits and bytes. Restore distinct source spans before merging quantities or linking accessories. Require independent gains on the 1,193/1,200 price, 7/8 quote, 16/24 unit, 3/8 link, 5/9 count and 4/6 merge baselines. Revert a disputed proof or owner remap independently. |
| P1. Seller reconciliation and terminal truth | Compare proposed versus dispatched effects, pending writes, refreshed quotes and receipts before another action. Recheck duplicate and delayed replies under a shrinking step and spend allowance. Inspect the 24 unfinished chronology cases and 1,664 misleading dialogue endings. A clean final cart can conceal an earlier unauthorized write. |

The full [review](analysis/v122-plan/review-Codex.md) names the producers, consumers and rollback boundaries. The [evidence guide](analysis/v122-plan/README-Codex.md) identifies uncovered combinations. The trial does not establish support for arbitrary languages, nested cart replacement, unannounced seller mutations or every future tool schema.
