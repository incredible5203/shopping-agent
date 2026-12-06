# Liveness diff adjudication (r14-round rerun on 5963aa9 vs r15 rerun on 62b7640)

Old = notes/review-evidence/kevin-probes/r14-5963aa9/rerun/<path>.new.out ; New = /tmp/claude-0/s/135468745016/scratchpad/r15/rerun/<path>.new.out.
All .err files identical. Timing/hash noise ignored. Labels inside r11/r12/r13 outputs (v14/v15/v16, M0v15...) refer to the miners/ path = NEW code.

| Probe | Engine | Changed lines | GAIN | LOST | WRONG-NEW | NEUTRAL | Cause (new code) |
|---|---|---:|---:|---:|---:|---:|---|
| r11/M0/p05b_trace | M0 | 2 | 0 | 0 | 0 | 2 | withdrawal-question rewording agent.py:4353 (same outcome) |
| r11/M0/p06_money_operand_forms | M0 | 2 | 2/8 | 0 | 0 | 0 | "for less than PHP 1299"/"for less than ₱1299" (price 999) now buy with 0 questions; trailing " for" strip in source_cap_context agent.py:548 |
| r11/M1/exp1_tf6 | M1 | 18 | 0 | 1/4 | 0 | 1/4 | case 3 (red stockout-on-add, EXHAUSTIVE search, fallback tiers compiled without trigger): v15 removed red, bought beige (source tier-1, 16 steps); v16 stops "no verified basket" (12 steps). Confirmed by guard-disabled copy -> beige (liveness/exp1_case3_cause.out). Cause: source_order_cells guard installed although the fallback is compiled (clause not quoted inside the shorter fallback quote) and source_order_loss latch, agent_v1.py:1295/1965/2186. Case 2: stop reason text only. Caveat: recorded TF6 grades beige not in gold. |
| r11/M1/exp5_latency | M1 | 9 | 0 | 9/9 | 0 | 0 | compile = TF6 with model+red as HARD predicates and no fallback; v15 bought p3-red (tier-0, valid) at 7-10 steps; v16 makes 0 env calls: "preferred source values remain unrepresented" agent_v1.py:1320 (hard atoms only count when owned by a validated fallback). |
| r11/M1/exp5b_latency | M1 | 9 | 0 | 9/9 | 0 | 0 | same raise, agent_v1.py:1320. |
| r11/M1/exp9_money | M1 (unit) | 1 | 1/22 | 0 | 0 | 0 | "Not more than 500 PHP in total." None -> inclusive False, upper proven; attachments `(in )?(total|combined)` agent_v1.py:496 |
| r12 fork_a/a3_dbg | both | 4 | 0 | 0 | 0 | 4 | withdrawal wording agent.py:4353 / agent_v1.py:2860 |
| r12 fork_a/a7_honest_clause | both | 16 | 0 | 0 | 0 | 16 | wording only; outcomes identical (M0 0/8, M1 4/8 ok-b) |
| r12 fork_a/a_nominal | both | 6 | 0 | 0 | 0 | 6 | wording, +4 chars (Q 187->191 etc.) |
| r12 fork_a/b_harmless | both | 8 | 0 | 0 | 0 | 8 | wording, +4 chars |
| r12 fork_b/tf6_m1harness | both | 6 | 0 | 0 | 0 | 6 | stockout still unfinished in both. M0: 16/17 -> 12/13 steps, no longer swaps beige into cart before stopping (agent.py:2702 guard); M1: reason text only |
| r12 own/e1_effect_paraphrase | M0 (unit) | 1 | 1/20 | 0 | 0 | 0 | "Shopper chat: send a message to the shopper." read -> message (heading strip, declared_shopper_message agent.py:1554) |
| r12 own/w1_withdrawal_length | both | 2 | 0 | 0 | 0 | 2 | +4 chars (187->191, 180->184) |
| r12 own/w2_two_item_after_withdrawal | both | 2 | 0 | 0 | 0 | 2 | wording only |
| r12 own/w3_maxlength | both | 18 | 0 | 0 | 0 | 18 | +4 chars; all still buy at maxLength 300/500/None |
| r13/j2_tf6_reason | both | 4 | 4/4 (2 per engine) | 0 | 0 | 0 | public place_test_order + "Please tell me the reason": `{summary:"options=red",claims:[]}` -> grounded claims brand/price/in_stock (+ field-dump summary). claims_required agent.py:2190 / agent_v1.py:1699 |
| r13/n1_preposed_fresh | both | 68 | 0 | 0 | 0 | 68 | wording only; outcome columns identical |
| r13/n3_no_i_need | both | 126 | 0 | 0 | 0 | 126 | wording only; outcomes identical |
| r13/w4_withdrawal_len | both | 12 | 0 | 0 | 0 | 12 | +4 chars, still within limits |

Totals: GAIN 8 rows (M0 3 + unit 1; M1 2 + unit 1; j2 counted per engine), LOST 19 rows (all M1-harness TF6: 18 hard-compile normal buys + 1 exhaustive stockout recovery), WRONG-NEW 0.

Side check (liveness/exp5_both_engines.out): same exp5 compile, products=4 variants=2:
M1v16 no-fallback 0 calls (raise); M1v16 with fallback buys p3-red; M1v15 buys p3-red both ways.
M0v18 no-fallback makes 0 env calls (M0 v17: 10 calls) -> the same raise at agent.py:1518; M0 completion
under this M1-protocol harness is not measurable (both M0 versions stop on the reply protocol).
