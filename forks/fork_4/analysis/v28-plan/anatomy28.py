"""Pin the current selection and index all affected methods and mutable state."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate28 as v
ARM='VPYFR'
PIN='ea45ebac1aa75735d6432cdc1c56faadebd5a7c96e8c0c9583993636133c4eb2'


def nested_environment(tree):
    """The inherited index covers self.x. Index the separate self.env.x receiver too."""
    import ast
    result={}
    for cls in tree.body:
        if not isinstance(cls,ast.ClassDef):
            continue
        for fn in cls.body:
            if not isinstance(fn,ast.FunctionDef):
                continue
            for node in ast.walk(fn):
                if isinstance(node,ast.Attribute):
                    value,field,kind=node.value,node.attr,'write' if isinstance(node.ctx,ast.Store) else 'read'
                elif (isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
                      and node.func.id=='getattr' and len(node.args)>=2 and isinstance(node.args[1],ast.Constant)):
                    value,field,kind=node.args[0],node.args[1].value,'read'
                else:
                    continue
                if isinstance(value,ast.Attribute) and value.attr=='env' and ast.unparse(value)=='self.env':
                    result.setdefault(field,{}).setdefault(kind,{}).setdefault(cls.name+'.'+fn.name,set()).add(node.lineno)
    return result


def graph(arm=ARM):
    import anatomy as original
    from unittest.mock import patch
    import ast
    previous=v.c.read(v.HERE.parent/'v27-plan/out/split27.json')['jobs']['anatomy27']['difference']['after']
    fields=sorted(set(previous['fields']) | set('''key_memo rows_rev prior_edits gone dropped hr_upgrades hr_swaps leads confirmed booked bound price_key stock_key order_limit limited_order money free_delivery pending_lines gave_up cancel_at offer_deferred refused kept_env full rows sold_out touch held musts clock_at open_groups forbidden send_bytes gate_stage messages ask_tool buy_tool cart_tool tools order_key order_started cart_touched cart_seen_at sold_out active_lines held_units total_told fit_hunted unread_pages brief item_numbers built refused_contact rejected_read read_extra groups safe_read step_rows pending_key waiting_field confirming_key loop_calls misses turn_carted chat kept env schema schemas turns calls named_terms named_rows request id_key rows row_keys full brief items musts told dropped options revised_fields process held checkout_step retry_at stale_order hold_exit payment_due pending_lines unknown_terms early_clock delivered_order delivered_at warning_at paid_delivery delivery_stop terminal_at receipt_at clock_at order_budget_spent free_delivery delivery_step direct_edit cart_seen_at saved_preview notice_phase offer_subject choice_ceiling money charges payable cart_lines cart_view msg_used msg_limit cancelled received consent no_contact forbidden supply_extra offer_deferred step count grouped kept ahead unused safe_read last_message bad proved env finished step_rows last_bad_gate seen notes proven'''.split()))
    methods=sorted(set(previous['methods']) | set('''hr_upgrade hr_upgrade_none hr_gap hr_swap_ok hr_whole_basket hr_do_swap hr_cart_call hr_budget_ok hr_owner hr_hold_fit hr_hold_lines hr_hold_check hr_hold_chain hr_hold_view hr_hold_wider hr_hold_sold hr_line_report hv_effort_fill hr_need_verdict hr_name_verdict hr_cart_agrees hr_turn_late_decline hr_hold_fit buy_holds whole_cart cart_holding cart_ids cart_calls basket_price buyable better_key category_key labels owner_of owns fill_short_cart payment_warning charge_conflict hr_keep_told hr_told_basket remaining_sends reserve direct_order can_refuse hr_take_changes ask_next verify_lines field_halt field_answer work foresee views_ahead pending_order grant final_review hr_carry_cart hr_refuse_claims hr_refuse_trail hr_sold_swap gate_prompt hr_carry_views read_request read_process quote_matches item_counts field_halt interview_summary fixed_conflict turns end_episode work run_calls answer_turn can_refuse permission message_args send_allowed field_terms field_answer field_details field_conflict records_in ident unspelled hr_candidates hr_board_rows hr_rank states_needs hv_effort_rank hx_decline_picks hr_add_note hr_sound_cart hr_refuse_review hr_refuse_lead stated_fit hr_key_states hr_line_report fill_empty_cart fill_at_decline hr_complete_basket price_of note_seen absorb basket_ready ask_next check_cart audit hr_turn_late_decline hr_told_basket stale_checkout payment_recorded payment_warning simple_sale direct_reply required_payment_exit permanent_stock_loss simple_tools prior_reply limited quote_matches grants current_warning declared_risk order_key order_refused price_figure ask_next reserved msgs_free remaining_sends gate_due interview send_cancel_notice can_model forbids_message decline_now due cart_total basket_price currency_ok send allowed stopped basket_ok check_duties deferred_offer keep_group foresee call drop open_groups keep_gap as_if message_evidence note_reply order_question direct_result send_allowed display_row verify_lines gate due current_supply_reply check_duties evidence_line read_shape same_listing replacement_required basket_effect act observe mark_gone withdrawn'''.split()))
    graph={}
    before,after=v.base(),v.variant(arm)
    assert v.c.info(after)['sha256']==PIN
    for key,text in [('before',before),('after',after)]:
        with patch.multiple(original.indexer,FIELDS=fields,METHODS=methods):
            idx=original.indexer.index(text)
        idx['fields']={k:x for k,x in idx['fields'].items() if x}
        idx['methods']={k:x for k,x in idx['methods'].items() if x['definitions']}
        tree=ast.parse(text)
        classes={x.name:[ast.unparse(b) for b in x.bases] for x in tree.body if isinstance(x,ast.ClassDef)}
        graph[key]=dict(**v.c.info(text),classes=classes,env=nested_environment(tree),methods=idx['methods'],fields=idx['fields'])
    old,new=map(original.members,(before,after))
    assert old.keys()<=new.keys()
    graph['changed']=sorted(k for k in old if old[k]!=new[k])
    graph['added']=sorted(new.keys()-old.keys())
    graph['unchanged']=len(old)-len(graph['changed'])
    graph['introduced_state']=sorted(graph['after']['fields'].keys()-graph['before']['fields'].keys())
    assert graph['before']['classes']==graph['after']['classes']
    return graph


if __name__=='__main__':
    import json
    print(json.dumps(graph(),sort_keys=True,default=sorted,indent=2))
