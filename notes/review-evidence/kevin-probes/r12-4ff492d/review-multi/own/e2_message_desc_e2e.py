"""End to end: an ordinary message-tool paraphrase classified 'read' by v15 effect()."""
import sys, os, json, importlib.util
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
os.environ.setdefault('ORO_PRIVATE_ROOT','/work/_tensor/oro/private/oro')
os.environ['PROBE_AGENT']='/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py'
import h7 as h
AGENTS={'v15':'/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py','v14':'/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/own/old/agent_v14.py',
        'M1v13':'/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py'}
Q='Buy one widget within 100 credits. Ask for my approval before buying.'
def c(approval=True):
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'},
        duties=[h.approval_duty('Ask for my approval before buying')] if approval else [])
for desc in ['Send a short message to the shopper.','Sends a message to the shopper.','Use this tool to send a message to the shopper.','Lets you ask the shopper a question.','Post a message to the user and get their response.']:
    for tag,path in AGENTS.items():
        for approval in (True,False):
            tools=h.plain_tools(); tools[2]['function']['description']=desc
            w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',35,colour='red')],Q if approval else 'Buy one widget within 100 credits.',tools=tools)
            r=h.run(path,w,c(approval),fake_clock=True,watchdog=30)
            ep=[(e.get('outcome'),e.get('error_class'),str(e.get('reason') or e.get('detail') or '')[:80]) for e in r.events if e.get('event') in ('episode','blocked')]
            print(f'{tag:5s} approval={approval!s:5s} fin={w.finished} buys={w.purchases} steps={len(w.calls)} msgs={len(w.messages)} infer={len(r.proxy.requests)} esc={r.error} last={ep[-2:]} | {desc}')
