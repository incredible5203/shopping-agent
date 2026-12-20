"""Build the cross-family ledger, current dependency slice and public source summary."""
import json,sys,lzma
from pathlib import Path
from unittest.mock import patch
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants39 import *
D=Path(sys.argv[1]).resolve()
def read(path):return json.loads(path.read_bytes())
def dump(name,d):(OUT/name).write_text(json.dumps(d,indent=1,sort_keys=True)+'\n')
def competition():
    roster=['fork4','train','jasmine','Markety','A-PlusPlus']
    def selection(d):
        return [dict((k,v) for k,v in q.items() if k not in ('miner_hotkey','eliminated_at')) for q in d['qualifiers'] if q['agent_name'] in roster]
    if len(sys.argv)>2:
        live=Path(sys.argv[2])
        d=read(live/'refresh.json')
        dump('race60.json',dict(at='2026-12-20T11:30:58Z',endpoint='https://api.oroagents.com/v1/public/races/current',
             sha256=sha((live/'refresh.json').read_bytes()),race=d['race'],selection=selection(d),filter=roster,
             history=[{k:v for k,v in r.items() if k in ('race_number','suite_id','winner_agent_name','winner_score','qualifier_count')} for r in read(live/'history.json')['races']]))
    snap=read(OUT/'race60.json')
    rows=[]
    for n in (57,58,59,60):
        d=read(D/f'official/race{n}.json') if n<60 else snap
        race=d['race']
        qs=selection(d) if n<60 else d['selection']
        for name in roster:
            m=[q for q in qs if q['agent_name']==name]
            assert len(m)<=1
            q=m[0] if m else {}
            window=q.get('window') or [{}]
            rows.append(dict(race=n,visible=len(d['qualifiers']) if n<60 else race['qualifier_count'],winner=race['winner_agent_name'],name=name,
                listed=int(bool(m)),version=q.get('version_number'),id=q.get('agent_version_id'),qualifying=q.get('qualifying_score'),raw=q.get('race_score'),
                raw_rank=window[0].get('rank'),anchor=window[0].get('anchor'),overall=q.get('weighted_score'),rank=q.get('race_rank')))
    write('competition.csv',rows)
def handoff():
    rows=[]
    for user,folder,file in [('fork2_v48','fork2','results_earlier'),('fork2_v73','fork2','results_snapshot'),('fork4_v58','fork4','results_snapshot'),('fork5_v14','fork5','results_earlier'),('fork5_v38','fork5','results_snapshot'),('v38_bypass','fork5','f_ends'),('v38_nine','fork5','f_all'),('draft_reference','reference','results_snapshot')]:
        for r in read(D/f'iso/{folder}/work/{file}.json'):
            f=r['final'] or {}
            end=f.get('decision','open') if isinstance(f,dict) else f.split()[0]
            rows.append(dict(source=user,case=r['scenario'],stub=r['stub'],grade=int(r['grade'] in (1,'PASS')),reason=r['reason'],end=end,steps=r['steps'],contacts=r['messages'],calls=r['model_calls']))
    write('handoff.csv',rows)
    good={r['source']:{t['case']:t for t in rows if t['stub']=='good' and t['source']==r['source']} for r in rows}
    assert [sum(t['grade'] for t in g.values()) for g in good.values()]==[4,4,16,0,0,14,23,18]
    cases=read(D/'problem_pack/scenarios.json')['scenarios']
    write('coverage.csv',[dict(case=s['id'],format=s['title'],constraints=' / '.join(s['covers']),steps=s['max_steps'],messages=s['message_budget'],lines=len(s['requirements']['lines']),
          **{key:('pass' if g[s['id']]['grade'] else g[s['id']]['end']) for key,g in good.items()}) for s in cases])
def deps():
    sys.path.insert(0,str(OUT.parent/'v38'))
    import exercise38 as rel,related38 as related
    tool=rel.t.c.observe3
    with patch.object(tool,'pin',lambda:dict(build=rel.read('../../agent_v38.json')['build_commit'],sha256=rel.SHA,bytes=rel.SIZE)),patch.object(tool,'SOURCE',BASE.encode()):
        graph=tool.dependencies()
    assert len(graph['functions'])==1138
    groups=dict(related.FUNCTIONS)
    groups.update(
        roles='split_ends choice_pair closing_pair ending_modes terminal_signal ending_args ends_with run work',
        dialogue='ready_to_ask interview question_rounds message_width last_width lane_pick old_tail ask_next next_question compose send hear_answer hear quiet_reply check_heard keep_negation unmix_heard take_heard entry_item store_form give_up drop_chatter settle settle_one go_single reorder_lane answered_label retire_offkey told_about _same_property _names',
        receipts='order_view order_signature delivered_answer approval_barred consent_question affirmative keep_receipt prove_duties pause_order approval_context invalidate_terms gate_step simple_permission',
        risk='settle_request account ask_models read_request act check_cart carry_out bare_finish last_resort decline_now')
    related.FUNCTIONS=groups
    (OUT/'related.csv').write_text(related.functions(graph))
    (OUT/'dependencies.json.xz').write_bytes(lzma.compress(json.dumps(graph,sort_keys=True).encode(),preset=2))
    print(len(graph['functions']),len(graph['fields']))
if __name__=='__main__':competition();handoff();deps()
