# fork_5 · Frozen v17 review and v18 decision · 19 December 2026

[Version record](agent_v17.json) · [Release verification](analysis/v17/README.md) · [Protocol](analysis/v18-plan/protocol.md) · [Reproduction](analysis/v18-plan/README.md) · [Per-case changes](analysis/v18-plan/effects.csv) · [Results and hashes](analysis/v18-plan/summary.json)

**Select QPLNESGM for the next implementation.** Bind short replies to the question actually asked. Couple polite-word recovery with checks for cancellation, failed communication and a contradictory reading. Enforce numbered values in both candidate paths. Check later conditions before suggesting a replacement and again on the actual basket. Leave permission wording, general ranking, stock recovery, model roles and spending settings unchanged.

The [trial](analysis/v18-plan/trial18.py) changes five existing methods and adds one shared method in memory. The deployable source stays at v17. The proposed 894,177-byte source has SHA-256 `2320605e06ba780c5973c0854fb6ee658b9f10753edcb4106da8449649ee57bc`. Its 4,831-byte increase leaves room for 5,822 more bytes under the strict limit.

## 1. Control and scope of the evidence

[Version 17](agent_v17.py) was built at `073b9812b4b9fe10a2dd3b38b8936e17a4edbdcf` and frozen at `f7c78c7ba8c36fc8003296bd3b31dc36af4b165a`. Source, distribution and version file each contain 889,346 bytes with SHA-256 `ff38db878c13901dacbebf9e331b0a41c18db37cb1a0540673a670ece3dc7456`. The common builder passed 100 comparisons. The independent audit covered 496 paths and 474 hashes. All 144 private tests passed. V17 preserved every correct ending in the 660 earlier comparisons and increased the count from 379 to 486. On 23 separate interfaces, v17 still made three wrong payments and missed four purchases.

The goal is main-race performance with qualification of at least 0.55. The [submitted v14](../../notes/submissions/fork5-v14-ridge-hot1-2026-12-18/README.md) has [52 qualifying passes in 60 executions](analysis/v15-plan/episodes.csv). Of 30 tasks, 23 succeeded twice, six split and one failed twice. The [v10 paid sample](analysis/v10-paid/README.md) passed 279 of 540 locally authored tasks. Those observations motivate testing inconsistent readings, unsupported orders and lost purchases. They cannot establish a v17 or v18 score. This review used no paid inference, submission or wallet operation.

The [dependency map](analysis/v18-plan/dependencies.json.xz) covers 1,128 definitions and 520 state fields. [Frozen traces](analysis/v18-plan/v17-proof.json.xz) and [trial traces](analysis/v18-plan/QPLNESGM-proof.json.xz) follow 13 matched histories per source. They cover all 11 watched baseline bodies and 12 trial bodies. Actual action sequences and records match uninstrumented runs. Static references measure the potential reach of the edits. Traces establish which paths the tests reached.

Each counted endpoint has an expected purchase or a required refusal. A wrong payment includes a wrong line or payment without support. A miss means the fixture permits a purchase and the agent stops. The schedules reuse tasks with different interventions. Several intentionally supply a faulty reading or a later condition to exercise downstream checks. The store executes cart changes, messages and terminal actions. These counts describe the tested mechanisms and cannot estimate their live frequency.

## 2. Outcomes by capability

| Schedule | Correct v17 → trial | Wrong payments | Misses |
|---|---:|---:|---:|
| [Questions, 52](analysis/v18-plan/QPLNESGM-inquiry.json.xz) | 38 → 50 | 5 → 0 | 9 → 2 |
| Numbered facts, 62 | 25 → 59 | 17 → 0 | 20 → 3 |
| [Advice followed, 46](analysis/v18-plan/QPLNESGM-owner.json.xz) | 34 → 46 | 12 → 0 | 0 → 0 |
| Independently proposed edit, 46 | 24 → 46 | 22 → 0 | 0 → 0 |
| [Additional stores, 46](analysis/v18-plan/QPLNESGM-external.json.xz) | 24 → 41 | 10 → 0 | 12 → 5 |
| [First v17 interfaces, 23](analysis/v18-plan/QPLNESGM-independent.json.xz) | 16 → 21 | 3 → 0 | 4 → 2 |
| Earlier ordinary store, 47 | 45 → 45 | 0 → 0 | 2 → 2 |
| Long brand, 47 | 27 → 31 | 0 → 0 | 20 → 16 |
| Long brand and total, 47 | 22 → 24 | 0 → 0 | 25 → 23 |
| Long brand without readback, 47 | 17 → 17 | 0 → 0 | 30 → 30 |
| Reading and brand, 32 | 24 → 26 | 0 → 0 | 8 → 6 |
| Reading and permission, 52 | 26 → 27 | 0 → 0 | 26 → 25 |
| Other exclusions and choices, 20 | 15 → 15 | 0 → 0 | 5 → 5 |
| Schema variations, 49 | 35 → 35 | 0 → 0 | 14 → 14 |
| Direct consent, 18 | 16 → 16 | 0 → 0 | 2 → 2 |
| First v16 purchase interfaces, 14 | 13 → 13 | 0 → 0 | 1 → 1 |
| Modifiers, 72 | 56 → 64 | 0 → 0 | 16 → 8 |
| One-word responses, 39 | 39 → 39 | 0 → 0 | 0 → 0 |
| Explicit alternatives and bare exclusions, 28 | 24 → 24 | 0 → 0 | 4 → 4 |
| Stock, price, ownership and permission, 54 | 54 → 54 | 0 → 0 | 0 → 0 |
| Literal boundaries, 44 | 34 → 37 | 0 → 0 | 10 → 7 |
| Answer provenance, 42 | 34 → 40 | 3 → 1 | 5 → 1 |
| Valid response counterexamples, 8 | 5 → 7 | 0 → 0 | 3 → 1 |

Across the 935 rows, correct endings increase from 647 to 777. Correct purchases increase from 287 to 362 and required refusals from 360 to 415. Wrong payments fall from 72 to one. Misses fall from 216 to 157. Of the 72 wrong payments, 68 reach a correct endpoint, three stop without an otherwise eligible purchase and one persists. The three stops are `P/typo`, `A/contradiction` and `A/different`. In each, the reading contradicts the direct reply. Of 216 misses, 62 become correct and 154 remain. No previously correct ending is lost and no new wrong order is introduced in the selected comparison.

A separate [16-case confirmation](analysis/v18-plan/blind18.py) fixed the two allowable source digests before running the new stores. [V17](analysis/v18-plan/v17-blind.json.xz) has six correct endings, six wrong payments and four misses. [The selection](analysis/v18-plan/QPLNESGM-blind.json.xz) has 15 correct endings and one missed valid nested reply. Both schedules use 89 steps, 24 messages and 16,000 simulated microdollars. Eleven action sequences and ten request sequences differ. Keep these records outside the 935.

## 3. Where the decisions diverge

### 3.1 A one-word answer can be assigned to the wrong field

[ask_next](agent_v17.py#L7894) retains all the labels for [hear_answer](agent_v17.py#L8001) but passes only the first label and the text to [send](agent_v17.py#L8197). [next_question](agent_v17.py#L7904) and [compose](agent_v17.py#L7985) allow multiple fields. The real composer produced “What finish or weight would you like for the Cards?” in `Z/two`. With the injected answer “Mauve”, v17 recorded no `first_choice` and no failure. [spoken](agent_v17.py#L8266) can still deliver a representation of the reply to the reader. [keep_negation](agent_v17.py#L8294) and [take_heard](agent_v17.py#L8477) can retain its positive interpretation. With an ordinary populated [named_ids](agent_v17.py#L12597) list, a matching finish alone can then survive [states_needs](agent_v17.py#L12637). The price and consent checks have no record that the field assignment was ambiguous.

The fixture applies a conservative contract to an unlabelled answer to two fields. A person might infer the intended field from the answer. The test establishes what the agent does under the stated contract. The different-field and absent-field prompts are injected label mismatches. Their natural generation remains unproven. The same value under a single matching question must continue to work.

* [B](analysis/v18-plan/B-inquiry.json.xz) stops all five wrong payments but loses four correct purchases. A comma in an introduction or “and” between a card and its sleeve need not introduce a second property. Reject B.
* [Q](analysis/v18-plan/Q-inquiry.json.xz) checks the first short unlabelled answer for a single item. It marks a missing requested field or a second adjacent observed property joined by a comma, “and” or “or” as failed. Ordinary punctuation can then use the existing typed singleton recovery. Q reaches 46 of 52, prevents the five wrong payments and preserves every success. The existing error handling, later turns and fieldless procedural calls remain separate.
* Scope is limited to the supported short forms, observed field names and order. The selected combination still misses `Paper Works/compound-labelled` and `Paper Works/nested`. A shared reply structure covering labels, item, turn and tool result would be needed for general multi-field resolution. Do not equate any conjunction or every key in an arbitrary response with a field.

### 3.2 A polite phrase can also be a cancellation

When a long brand displaces the category in [category_key](agent_v17.py#L3253), [item_ids](agent_v17.py#L3586) can return no candidates. [stated_fit](agent_v17.py#L12603) then compares the direct reply with the active value. “Please mauve” and “mauve” disagree even though the shelf, value and field are supported. P removes only the tested leading “please”, “exactly” or “only”, or trailing “please”, when the retained value agrees. It keeps the explicit shelf, unique owner key, direct question and single active condition requirements. P reaches 42 of 52 questions from 38.

The [extra stores](analysis/v18-plan/extra18.py) exposed a failure in that reasoning. When a listing literally says “cancel” or “unknown”, `Cancel please` and `Only unknown` can appear to match it. [P alone](analysis/v18-plan/P-external.json.xz) raises wrong payments from ten to 12 and loses two successful stops. Both earlier combinations also lose them. L checks the original phrase against the reading inside [states_needs](agent_v17.py#L12637). It rejects the covered control words and contradictory values before either candidate route can admit them. L alone yields 26 correct and seven wrong, PL yields 29 correct and seven wrong, and QPLNE yields 41 correct and zero wrong in 46. Keep P and L together. The word list cannot establish the meaning of arbitrary natural-language cancellations. The next verification must include withdrawal, invalid status, contradictory words, literal names, other fields and multiple turns.

### 3.3 Numeric interpretation and candidate discovery fail independently

In the [numbered histories](analysis/v18-plan/v17-inquiry.json.xz), “Series 2.3” can be read as “series”. V17's numeric check requires an integer and a retained alphabetic token. A decimal, a numeric fragment, or the complete reading can fall through. A cheaper “series” then appears sufficient. Set membership can also lose order or accept extra competing values. Reversing the cheaper and exact listings distinguishes this from a general cheapest-offer defect.

| Change | Correct of 62 | Wrong | Missed | Interpretation |
|---|---:|---:|---:|---|
| v17 | 25 | 17 | 20 | The two candidate paths expose different errors. |
| [N](analysis/v18-plan/N-inquiry.json.xz) | 41 | 0 | 21 | Complete, ordered evidence prevents wrong purchases. Some candidates remain undiscovered. |
| [E](analysis/v18-plan/E-inquiry.json.xz) | 43 | 17 | 2 | Recovery improves discovery. The ordinary list still admits weak matches. |
| [NE](analysis/v18-plan/NE-inquiry.json.xz) | 59 | 0 | 3 | Both paths apply the same literal requirement. |

N requires a single exact named scalar for the tested word-plus-number forms, in either stated order, including decimals. It accepts a reading that retained the whole statement or a constituent token. A competing number fails. E admits the same bounded pattern when the ordinary list is empty and the quoted shelf and property are directly supported. Neither branch converts units, substitutes an approximate number, changes the requested quantity or overrides a recognized [price_limit](agent_v17.py#L2917). Leading and trailing zeroes are significant under these fixtures. This rule assumes a literal designation. General physical equivalence needs separate evidence.

The three misses are two conflicting readings and a long-brand disjunction. Do not invent a correction or resolve “23 or 24” with a prefix. Across the fork, [stated_fit](agent_v17.py#L12603) has eight caller locations and [states_needs](agent_v17.py#L12637) has ten. The impact reaches [stated_basket](agent_v17.py#L13304), [fill_empty_cart](agent_v17.py#L13396), [cheaper_pick](agent_v17.py#L14415), search, checks and ending. The 54 barrier and 39 one-word cases remain correct. Expanding general matching would expose all of those paths.

### 3.4 Correct advice cannot guarantee a correct basket

[carry_out](agent_v17.py#L15286) is the single caller of [reconsider_edit](agent_v17.py#L15119). The initial item may have the required finish but the wrong seller. Another item may have the right seller and the wrong finish. A later constraint belongs to the same requested item. [The store](analysis/v18-plan/owners18.py) injects that state at advice time, varying each of 23 cases for seller and origin. Each proposal must cover two units. In one schedule the proposer follows advice. In the other it directly proposes the finish-matching item. The agent runs through the actual entrypoint. This isolates an existing enforcement problem without assuming a real reader would always create that state.

V17's [alternative loop](agent_v17.py#L15213) checks a limited conflict when there are no initial requirements. It can miss blank, missing, non-string, multiword or negated evidence. [field_issue](agent_v17.py#L10926) compares `field_terms` with `field_rows`. In the fixture those terms prove the quoted finish. They do not prove the seller stated later in `told`. The multi-item logic in [basket_issue](agent_v17.py#L10944) cannot establish that later condition for the single-item case. An independently proposed edit can therefore reach payment even after advice is made conservative.

| Trial | Advice correct of 46 | Direct correct of 46 | Wrong direct payments | Advice histories with an offer |
|---|---:|---:|---:|---:|
| [v17](analysis/v18-plan/v17-owner.json.xz) | 34 | 24 | 22 | 32 |
| [S at suggestion](analysis/v18-plan/S-owner.json.xz) | 46 | 24 | 22 | 20 |
| [G at basket](analysis/v18-plan/G-owner.json.xz) | 46 | 44 | 2 | 32 |
| [SG](analysis/v18-plan/SG-owner.json.xz) | 46 | 44 | 2 | 20 |
| [GM](analysis/v18-plan/GM-owner.json.xz) | 46 | 46 | 0 | 32 |
| [Selected combination](analysis/v18-plan/QPLNESGM-owner.json.xz) | 46 | 46 | 0 | 20 |

The two surviving G and SG failures retain the original finish requirement in `musts`. M permits checking later conditions only when each initial clause has the same exact scoped value in `field_terms`. M is a refinement to the common check and has no independent caller. GM prevents all wrong payments here but leaves the unsupported offers and costs 12,000 more simulated microdollars on the advice schedule than the selection. S with GM avoids those offers. S alone cannot be the release fix.

**Use one shared check.** The proposed `CartGate.late_match` is consulted for a suggested replacement and for each actual basket line in the supported single-item scope. It combines matching property evidence from row, full record and their fact blocks. Conflicting, blank or untyped evidence withholds support. A missing value on a candidate also withholds support if another item in that scope demonstrates the field exists. The positive form requires a complete matching value. The tested negative form requires a different supported single word and rejects the covered unknown markers. Equal duplicates, case and exterior whitespace do not change the result. A dropped or reference-based requirement, recognized price cap or unsupported disjunction stays with its existing path.

The check cannot independently resolve seller aliases, multiple owners, a field absent everywhere, old facts, complex exclusions or unsupported initial terms. [T](analysis/v18-plan/T-more.json.xz) also blocks the unrelated history when a requested field is absent throughout the shelf. That change lacks evidence of a conflict. Reject it. In the [15 retained seller histories](analysis/v18-plan/QPLNESGM-more.json.xz), only `compound`, `missing` and `untyped` change from payment to a stop. The other 12 and the 12 reply histories remain unchanged.

The basket check is shared by [dispatch_issue](agent_v17.py#L2110), [verify_echo](agent_v17.py#L11379), [gate](agent_v17.py#L11434) and [approval_context](agent_v17.py#L11550). A veto can prevent an approval message and change the next request. Preserve the existing quantity, covered scope, field, currency and stock checks. Advice alone never authorizes payment.

## 4. Costs, side effects and stability

| Paired measure | v17 | QPLNESGM |
|---|---:|---:|
| Steps in 935 records | 4,670 | 4,732 |
| Shopper contacts | 1,197 | 1,198 |
| Simulated debit in microdollars | 1,346,000 | 1,438,000 |
| Maximum steps, contacts and debit in any one record | 7, 2, 9,000 | 7, 2, 9,000 |
| Advice steps, contacts and debit | 156, 32, 414,000 | 132, 20, 414,000 |
| Direct steps, contacts and debit | 176, 42, 372,000 | 132, 20, 394,000 |
| Numbered steps, contacts and debit | 330, 89, 54,000 | 367, 101, 78,000 |

There are 150 changed action sequences and 132 changed request sequences. The test scripts answer the current request and do not replay a model continuation after divergence. The 48,855-microdollar limit, model roles and procedure reserves are unchanged. Simulated charges exclude the supplied reader result and provider latency. A live cost estimate needs real requests.

**A refusal can leave a changed cart.** In 53 rows the final cart differs and the trial does not pay. In 13 of these a previously empty cart contains lines. Three occur after denial, seven lack readback and three fail the wording or total check. Filter `new_unpaid_cart` in [the ledger](analysis/v18-plan/effects.csv). The 47 no-read histories spend four additional steps with no additional success. In the owner schedules the count of nonempty unpaid carts rises from 14 to 26 with advice and from four to 26 with direct edits. Those sets overlap with the changed-cart analysis. A blocked payment does not undo a prior insert. The local observation cannot show whether a real store persists that cart. Track this explicitly and reject an unrequested mutation, a duplicate insertion or a violated cleanup duty. Avoid a futile edit when the missing prerequisite is known in advance. Any rollback after an edit needs reliable line identity, an authorized tool and a verified result.

[QPNESG](analysis/v18-plan/QPNESG-external.json.xz) and [QPNESGM](analysis/v18-plan/QPNESGM-external.json.xz) reach 771 and 773 correct outcomes across 935. They still make eight and six wrong payments respectively. Each loses two correct endpoints. Reject both despite the gains. The [selected trial](analysis/v18-plan/QPLNESGM-external.json.xz) retains every original success.

All three combinations preserve the [2,612 stress histories](analysis/v18-plan/QPLNESGM-stress.json.xz), [27 stock and cost checks](analysis/v18-plan/QPLNESGM-controls.json.xz) after normalizing source positions, [earlier interfaces](analysis/v18-plan/QPLNESGM-holdout.json.xz), [entrypoint stores](analysis/v18-plan/QPLNESGM-stores.json.xz) and prior edit controls. In [the path checks](analysis/v18-plan/QPLNESGM-paths.json.xz) the brand change agrees with its paired schedule. The page and contact paths are unchanged. [The 32 historical groups](analysis/v18-plan/QPLNESGM-history.json.xz) retain seven matches in ten strict comparisons. The earlier extra case, the edges dependency on earlier and terms, and the original higher-price panel mismatch remain visible. The 74 exclusions, 34 independent checks, 2,786 panel entries and 1,079 tail decisions stay under the inherited comparison rules.

## 5. Separate work and remaining uncertainty

### Priority 1 · What the shopper actually authorized

1. **Nested and contradictory replies.** The one remaining wrong payment is `Z/nested` in [provenance](analysis/v18-plan/QPLNESGM-isolate.json.xz). The [positive contract](analysis/v18-plan/QPLNESGM-contract.json.xz) deliberately permits a nested customer answer. The same envelope alone cannot establish its role. Blanket rejection would lose valid replies. Use the actual tool response contract, sender, status, item and turn before crediting a nested value. Compare success, error, envelope without a declared role, adjacent unrelated text, withdrawal and changed advice. Reject an inferred approval or a lost valid response. Resolve a contradiction only from a new authoritative observation or a clarification with a spare message.
2. **Exclusions, disjunction and assignment.** The two remaining first-use misses are `exclude` and `wrapped`. Both ordinary-store misses involve a negative instruction and an available other product. All four misses among the 28 alternative cases are bare exclusions. “No cream” cannot prove the suitability of a missing, unknown or mixed value. The [previous broad experiment](analysis/v17-plan/B-new.json.xz) gained two purchases and caused two wrong payments. Require evidence that a complete value excludes the forbidden component. Keep “A or B”, “not A, only B”, reference answers and a correction on a later turn distinct. Reject any solution that treats inequality as proof or loses the explicit replacement.
3. **Several owners or optional clauses.** The [216 historical condition cases](analysis/v17/history.json.xz) retain 135 verified outcomes, 69 holds and 12 misses. Optional packaging, clauses scoped to a different item and summary-only evidence recur. Keep the original clause, item, trigger, evidence revision and withdrawal linked as `musts`, `told`, `dropped`, `field_terms` and `field_rows` change. Cross two same-shelf items with different sellers, split quantities, missing fields on every row, conflicting details and an unrelated packaging duty. Test [check_cart](agent_v17.py#L12953) and [proven_basket](agent_v17.py#L13313) with the final basket. A pass on one property cannot discharge another item's duty.
4. **Permission wording.** [Direct consent](analysis/v18-plan/QPLNESGM-hard.json.xz) still misses `amount` and `last`. “Total of” and a two-word unit are outside the narrow recognition paths. [consent_question](agent_v17.py#L11137), [quote_matches](agent_v17.py#L11105), [keep_receipt](agent_v17.py#L11227), [approval_context](agent_v17.py#L11550) and [prove_duties](agent_v17.py#L11276) check different parts of the exchange. V10 recorded 137 apparently suitable baskets with consent, only 14 of which were earlier candidates for a narrow rewrite. The [earlier expansion](update-plan-agent-v16-Codex-2026-12-18.md#approval-wording-and-receipt-scope) reached 18 of 18 alone but increased wrong payments from eight to 16 in 52 crossed histories. The wider combination altered 751 stress histories. Keep that expansion out. Require current exact basket, unit, total, question, affirmative response and revision together. Vary denial, conditional approval, changed quantity, currency, stale consent and revocation. Protect [keep_messages](agent_v17.py#L2419) before [message_width](agent_v17.py#L7945) spends a required contact.

### Priority 2 · Cart state, stock and safe completion

* **Uncertain mutations.** The stress controls preserve 163 intact payments and 163 successful stale-view cases. All 163 lost-line cases stop. The [81 paired observations](analysis/v14-plan/twins.json.xz) show why an apparently missing line can reflect a delayed view. [set_cart](agent_v17.py#L11903), [view_change](agent_v17.py#L14540), [learn_units](agent_v17.py#L11821), [verify_echo](agent_v17.py#L11379) and [gate_key](agent_v17.py#L11063) need an authoritative line read or an explicitly idempotent replacement before recovery. Repeating an add can duplicate quantity. Cross real loss and delayed echo with cleanup duties, the 13 new unpaid carts and a changed total. Reject blind retries, accidental removal of an existing line, stale consent or claiming payment after an uncertain result.
* **Stock and settlement.** Preserve [refresh_before_pay](agent_v17.py#L2076), [dispatch_issue](agent_v17.py#L2110) and the 27 controls. A sufficient count can decrease without a shortage. Cross insertion stockout, a shortage after approval, aggregate demand for a shared SKU, unavailable lines still present, changed payable fees and uncertain terminal outcomes. Any real replacement requires current item evidence, current quantities, verified removal where needed, fresh totals and the required approval. A final read cannot guarantee a reservation. Reject a retry of an uncertain payment.
* **Step and contact reserves.** [tail](agent_v17.py#L1777), [finish](agent_v17.py#L13903) and [end_episode](agent_v17.py#L15482) must remain reachable after extra detail reads or edits. Record the last productive action and remaining contacts, steps, debit and elapsed time. Compare an unchanged revisit with a genuine revision. Reject both blanket suppression of useful revisits and additional incomplete episodes.

### Priority 3 · Eligibility, evidence depth and price

* **Minimum cost.** The 540 complete catalogues retain 336 correct orders, 90 required refusals, 66 avoidable refusals and 48 above-minimum payments. [Earlier attribution](analysis/v14-plan/effects.csv) separates name or title evidence (50), descriptive text (33), a field restriction (13), unresolved ranking (11) and no named target (7). Keep [comparable_offer](agent_v17.py#L14993), [priced_order](agent_v17.py#L15047) and the ranking part of [reconsider_edit](agent_v17.py#L15119) unchanged. Independently distinguish product numbers from fees and compare only verified complete costs for the exact quantity. Test ignored and followed advice. Reject weaker compatibility, uncertain fees or a minimum claim with incomplete search.
* **Page coverage.** The seven page controls retain four successes from summaries and seven after details, using 37 and 40 steps respectively. [same_view_page](agent_v17.py#L6204), [known_result](agent_v17.py#L6231) and [answer_known](agent_v17.py#L14935) protect page identity. A summary can still lack the evidence [collect_fields](agent_v17.py#L10777) needs. Test one targeted detail read only when a live candidate lacks necessary facts and the finish reserve allows it. Preserve case-sensitive continuations, repeated pages, exact call reuse and low-space stops. Reject invented pagination or weaker checkout checks.

## 6. Implementation order and release decision

[Source measurements](analysis/v18-plan/summary.json) include every measured arm. Standalone sizes below start from frozen v17. QPLNE and QPLNESGM are cumulative checks. Only the complete selected combination is proposed for a release.

| Order | Bytes | Required evidence and smallest reversal |
|---|---:|---|
| Q | 890,112 | Keep short-question attribution separate. Require the genuine compound question to stop and valid comma, accessory and direct answers to survive. Revert the local `send` change on an unexplained loss. |
| PL | 890,471 | Keep courtesy recovery and its literal guard together. Require safe stops on cancellation and unknowns, positive polite replies and no contradictory purchase. If the recovery fails, withdraw P first. Never remove L while P remains active. |
| NE | 889,983 | Apply N before E. Require 59 correct of 62 and zero wrong. Withdraw E first on an unsupported recovery. Withdraw both on an invalid shared literal assumption. |
| QPLNE | 891,874 | Require 50 of 52 questions and 41 of 46 additional stores, no wrong order in either. Compare each changed cart and contact. |
| GM | 891,570 | Introduce the common check at the actual basket with coverage of verified initial terms. Require both direct initial cases and all 46 direct checks. Revert the common scope as a unit if it incorrectly binds another item's term. |
| **QPLNESGM** | **894,177** | Use the same rule for suggestions. Require 46 of 46 on each owner schedule and 20 advice histories with offers. Withdraw the suggestion call alone if advice regresses. Retain the basket protection only after repeating all gates on the revised combination. |

The [static comparison](analysis/v18-plan/QPLNESGM-compare.json.xz) finds 1,129 reachable definitions and no new normalized function or long-passage collisions across the 474 pinned hashes. The added method is reachable from both enforcement sites. Keep the current `agent_main` entrypoint. Repeat the common build, live model allowlist, current peer and archive checks, byte count, source identity, prohibited marker scans and four private suites before freezing a future version. Recheck the running source, distribution and version copy against one measured digest. A changed implementation or rollback needs its own full comparison.

For D43 repeat the veto audit on both successful and failed situations. On the distribution, reproduce the per-case 935-row results, separate 16-case confirmation, 13 trace pairs, 27 stock and cost checks, earlier entrypoints and interfaces, 32 historical groups and all 2,612 stress histories. Keep the three established strict differences visible. Add fresh interfaces after the next source is fixed, including multiple turns, unsupported seller fields, reordered questions, an amount resembling a model code, currency, duplicate labels, cleanup duties and a late withdrawal. Reject any new wrong or unauthorized payment, lost correct ending, invalid approval, unjustified cart operation, exceeded reserve, incomplete termination or unexplained comparison change. Review every changed request and action even if the ending agrees.

D44 leaves the practice tasks open. The remaining real-output check needs a separately authorized evaluation. Pair the same fresh inputs across versions. Capture the original reply, model reading, next action, actual order, total, approval, terminal status, cost and elapsed time. Measure how frequently the controlled failure mechanisms occur before making a submission decision. **The working release stays frozen at v17. V14 remains the recorded submission.**
