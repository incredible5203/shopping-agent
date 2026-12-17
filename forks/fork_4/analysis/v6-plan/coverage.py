"""Measure branch exposure in fixed prior prefixes without reading past a changed request."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import experiments as exp
sys.path.insert(0,str(exp.HERE.parent/'v5-plan'))
import history
from variants import digest


def count(path, recordings):
    a=history.tape.load(path)
    ref,cases=history.records(recordings)
    hits=Counter()
    events=Counter()
    affected=Counter()
    paid=Counter()
    runs=[]
    old_act=a.Runtime.act
    old_quiet=a.Heron.quiet
    old_reply=a.Heron.message_evidence
    old_request=a.Heron.read_request

    def request(q):
        result=old_request(q)
        hits['brief']+=1
        hits['shared_terminal']+=int(bool(q.buy_tool) and q.buy_tool==q.roles.get('refuse'))
        hits['end_duty']+=int(any(p['when']=='end' for p in q.process))
        hits['order_duty']+=int(any(p['when']=='order' for p in q.process))
        return result

    def act(q,name,args):
        buy=q.is_buy(name,args)
        result=old_act(q,name,args)
        if buy and result is not None:
            hits['purchases_sent']+=1
            if not result.get('finished'):
                hits['unfinished_purchase']+=1
                hits['hold_captured']+=int(q.stale_order==q.cart_lines)
        return result

    def quiet(q,name,args):
        before=q.is_refuse(name,args)
        out=old_quiet(q,name,args)
        hits['quiet']+=1
        if before and not q.is_refuse(name,out):
            hits['refuse_selector_lost']+=1
        return out

    def evidence(q,text,obs):
        hits['shopper_reply']+=1
        if isinstance(obs,dict) and 'correction' in obs:
            hits['correction']+=1
        result=old_reply(q,text,obs)
        hits['secondary_stop']+=int(hasattr(q,'cancel_at'))
        hits['end_message']+=int(q.gate_stage=='end')
        return result

    a.Runtime.act=act
    a.Heron.quiet=quiet
    a.Heron.message_evidence=evidence
    a.Heron.read_request=request
    for key,args in cases.items():
        hits.clear()
        record=history.tape.run(a,*args)
        assert record==ref[key]['trial']
        runs.append(record)
        events.update(hits)
        unique=[k for k,n in hits.items() if n]
        affected.update(unique)
        if ref[key]['logged']['original_credit']:
            paid.update(unique)
    assert len(runs)==74
    names=set(events)|{'refuse_selector_lost','correction','hold_captured'}
    return dict(digest=digest(runs),episodes=len(runs),observations={
        k:dict(events=events[k],episodes=affected[k],originally_credited=paid[k]) for k in sorted(names)})


def run(recordings):
    data={}
    with tempfile.TemporaryDirectory(dir=exp.layout.TMP) as tmp:
        for name in ('v5','FctDR','FcsDR','FcmDR','FmDR'):
            path=exp.write(tmp,name)
            data[name]=dict(**exp.describe(name),exposure=count(path,recordings))
    assert data['v5']['exposure']==data['FctDR']['exposure']==data['FcsDR']['exposure']==data['FcmDR']['exposure']==data['FmDR']['exposure']
    return data


if __name__=='__main__':
    assert __debug__
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
