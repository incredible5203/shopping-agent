"""Map the exact frozen source and its consumers, including shared-state reads and writes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
import exercise38, related38
def build():
    tool=exercise38.t.c.observe3
    with patch.object(tool,'pin',lambda:dict(build=rel.read('../../agent_v40.json')['build_commit'],sha256=rel.SHA,bytes=rel.SIZE)),patch.object(tool,'SOURCE',BASE.encode()):
        d=tool.dependencies()
    groups=defaultdict(list)
    with (J/'related.csv').open() as f:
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
