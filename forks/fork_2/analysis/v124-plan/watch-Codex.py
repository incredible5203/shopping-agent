"""Trace selected source lines of the exact request, seller effects and competing writers."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
X=runpy.run_path(str(K/'entry-Codex.py'))
R,E=X['R'],X['E']
def run(pair,case):
    obj=pair[0];track=[];prior={}
    names='agent_main run read_tools read_request read_items read_process keep_messages request_scope first_moves ready_to_ask interview send call_reply gate note_reply record_spending apply_instruction approval_context approval_hold purchase_duty_hold refusal_stands reply_holds check_cart act note_cart purchase_hold finish bare_finish end_episode'.split()
    attrs='msg_limit msg_used reserve held step process price_hold scheduled_cap pay_term mandate checkout_permission cart_at cart_seen_at pending_write checkout_pending checkout_quote_pending cart_pause delivery_turn refused_baskets gate_msgs checkout_terms'.split()
    keys='ask tp ban au lim affirmative msg yes cur eligible q qry w src tn ev hd approval'.split()
    def trace(f,event,v):
        if event not in ('line','return','call'):return trace
        name=f.f_code.co_name
        if name not in names or f.f_globals is not obj.agent_main.__globals__:return
        if event=='line'and name not in ('interview','note_reply','apply_instruction','record_spending','purchase_hold','approval_hold','request_scope','call_reply','purchase_duty_hold'):return trace
        loc=f.f_locals
        state=vars(loc['self'])if 'self'in loc else{}
        values={k:repr(state[k])[:280]for k in attrs if k in state}
        if name in ('note_reply','apply_instruction','approval_hold'):
            values.update({'local.'+k:repr(loc[k])[:200]for k in keys if k in loc})
        change={k:x for k,x in values.items()if x!=prior.get(k)}
        last=prior.get('line')
        if event!='line'or change:
            track.append([name,event,f.f_lineno,last,change,repr(v)[:180]if event=='return'else''])
        prior.update(values)
        prior['line']=f.f_lineno
        if event=='return':
            for k in keys:prior.pop('local.'+k,None)
        return trace
    sys.settrace(trace)
    try:out=R['X']['run'](pair,case,'live')
    finally:sys.settrace(None)
    assert track[0][:2]==['agent_main','call']and track[-1][:2]==['agent_main','return']
    return json.loads(E['pack'](out)),track
def main(q,out,*arms):
    d=X['original']('orders')
    paths={}
    examples=['limited/implicit/503','limited/scheduled/503','prior/scheduled/503','explicit/scheduled/502',
              'prior/implicit/503','yes/implicit/502','wait/implicit/503','seller/implicit/503',
              'failed/implicit/503','explicit/implicit/504','prior/implicit/0','explicit/scheduled/504']
    for arm in ('base',*arms):
        pair=R['load'](q,arm)
        for tag in examples:
            name,route,amount=tag.split('/')
            key=f'{name}/{route}/pump/delta/{amount}'
            case=d['inputs'][key]
            val,path=run(pair,case)
            bare=json.loads(E['pack'](R['X']['run'](pair,case,'live')))
            assert val==bare,(arm,key)
            if arm=='base':assert val==d['rows']['combined'][key]
            paths[arm+'/'+tag]=dict(key=key,lines=path,observed=val)
            print(arm,tag,val['errors'],val['charge'],len(val['prompts']),flush=True)
    E['save'](out,'watch',paths,dict(n=len(paths),programs={a:json.loads((q/'meta.json').read_text())[a]for a in ('base',*arms)}))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
