"""Trace selected writes, veto propagation and the exact payment check on physical episodes."""
from pathlib import Path
import runpy,sys,json,lzma
from collections import Counter
J=Path(__file__).resolve().parent
L=runpy.run_path(str(J/'limits-Codex.py'))
R,S,D,B,X,T,pack,sha,read=[L[k]for k in ('R','S','D','B','X','T','pack','sha','read')]
fields='msg_used msg_limit cart_at cart_seen_at pending_write checkout_quote_pending checkout_quote_start pay_term cart_rule delivery_turn delivery_term mandate total_told cart_lines payment_receipt total_due free_due duty_limit turn_block checkout_blocked held_call condition_stop scheduled_cap card_ok loop_calls step'.split()
def probe(q,n):
    p=q/'arms'/(n+'.py')
    assert T['meta'](p.read_text())==read(J/'candidates-Codex.json')[n]
    pair=R['N']['H']['FIX']['load'](str(p))
    cls=pair[0].Loom
    out={}
    def snapshot(ep):
        state=vars(ep)
        return {k:state[k] for k in fields if k in state}|dict(matched=bool(state.get('free_seen')and state.get('free_seen')is state.get('payment_receipt')))
    def wrap(name):
        original=getattr(cls,name)
        def observed(ep,*args,**kwargs):
            before=json.loads(pack(snapshot(ep)))
            v=original(ep,*args,**kwargs)
            after=json.loads(pack(snapshot(ep)))
            changes={k:[before.get(k),after.get(k)]for k in sorted(before.keys()|after.keys())if before.get(k)!=after.get(k)}
            if changes or name in ('purchase_hold','cap_stop','quiet'):
                item=dict(call=name,at=ep.step,changes=changes)
                if name in ('purchase_hold','cap_stop','quiet'):item.update(result=v,state=after)
                if name=='cap_stop':item['reason']=args[0]
                if name=='note_reply':item['text']=args[3]
                if name=='checkout_observed':item['seen']=args[1]
                stream.append(item)
            return v
        setattr(cls,name,observed)
    for name in ('note_reply','purchase_hold','cap_stop','quiet','checkout_observed','act','answer_turn'):wrap(name)
    for g,(m,cases)in tables.items():
        labels=dict(stress='zero paid increase missing conflicting quote-approve quote-withdraw',extension='delivered later_price one_short lost_label both_true free_first fee_bool',held='fee_revision',limits='fee-1 fee_release-1 quote_release-1 delivered-1 fee0')[g].split()
        for tag in labels:
            k=next(k for k,c in cases.items()if c['policy']==tag and c['shape']=='kit'and c['route']=='direct'and c['sparse'] and c['mode']=='set')
            c=cases[k]
            stream=[]
            t=D['M']['visit'](m,pair,c)
            b=reference[g]['base95']
            assert t==reference[g][n].get(k,b[k])
            out[g+'/'+k]=dict(actions=[v['role']for v in t['actions']],reply=c['answers'],end=t['result'],calls=stream)
    W=S['W']
    for label in ('quoted','approve','agree'):
        for diff in (-1,0):
            stream=[]
            row=W['play'](pair,3,'pay',diff,0,label)
            key=label+'/lines3/pay/delta'+str(diff)+'/fee0'
            assert row==outdoor[key]
            out['outdoor/'+key]=dict(models=row['models'],reason=row['reason'],bills=row['bills'],calls=stream)
    return out
if __name__=='__main__':
    q=Path(sys.argv[1])
    f=J/'trace-terms-Codex.json.xz'
    if '--check'not in sys.argv:
        tables=B['decks']()|dict(limits=(R['visit'],L['cases']()))
        reference=D['unpack'](J/'limits-Codex.json.xz')
        data={}
        for n in ('base95','guard96'):
            outdoor=D['unpack'](J/'outdoor-Codex.json.xz')['base95']if n=='base95'else D['unpack'](q/'outdoor-guard96.xz')
            data[n]=probe(q,n)
        f.write_bytes(lzma.compress(pack(data),preset=3))
    data=D['unpack'](f)
    assert data['base95'].keys()==data['guard96'].keys()
    report={}
    for n,r in data.items():
        report[n]={}
        for k,v in r.items():
            report[n][k]=dict(changes=Counter(x for e in v['calls']for x in e['changes']),
                reasons=[e['result']for e in v['calls']if e['call']=='purchase_hold'],
                stop=[[e['reason'],bool(e['result'])]for e in v['calls']if e['call']=='cap_stop'],
                requests=len(v.get('models',[])),paid=v.get('end',{}).get('paid',v.get('bills')))
    rec=dict(archive=sha(f.read_bytes()),results=report)
    if '--check'not in sys.argv:f.with_suffix('').write_text(json.dumps(rec,sort_keys=True,indent=1)+'\n')
    assert rec==read(f.with_suffix(''))
    print(len(report['base95']))
