"""Measure whether the new receipt checks can run inside earlier exact replay prefixes."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate12 as v
from anatomy12 import ARM, PIN
import history8

def audit(path, paid):
    p=history8.p
    a=p.tape.load(path)
    act=a.Runtime.act
    members=Counter()
    observations=[]
    def record(q, name, args):
        order=name==q.buy_tool and q.is_buy(name,args)
        if order:
            checks={'four_tools':len(q.tools)==4, 'one_contact_budget':q.msg_limit==1,
                    'one_contact_used':q.msg_used==1, 'one_line':len(q.cart_lines)==1,
                    'one_requested':len(q.items)==1, 'two_prior_actions':len(q.step_rows)==2,
                    'edit_then_ask':[r[3] for r in q.step_rows]==[q.cart_tool,q.ask_tool],
                    'separate_end':name!=q.roles.get('refuse'), 'empty_arguments':args=={},
                    'consent':bool(q.consent), 'one_use':bool(getattr(q,'_once',False)),
                    'marker':getattr(q,'retry_at',None) is not None, 'two_steps_left':q.left()>=2}
        data=act(q,name,args)
        if order and data is not None:
            observations.append((checks,bool(data.get('finished'))))
        return data
    monitor=sys.monitoring
    token=monitor.COVERAGE_ID
    def enter(code,offset):
        members[code.co_name]+=1
    monitor.use_tool_id(token,'v12 receipt reach')
    names=['simple_tools','payment_recorded','simple_sale','payment_warning','stale_checkout','declared_risk','current_warning']
    try:
        monitor.register_callback(token,monitor.events.PY_START,enter)
        for key in names:
            monitor.set_local_events(token,getattr(a.Heron,key).__code__,monitor.events.PY_START)
        with patch.object(a.Runtime,'act',record):
            result=p.replay(paid,a,'v6')
    finally:
        monitor.register_callback(token,monitor.events.PY_START,None)
        for key in names:
            monitor.set_local_events(token,getattr(a.Heron,key).__code__,0)
        monitor.free_tool_id(token)
    assert result['summary']==v.c.read(v.HERE.parent/'v11-build/out/history-source.json')['summary']
    report={}
    for group, rows in [('all',observations),('nonterminal',[(r,e) for r,e in observations if not e])]:
        report[group]=dict(attempts=len(rows),satisfied={k:sum(r[k] for r,_ in rows) for k in rows[0][0]})
    assert report['all']['attempts']==82 and report['nonterminal']['attempts']==26
    return dict(sha256=a.source_digest,summary=result['summary'],hits={k:members[k] for k in names},**report)

if __name__=='__main__':
    paid=Path(sys.argv[1]).resolve()
    out=audit(v.write(ARM),paid)
    assert out['sha256']==PIN
    print(json.dumps(out,sort_keys=True,indent=2))
