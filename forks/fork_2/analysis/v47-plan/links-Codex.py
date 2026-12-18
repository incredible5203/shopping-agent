"""Refresh the static dependency map and include the shared product, evidence and spending paths."""
from pathlib import Path
import runpy,json

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"trials-Codex.py"))
L=runpy.run_path(str(HERE.parent/"v46-plan/links-Codex.py"))
index=L["index"]
index.__globals__.update(PATH=S["F"]/"agent_v46.py",PIN=S["PIN"])
L["FOCUS"].update("""line_faults need_stated review_price candidate_valid cart_revision change_prices
 approval_context gate_due order_approval_steps forbid_approval code_gate_text choice_conflict
 choice_value fresh_fact detail fact_keys prop_pairs bound_pairs value_template exclusions taken
 substitute show_choices prove_candidates same_instruction best_plan review_listing review_quantities
 review_objective open_for_facts ownership permitted swap_checkout ending_action checkout_quote_cart
 checkout_payment checkout_total checkout_quote_start read_items read_limits task_values gate_prompt
 split_ends order_reserve take_changes hear_again spend_limit budget_left msg_left""".split())
L["STATE"].update("""version budget price_key stock_key items process msg_limit assignments rows cart_seen_at
 checkout_quote_checked checkout_stock_confirmed gate_no retries refused_orders deferred_orders price_hold
 payment_context excluded_terms list_free read_failed choices spent cost balance choice_asked told""".split())
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(index(),sort_keys=True,indent=1))
