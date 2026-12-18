"""Refresh the static dependency map and include the shared product, evidence and spending paths."""
from pathlib import Path
import runpy,json

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE.parent/"v47-plan/trials-Codex.py"))
L=runpy.run_path(str(HERE.parent/"v46-plan/links-Codex.py"))
index=L["index"]
index.__globals__.update(PATH=S["F"]/"agent_v47.py",PIN="71e6c0c6fb8d7a41eebe60980ac2a5d5bab3bd064ed0b31d1ba7f1ebcdf68778")
L["FOCUS"].update("""check_payment_scope update_spending spending_scope spending_unit edit_hold account cart_revision cart_calls cart_matches set_cart cart_basket proof_for ask_brief used answered fill_short_cart trim_surplus one_step close_shop quiet_reply note_exclusions approve_request select_evidence review_listing refusal_stands payment_context limit_hold release_checkout apply_changes fail_action line_faults need_stated review_price candidate_valid cart_revision change_prices
 approval_context gate_due order_approval_steps forbid_approval code_gate_text choice_conflict
 choice_value fresh_fact detail fact_keys prop_pairs bound_pairs value_template exclusions taken
 substitute show_choices prove_candidates same_instruction best_plan review_listing review_quantities
 review_objective open_for_facts ownership permitted swap_checkout ending_action checkout_quote_cart
 checkout_payment checkout_total checkout_quote_start read_items read_limits task_values gate_prompt
 split_ends order_reserve take_changes hear_again spend_limit budget_left msg_left""".split())
L["STATE"].update("""cart_cancelled print_turn cancel_pair order_dialogue term_turn approval_context payment_context joint_at deferred_orders checkout_terms missed_orders msg_used choice_due failed_edits price_hold limits old_quote changed_prices consumed user_reply version budget price_key stock_key items process msg_limit assignments rows cart_seen_at
 checkout_quote_checked checkout_stock_confirmed gate_no retries refused_orders deferred_orders price_hold
 payment_context excluded_terms list_free read_failed choices spent cost balance choice_asked told""".split())
L["FOCUS"].update("ask_next interview role count_ask hold_request read_items line_faults release_checkout ending_action checkout_order answer_step order_reserve proof_for decline_now".split())
L["STATE"].update("step finished reply_failed duty_version order_observed approval_events ask_used delivery_status assumed cart_version chosen_at remaining".split())
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(index(),sort_keys=True,indent=1))
