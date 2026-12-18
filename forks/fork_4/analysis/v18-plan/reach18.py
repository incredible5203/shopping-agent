"""Inspect actual callers and duty allocation before the last historical contact. Never extend a tape."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import paths18 as h
from anatomy18 import ARM, PIN, v


def measure(path,paid):
    agent=h.p.tape.load(path)
    act,run=agent.Runtime.act,h.p.tape.run
    contacts=[]
    covers=Counter()
    def observe(*args):
        seen=[]
        contacts.append(seen)
        result=run(*args)
        if result['stop']:
            covers['boundaries']+=1
        return result
    def track(q,name,args):
        if name!=q.ask_tool:
            return act(q,name,args)
        frames=[]
        frame=sys._getframe(1)
        while frame and len(frames)<8:
            if frame.f_locals.get('self') is q and frame.f_code.co_name!='act':
                frames.append(frame.f_code.co_name)
            frame=frame.f_back
        del frame
        pending=list(q.due('choose'))
        row=dict(caller=frames,room=q.msg_limit-q.msg_used,free=q.msgs_free(),stage=q.gate_stage,
                 reserved=q.reserved(),held=q.held,items=len(q.items),rows=len(q.rows),before=len(q.step_rows),
                 fields=len(list(q.choice_due())),due=len(pending),order=q.remaining_sends('order'),
                 end=q.remaining_sends('end'),duties=len(q.process),tools=len(q.tools))
        result=act(q,name,args)
        if result is not None:
            contacts[-1].append(row)
            covers['contacts']+=1
            if row['stage']=='choose':
                covers['choice']+=1
            if row['due'] and row['room']==1:
                covers['last_pending']+=1
            if getattr(q,'offer_subject',None) or getattr(q,'choice_ceiling',None) or getattr(q,'notice_phase',None):
                covers['activated']+=1
        return result
    with patch.object(agent.Runtime,'act',track),patch.object(h.p.tape,'run',observe):
        summary=h.p.replay(paid,agent,'v6')['summary']
    assert len(contacts)==summary['replayed']==74
    callers=Counter('/'.join(x['caller'][:3]) for group in contacts for x in group)
    selected=[items for items in contacts if any(x['due'] and x['room']==1 for x in items)]
    return dict(counts=covers,callers=callers,selected=selected,summary=summary)


def compare():
    old=v.HERE.parent/'v9-plan'
    sys.path.insert(0,str(old))
    import preserve9 as c
    trace=runpy.run_path(str(c.b.p.PREV/'trace.py'))['trace']
    report={}
    for arm in ('base','RFTE',ARM):
        raw=trace(v.write(arm))
        if arm=='base':
            base=raw
        assert base['post_attempt']==raw['post_attempt']
        deltas={}
        for k,r in raw['execution'].items():
            b=base['execution'][k]
            if b!=r:
                before=b['methods'].copy()
                before['CartGate.direct_result']+=1
                assert r==dict(b,methods=before)
                deltas[k]=before['CartGate.direct_result']
        report[arm]=dict(sha256=raw['sha256'],extra_direct_read=deltas)
    return report


if __name__=='__main__':
    data=[measure(v.write(k),Path(sys.argv[1]).resolve()) for k in ('base',ARM)]
    assert data[0]==data[1]
    print(json.dumps(dict(**data[0],trace=compare(),base=v.PIN,trial=PIN),sort_keys=True,indent=2))
