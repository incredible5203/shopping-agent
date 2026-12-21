"""Map the exact frozen source and its consumers, including shared-state reads and writes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial50 import *
import exercise38, related38
def build():
    tool=exercise38.t.c.observe3
    with patch.object(tool,'pin',lambda:dict(build=rel.read('../../agent_v49.json')['build_commit'],sha256=rel.SHA,bytes=rel.SIZE)),patch.object(tool,'SOURCE',BASE.encode()):
        d=tool.dependencies()
    groups=defaultdict(list)
    with (YY/'related.csv').open() as f:
        for r in csv.DictReader(f):
            v=r['method'].split('.')[-1]
            if v not in groups[r['stage']]:groups[r['stage']].append(v)
    groups['retry']='_state next_question lane_pick message_width ask_next compose send spoken hear hear_answer check_heard settle settle_one go_single rest_of_list spare_message twin_reask old_tail interview_summary last_width recheck_due'.split()
    groups['authority']='reply_pushes revise_total delivered_answer consent_question explicit_duties pause_order order_signature keep_messages approval_barred gate_key approval_context approval_due gate_step step_needs_reply no_steps'.split()
    groups['answer-state']='_words _spelled _names give_up set_lanes answered_label last_width list_candidates spare_message name_parts drop_chatter go_single rest_of_list'.split()
    groups['budget']='msgs_free late_question duty_keeps_message ask_late leave_room page_limits settle_request account tail turn_open'.split()
    groups['joint']='stated_fit value_fit eligible_price states_needs note_offer_change code_swap fill_short_cart order_basket due_finish last_resort place_order gate_change invalidate_terms refresh_before_pay'.split()
    groups['contact']='explicit_duties read_forbidden keep_messages duties approval_barred gate_msgs contact_words send interview ready_to_ask message_args read_items end_episode'.split()
    groups['handoff']='read_on code_unmix ask_shape named_ids states_all tool_done reserve_view gate_due ask call read_plan settle decide read_request quoted_total approval_step follow_link quiet_reply note_cart unmix_heard'.split()
    groups['extraction']='_fact_block _failed _says _count _items hear hear_tail quiet_reply spoken check_heard drop_chatter keep_negation unmix_heard take_heard entry_item store_form told_about give_up set_lanes'.split()
    groups['decisions']='property_conflict stated_fit eligible_price prepare_cart basket_issue reconsider_edit carry_out recheck_due order_basket keep_receipt prove_duties turn_open ending_gate'.split()
    groups['dual']='set_lanes question_rounds lane_spent next_question lane_pick send ask_next hear hear_answer take_heard settle settle_one twin_partners twin_reask reorder_lane old_tail rest_of_list spare_message go_single'.split()
    groups['withdrawal']='_state read_limits read_forbidden explicit_duties read_items reply_pushes contact_words note_seen result_fields delivered_answer send spoken hear_answer give_up told_about take_heard call act message_args forbids_message tell_total decline_notice report_steps'.split()
    groups['lifetime']='pause_order order_signature gate_key gate_due available_now duties keep_receipt report_steps gate refresh_before_pay is_buy is_refuse act dispatch_issue order_basket place_order ending_gate decline_now finish turn_open end_episode'.split()
    groups['new condition']='note_seen delivered_answer contact_words result_fields read_limits explicit_duties process_step approval_due approval_step keep_messages take_heard hear_answer told_about dispatch_issue'.split()
    groups['grant']='send gate gate_step gate_act say_once affirmative consent_question quote_matches keep_receipt prove_duties approval_context approval_barred approval_due report_steps told_total gate_message gate_change'.split()
    groups['validity']='order_signature gate_key gate_due available_now invalidate_terms offer_matches refresh_before_pay order_basket dispatch_issue act ending_gate decline_now finish turn_open purchase_refused'.split()
    groups['selected field']='_words _names _spelled plan_lanes adopt_labels key_table lane_pick go_single next_question ask_next send spoken hear_answer take_heard settle settle_one told_about give_up rest_of_list spare_message question_rounds'.split()
    groups['catalog conflict']='_fact_block _words _spelled _names set_lanes read_items read_request read_limits plan_lanes hear hear_answer unmix_heard take_heard check_heard told_about property_conflict stated_fit eligible_price prepare_cart basket_issue order_basket'.split()
    groups['later approval']='note_seen contact_words delivered_answer result_fields approval_due gate_due keep_messages order_signature keep_receipt report_steps gate refresh_before_pay is_buy dispatch_issue act ending_gate end_episode'.split()
    groups['offer evidence']='read_request read_items price_key price_figure buyable sold_out price_of item_number named_ids stated_fit states_needs field_issue property_conflict eligible_price value_fit'.split()
    groups['coverage']='opening_search change_any more_pages pick_pages read_shape reshape_call carry_out turn_open search_note page_limits rows_of records_in ident unreliable_cart'.split()
    groups['cart proof']='reconsider_edit cart_ids basket_issue check_cart order_basket proven_basket prepare_cart order_signature keep_receipt report_steps gate refresh_before_pay is_buy dispatch_issue act ending_gate end_episode'.split()
    groups['restriction']='act result_fields delivered_answer note_seen explicit_duties process_step approval_turn approval_due approval_step keep_messages gate_key order_signature gate_due keep_receipt prove_duties dispatch_issue order_basket decline_now end_episode'.split()
    groups['correction']='send spoken hear check_heard hear_answer take_heard entry_item store_form give_up _same_property told_about needs_now dropped_words dropped_changes drop_need next_question stated_fit states_needs note_offer_change invalidate_terms'.split()
    groups['inventory type']='identify rows_of records_in nested_records ident unreliable_cart sold_out buyable order_view item_number property_conflict carry_out value_fit eligible_price reconsider_edit basket_issue order_basket'.split()
    groups['answer revision']='send spoken hear check_heard hear_answer take_heard settle settle_one give_up store_form told_about answered_label needs_now permission_due note_seen dropped_words late_question revise_total keep_receipt'.split()
    groups['repeat and stop']='next_question ask_next ready_to_ask message_args spoken send note_seen delivered_answer explicit_duties keep_messages approval_due approval_barred keep_receipt gate_due purchase_pending dispatch_issue order_basket decline_now end_episode'.split()
    groups['answer provenance']='message_args send spoken delivered_answer hear check_heard hear_answer take_heard settle_one store_form told_about answered_label give_up needs_now states_needs stated_fit property_conflict prepare_cart order_basket'.split()
    groups['authority recovery']='note_seen pause_order keep_messages duties step_needs_reply approval_context approval_due approval_step gate_due order_signature gate_key quote_matches keep_receipt report_steps refresh_before_pay dispatch_issue ending_gate'.split()
    groups['alternate offer']='opening_search more_pages change_any rows_of ident absorb carry_out unreliable_cart property_conflict buyable states_needs named_ids eligible_price item_number price_of reconsider_edit cart_learned basket_issue order_basket'.split()
    groups['spend and ending']='rushed no_steps ask late_question spare_message question_rounds msgs_free turn_open tail page_limits reserve_view check_cart gate_change decline_now end_episode'.split()
    groups['short contact']='explicit_duties turn_open turns ready_to_ask shopper_first interview widen widen_singly fill_facts plan_lanes set_lanes question_rounds next_question send hear_answer dispatch_issue order_basket finish end_episode'.split()
    names={f.split('.')[-1] for f in d['functions']}
    groups={g:' '.join(f for f in ts if f in names) for g,ts in groups.items()}
    with patch.object(related38,'FUNCTIONS',groups):
        text=related38.functions(d)
    return d,text
if __name__=='__main__':
    assert __debug__
    d,text=build()
    assert len(d['functions'])==1138
    print(len(d['functions']),len(d['fields']),len(text.splitlines())-1)
    (HERE/'dependencies.json.xz').write_bytes(lzma.compress(json.dumps(d,sort_keys=True).encode()))
    (HERE/'related.csv').write_text(text)
