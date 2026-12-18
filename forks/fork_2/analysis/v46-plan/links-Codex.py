"""Static direct-call and shared-state index. Dynamic dispatch needs action evidence."""
from hashlib import sha256
from pathlib import Path
import ast,sys,json

HERE=Path(__file__).resolve().parent
PATH=HERE.parents[1]/"agent_v45.py"
PIN="123d20b480a77cc2dd409e49c2d26b7386f54f9e8fa270ab9e211b685e27d8d0"
STATE=set("""checkout_quote_pending cart_touched deferred_orders sold_lines trace done_steps chosen choice_sent brief print_turn cancel_pair cart_at cart_seen_at payment_receipt step_rows checkout_pending msg_limit failed_edits refused_orders model_rows gate_msgs mandate payment_context order_dialogue shopper_words reply_failed checkout_permission checkout_terms
held_grant refused_baskets cancelled_order order_events pay_term term_turn price_hold choice_sent chosen
prior_choices basket_choice pay_term basket_clause msg_limit msg_used cart_lines pending_write gate_ok
checkout_quote_start objective_reviews cart_cancelled checkout_blocked edit_hold choice_sent lane_spent prior_choices
lane_found list_free payment_context refused_baskets joint_at block_turn selected held_cart""".split())
FOCUS=set("""same_instruction reply_holds held_cart confirm_later refused_basket cart_args last_state gap_state soft_checkout active_review note_exclusions cart_mark cart_total cart_payment_view spending_hold payable_amount check_payment_scope confirm_later tell_total cart_calls hold_reasons order_proven can_refuse checkout_observed checkout_refused fill_facts whole_cart order_args record_spending opening work turns answer_turn run_calls carry_out call_reply end_repaired decline_now refuse_holds finish_ask take_heard hear_again grounded_needs choice_conflict choice_due open_for_facts open_ids see observe fresh review_verdict check_heard read_request read_budget request_scope record_spending read_process send spoken note_reply
order_question order_steps order_approval_steps order_reserve approval_context approval_hold purchase_duty_hold
code_gate gate reply_holds total_agrees offer_choices choice_due choice_conflict finish_ask take_heard hear
grounded_needs need_holds need_stated prop_pairs review_requirement active_review run_cart cart_sets note_cart act
purchase_hold finish assignments_fit line_items checkout_refused swap_checkout checkout_observed
forbids_message refresh_checkout line_faults needs_now duty_event tail proven_candidates
same_instruction choice_sent settle check_heard hear_again take_changes item_matches checkout_observed
read_budget lane_budget send_message send offer_choices do_prompt check_order pre_checkout next_action permitted owed needed enough choice_question sent_choice note_exclusions list_now change_prices gate_steps permission_left refusal_stands checkout_quote_pending""".split())


def index():
    raw=PATH.read_bytes()
    assert sha256(raw).hexdigest()==PIN
    tree=ast.parse(raw)
    defs,refs,fields={},{},{}
    for c in tree.body:
        if not isinstance(c,ast.ClassDef):continue
        for f in c.body:
            if not isinstance(f,ast.FunctionDef):continue
            key=c.name+"."+f.name
            if f.name in FOCUS:defs[key]=[f.lineno,f.end_lineno]
            for t in ast.walk(f):
                if isinstance(t,ast.Call) and isinstance(t.func,ast.Attribute) and t.func.attr in FOCUS and isinstance(t.func.value,ast.Name) and t.func.value.id=="self":
                    refs.setdefault(t.func.attr,{}).setdefault(key,[]).append(t.lineno)
                name=None
                if isinstance(t,ast.Attribute) and isinstance(t.value,ast.Name) and t.value.id=="self":
                    name=t.attr
                    access=type(t.ctx).__name__
                elif isinstance(t,ast.Call) and isinstance(t.func,ast.Name) and t.func.id in ("getattr","hasattr","setattr") and len(t.args)>1 and isinstance(t.args[0],ast.Name) and t.args[0].id=="self" and isinstance(t.args[1],ast.Constant):
                    name=t.args[1].value
                    access=t.func.id
                if name in STATE:fields.setdefault(name,{}).setdefault(key,{}).setdefault(access,[]).append(t.lineno)
    return dict(control=PIN,methods=defs,calls=refs,fields=fields)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(index(),sort_keys=True,indent=1))
