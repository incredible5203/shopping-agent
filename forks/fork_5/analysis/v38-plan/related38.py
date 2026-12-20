"""Readable dependency slices and residual counts. The full graph is stored separately."""
import csv,io

FUNCTIONS={
 'intent':'read_request plan_lanes plan_prompt read_limits field_requests collect_fields bind_field invalidate_terms late_match ask_brief read_budget revise_total reply_pushes needs_now ask_next settle',
 'store':'judge_store probe_shelf ask_shape note_view judge_rows record_of key_table table_of twins not_stated other_property unspelled _folded_keys _fold_twins _join_twins _restore item_number need_evidence buyable sold_out price_of item_ids names_item category_key owns kind_fault',
 'selection':'page_limits search_note opening_search tools_kept offered call_reply parse_call reshape_call first_look answer_known cap_keys cap_group unsaid_args read_shape query_is_new carry_out step_reach store_reach more_pages paging pick_pages note_read price_sorted tally_order read_on cheaper_read',
 'cost':'turn_open end_episode approval_step turns act note_seen dispatch_issue tail',
 'cart':'reconsider_edit unreliable_cart note_cart cart_writes fill_empty_cart fill_short_cart early_line due_finish proven_basket stated_fit eligible_price states_needs stated_basket value_fit order_basket stand_by_basket code_swap named_ids property_conflict note_offer_change replacements take_fit order_view basket_cost link_plan cart_ids',
 'review':'gate_key approval_due approved_note quote_matches field_issue basket_issue check_key check_cart check_prompt judged_check code_checks judged_hold _fact_block',
 'settlement':'finish ending_gate approval_context gate verify_echo refresh_before_pay place_order purchase_refused reply_notes'}
def functions(graph):
    f=graph['functions']
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('stage method lines incoming outgoing reads writes mutations'.split())
    for stage,group in FUNCTIONS.items():
        for method in group.split():
            refs=[k for k in f if k.split('.')[-1]==method]
            assert refs,method
            for name in sorted(refs):
                v=f[name]
                table.writerow([stage,name,'-'.join(map(str,v['lines'])),
                               *[' '.join(v.get(a,[])) for a in ('callers','calls','read','write','mutate')]])
    return buf.getvalue()

def summarize(coverage):
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    statuses=sorted({s for pair in coverage.values() for r in ('before','after') for s in pair[r]['outcomes']})
    table.writerow(['panel','side','cases',*statuses,'changed_actions','changed_requests','steps','contacts','requests','peak_micro'])
    for group,pair in coverage.items():
        for side in ('before','after'):
            r=pair[side]
            assert sum(r['outcomes'].values())==r['n']
            table.writerow([group,side,r['n'],*[r['outcomes'].get(s,0) for s in statuses],
                pair['actions'],pair['requests'],*[r.get(k,'') for k in ('steps','contacts','requests','peak')]])
    return buf.getvalue()
