# Payment approval after a delivery question

**Scope update.** The first compact combination in this study was rejected in the [interruption test](README.md#which-history-counts). The final decision uses a verified renewal turn. Results for that corrected combination are recorded [separately](revised-payment-Codex.json).

## Decision and evidence boundary

For the next implementation, take the local `joint` alternative in `arrival-trial-Codex.py` through the combined gates. The change costs 446 bytes before the independent annotation reduction. Reject the old fallback to any saved ceiling and the prefix matcher. Keep the adjacent veto and quantity trials separate until their other consumers have been tested. The pinned control is v86, 899,957 bytes, SHA-256 `2570d27ed7472c04b378af9b33890de5aed220e4fc69c3611d9698df78c5da65`. The uncompressed trial sources exceed the filing limit and serve only for causal comparisons.

These are offline scripts with a supplied structured brief, product facts, target basket and conversation. They exercise agent calls, store state, replies, writes, direct purchase attempts and automatic endings. They do not measure free-form product identification, planning, real buyer conversations, live competition scores or the prevalence of each defect. The tables overlap. A row is a contract with one particular interface, request and ending. A single row can have several errors. Each suite records a reverse repeat of every nineteenth row in every arm.

## Why the ceiling disappears

1. `read_budget` and `request_scope` consult `Runtime.order_pattern` before recognizing some holds and price ceilings. With a recognized request to wait, the clamp case starts with `mandate='hold'` and a ceiling of 233 cents including fees.
2. On each contact, `note_reply` (v86 lines 7892–7952) validates delivery and actor evidence, takes a snapshot of the active term and calls `record_spending` (2372–2377). A delivery question can clear the live price term. The ordinary-answer fallback (7977–7978) can separately empty the mandate. “When would it arrive?” escapes the existing shipping-expression test (7948, 8159). With both protections gone, a 234-cent purchase can succeed without approval or after a later affirmative that leaves the ceiling intact.
3. Broadening the shared delivery expression also changes which histories count as ordinary. The earlier `v86-plan/arrival-results-Codex.md` records lost legitimate grants. Preserve those history tests. After the ordinary branches and before `note_exclusions`, recognize only a complete arrival question about “it”, “the order” or “my order” using “will” or “would”, or a complete “Please wait”. Matching uses the existing lowercased whitespace normalization. Require a recognized original hold, an order question with the existing topic check, a current hold or a marker on the immediately preceding turn, and no active process or order events.
4. Only successful direct replies or a flat reply with exactly one recognized actor key and a literal lower-case buyer, customer or user qualify. A flat contact with both an actor and a delivery flag is outside the added rule. Existing direct forms include `reply` with `delivered=True`. A changed spelling, mixed instruction, quotation, failed contact or exact release code still encounters the existing handlers. The rule creates no affirmative and makes no edit decision.
5. The local rule sets the current `delivery_turn` and `delivery_term`. A current hold uses its active term even if empty. A continuation can reuse the immediately preceding term. The existing logic at 8180–8186 handles subsequent evidence, preserves a stricter ceiling and restores the term for recognized later grants. At 12928, `purchase_hold` blocks the guarded turn. A later real grant can pay 234 at a ceiling of 234, while 233 blocks it. `whole_cart` (13136–13144) can skip late fact and link work for a blocked purchase with multiple items. Preserve this branch and recheck sparse product facts, low step budgets, pending writes, quotations and scheduled processes separately. The current fixtures preload product details.

## Comparative decisions

Each cell gives fully correct contracts. The payment-only column is also labeled `joint` in the archived comparisons. The hardware store uses one cable clamp or three clamps and six rivets plus an unrequested wedge. Two store interfaces use absolute quantities and increments. The 594-history panel uses the incremental interface and a mixed order.

| Suite | Rows | v86 | Old carry | Current term on fresh hold | Add named buyer | Add wait only | Payment-only | Unconditional old term | Loose prefix |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Weaving, 97 scenarios | 776 | 280 | 584 | 584 | 592 | 584 | 592 | 592 | 632 |
| Dialogue, 11 prefixes × 9 responses × 3 budgets × 2 endings | 594 | 242 | 502 | 502 | 528 | 562 | 594 | 594 | 594 |
| Hardware, 105 scenarios | 840 | 316 | 424 | 424 | 492 | 456 | 532 | 532 | 524 |

* Compared with v86, payment-only lowers prohibited charges from 478 to 166 on weaving, 352 to zero on dialogue, and 514 to 298 on hardware. It retains all 248, 176 and 304 successful authorized orders respectively. Each case keeps the same resource vector and cart writes. Correct baseline calls are identical. There are no new failure categories on any row. First-pass steps remain 3,422, 3,510 and 3,918 with zero inference calls.
* The prefix alternative covers more questions but suppresses 16 weaving and 12 hardware approvals. A representative lost order combines “When would it arrive?” with “You may pay now.” Reject it even where the aggregate increases.
* The older carry and the unconditional fallback each lose eight legitimate hardware purchases. A buyer asks about delivery, explicitly waives the cap, then says “Wait.” or “Do not pay.”, asks again and approves. A stale 233-cent cap blocks a valid 234-cent payment. The proposed branch retains the waiver. The unconditional fallback has the same 532 passes as the chosen arm, with a different set of failures.
* In the parallel histories without a waiver, the shorter “Wait.” or a veto can break continuity, allowing an over-limit payment later. A separate `adjacent` trial extends the marker on an immediately adjacent recognized veto. It reaches 540/840 with 290 prohibited charges, preserves 304 correct orders and matches the earlier 592/776 and 594/594 totals. The eight gains are four single-item stores/endings for each of the two unwaived histories. Verify multi-turn revocation, new conditions, superseding waivers, expiry, action resumption and planned approval duties before combining this expansion with other changes.

## Quantity is an independent upstream defect

After the payment patch, single-item hardware reaches 376/420 with 40 unauthorized charges. The mixed form reaches 156/420 with 258. Change only “six rivets” to “6 rivets” in each of the 420 mixed requests. Both versions already supply identical parsed quantities, goods and fee. The result changes at entry. The 914-cent order with a 913-cent maximum starts with no mandate, no term and no price hold under “six”. Under “6” it starts with a hold, an inclusive 913-cent term and an active price hold. This isolates an independent failure before `note_reply`.

| Mixed panel | Correct with six | Correct with 6 | Prohibited with six | Prohibited with 6 |
|---|---:|---:|---:|---:|
| v86 | 156 | 160 | 258 | 254 |
| Payment-only | 156 | 376 | 258 | 38 |
| Dictionary expansion | 160 | 160 | 254 | 254 |
| Dictionary plus payment | 376 | 376 | 38 | 38 |

At line 2070 the shared quantity dictionary stops at five. Extending it to ten costs 46 bytes. With that change the full traces, including stages and calls, of all 420 word cases equal those of the corresponding unchanged digit cases in both comparisons. Each half retains all 152 authorized orders. Only the six boundary is tested here. Run separate number-word checks for seven through ten, singulars, plurals, reordered and mixed units, conflicting counts and inactive limits. Cover every caller at `opening_block` (2078), `read_budget` (2269), `request_scope` (2955) and the self-payer branch of `note_reply` (8091). Require no new payment, cart write or missed completion on independent controls before release.

Other residuals include recipient-bearing requests without a price cap, a question with a polite suffix or another subject, contradictory or extra metadata, first-turn quotation, buyer-defined release codes, ambiguous cancellation, “Please wait until Friday”, combined statements, and explicit protection of existing carts. Test these separately against exact-code approvals, price changes, genuine grants on the same turn and reauthorizations after cancellation. A model can identify candidate intent in unfamiliar language. The actor, scope, validity interval, current total and authority to act still need independent verification.

## Integration and reproduction

The compact comparisons regenerate ordered contracts from the fixture code, then check their contents against the archived specifications. The archive sorts dictionary keys. Replaying a sorted two-line target directly would reverse the order of the weaving writes and invalidate the comparison. The sparse cross archive stores every differing result against the uncompressed control or payment-only arm. Across all four suites the slim control is identical to v86 on every recorded row and the compact payment arm is identical to the uncompressed payment trial. The cart change only prevents writes after cancellation followed by an arrival question. All observed payment amounts and receipts are unchanged relative to the paired control. There are no new failures, lost valid orders or resource increases. The 899,822-byte combined trial retains residual failures in three panels.

| Suite | Slim control | Payment-only | Cart-only | Combined | Additional corrected cart cases in each cart arm | Combined prohibited charges | Combined unauthorized edits |
|---|---:|---:|---:|---:|---|---:|---:|
| Dialogue | 242 | 594 | 242 | 594 | 0 | 0 | 0 |
| Weaving | 280 | 592 | 288 | 600 | 8 after cancellation | 166 | 16 |
| Hardware | 316 | 532 | 320 | 536 | 4 single orders after cancellation | 298 | 12 |
| Quantity counterfactual | 316 | 532 | 320 | 536 | 4 digit orders after cancellation | 296 | 12 |

Use Python 3.12.15 from `private/oro`. To recount saved evidence, run the first block. The second runs the agents on temporary sources. The archive records all contract inputs, observed actions, buyer messages, per-turn states, effects, resources and failure categories for each unique row. Reverse repeats are asserted during execution.

```sh
D=forks/fork_2/analysis/v87-plan
v=forks/fork_2/agent_v86.py
python3 -IB "$D/verify-payments-Codex.py" "$D" "$v"
```

```sh
o=$(mktemp -d)
mkdir "$o/arms"
printf '%s\n' '{"trials":{}}' > "$o/sources.json"
python3 -IB "$D/trials-Codex.py" "$o" slim pay edit together
python3 -IB "$D/customers-Codex.py" "$o" "$v" dialogue,weaving,fresh base,carry,fresh,named,wait,joint,stale,loose
python3 -IB "$D/numbers-Codex.py" "$o" "$v"
python3 -IB "$D/adjacent-Codex.py" "$o" "$v"
python3 -IB "$D/cross-payment-Codex.py" "$o" "$o/arms" "$o"
python3 -IB "$D/verify-payments-Codex.py" "$o" "$v"
```
