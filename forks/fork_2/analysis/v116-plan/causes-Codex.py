"""Trace v115 authorization errors and passing controls with original histories, actions and receipts."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,functools
K=Path(__file__).resolve().parent
D=K.parent/'v111-plan'
B=K.parent/'v115-build'
R=runpy.run_path(str(D/'revisions-Codex.py'))
api,pack,sha,load=[R[x]for x in ('api','pack','sha','load')]
def watch(pair):
    methods='note_reply record_spending purchase_hold purchase_duty_hold approval_hold spending_hold act check_payment_scope refusal_stands refresh_checkout'.split()
    fields='msg_used step cart_at cart_seen_at pending_write checkout_quote_pending pay_term swap_at delivery_turn delivery_term copy_left free_due duty_limit total_due personal_stop held_grant mandate cart_pause cart_cancelled cancelled_order reply_failed checkout_permission scheduled_cap approval_due grant_note waived_swap waived_grant resumed_at initial_read shopper_words order_events process deferred_orders refused_baskets approval_context_at last_proposal renew_limit fixed_at cart_rule'.split()
    cls=pair[0].Loom
    events=[]
    def snapshot(s):
        return json.loads(json.dumps({k:vars(s)[k]for k in fields if k in vars(s)},sort_keys=True,default=str))
    def wrap(name,f):
        @functools.wraps(f)
        def record(s,*args,**kwargs):
            e=dict(method=name,line=f.__code__.co_firstlineno,step=s.step,before=snapshot(s))
            if name in ('note_reply','act'):e['args']=json.loads(json.dumps(args,default=str))
            events.append(e)
            v=f(s,*args,**kwargs)
            e.update(after=snapshot(s),end=s.step,span=len(events))
            if v is None or isinstance(v,(str,bool)):e['answer']=v
            return v
        return record
    for name in methods:setattr(cls,name,wrap(name,getattr(cls,name)))
    return events
def main(out):
    path=B.parents[1]/'agent_v115.py'
    study=load(B/'combined-Codex.json.xz')
    assert sha(path.read_bytes())==study['programs']['selected']['sha256']
    pair=api('office')['FIX']['load'](str(path))
    events=watch(pair)
    groups=R['U']['groups']()
    assert groups==study['inputs']
    histories={};tally=Counter()
    for n,by in study['base'].items():
        taken=set()
        for key,row in sorted((by|study['delta']['selected'][n]).items()):
            label=key.split('/')[0]
            if not row['errors']and label in taken:continue
            if not row['errors']:taken.add(label)
            c=groups[n][key]
            events.clear()
            visit=json.loads(pack(api(n)['visit'](pair,c)))
            assert R['profile'](n,c,visit)==row
            tag=n+'/'+label+'/'+(','.join(row['errors'])or'pass')
            tally[tag]+=1
            histories[n+'/'+key]=dict(events=list(events),input=c,visit=visit,errors=row['errors'])
    assert sum(bool(r['errors'])for r in histories.values())==40
    print(len(histories),'histories',flush=True)
    sys.argv.append('--duty')
    test=runpy.run_path(str(K.parent/'v50-plan/contact-Codex.py'))
    pair=test['S']['F']['load'](str(path))
    events=watch(pair)
    deck=load(B/'constraints-Codex.json.xz')
    results={}
    for key,c in deck['inputs'].items():
        w=c['words']
        test['play'].__globals__.update(CODE='c-39de4',COST=1129,FEE=c['fee'],ASK='May I '+c['verb']+'?',
            CAP='Do not check out if the cost exceeds '+str(c['cap'])+' US cents.',APPROVAL=w if c['permit']else 'Unused approval')
        events.clear()
        visit=test['play'](pair,16,c['initial'],1800,w,False)
        assert json.loads(pack(visit))==deck['rows']['selected'][key],key
        results[key]=dict(events=list(events),input=c,visit=visit)
    raw=lzma.compress(pack(dict(product=histories,compound=results)),preset=3)
    (out/'causes-Codex.json.xz').write_bytes(raw)
    (out/'causes-Codex.json').write_text(json.dumps(dict(program=study['programs']['selected'],archive=sha(raw),product=len(histories),compound=len(results),by=tally),indent=1,sort_keys=True)+'\n')
    print(len(results),'compound histories')
if __name__=='__main__':main(Path(sys.argv[1]))
