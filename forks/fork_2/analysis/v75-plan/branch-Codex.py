"""Isolate the exit decision and compare the old dispatch harness with synthetic state changes."""
import json,sys,runpy
from pathlib import Path
B=runpy.run_path('forks/fork_2/analysis/v28-build/dispatch-Codex.py')
F=B['F']
reason='the current checkout has no required shopper consent'
def probe(pair,case):
    shop=F['Store'](F['LIB']['CARDS'],replies=[])
    e=F['episode'](*pair,shop,[],steps=24)
    e.msg_limit=2
    e.msg_used=1 if case=='contact' else 2
    e.asked=True
    e.ready_to_ask=lambda:False
    e.trim=lambda:None
    e.context=lambda:([],[])
    e.loop_calls=0
    e.process=[{'when':'end'}]if case=='duty'else []
    e.pending_write=case=='write'
    e.env.kept=int(case=='reserved')
    e.checkout_pending={'p':1}if case=='stock'else {}
    e.checkout_quote_pending=case=='quote'
    e.order_events=[1]if case=='event'else []
    name=e.role('ask' if case=='other'else 'buy')
    e.think=lambda *a,**kw:{'tool_calls':[dict(id=str(n),function=dict(name=name,arguments='{}'))for n in range(2 if case=='batch'else 1)]}
    def answer(*a):
        e.held_call=reason if case!='unrelated' else 'stock'
        if case!='absent':e.checkout_blocked=reason if case!='stale' else ''
    e.answer_turn=answer
    if case=='ambiguous':e.is_refuse=lambda *a:False
    called=[]
    e.decline_now=lambda value:called.append(value)
    e.turns(1,1)
    return bool(called)
def run(path):
    pair=F['load'](str(path))
    try:B['check_loop'](pair)
    except AttributeError as ex:
        assert path.stem in ('s','a') and 'checkout_blocked'in str(ex)
        return {'rejected':str(ex)}
    return {key:probe(pair,key) for key in 'eligible contact duty write reserved stock quote event other batch absent stale unrelated ambiguous'.split()}
if __name__=='__main__':
    root=Path(sys.argv[1])
    print(json.dumps({arm:run(root/'arms'/(arm+'.py')) for arm in sys.argv[2:]},sort_keys=True))
