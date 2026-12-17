"""Public approval, fallback, cancellation and reserve checks on a given SHA-256."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

BASE = Path(__file__).resolve().parents[2]
READ = BASE / 'v12-review/property/probe.py'
assert __debug__ and sha256(READ.read_bytes()).hexdigest() == 'bd3980c998fb2f7abbd4657f21143247a4322cb56aec63d89602f5b7f31352ce'
legacy = runpy.run_path(str(READ))
source = runpy.run_path(str(legacy['REFERENCE']))
assert legacy['digest'](source['FIXTURE']) == source['PIN']
api = runpy.run_path(str(source['FIXTURE']))
old = runpy.run_path(str(BASE/'v11-review/endings/read.py'))
load = runpy.run_path(str(BASE/'v11-build/independent/probe.py'))['load']


def neighbors():
    for key, text, want in [
        ('wait', 'Please wait.', 'stop'),
        ('veto', 'Do not buy.', 'stop'),
        ('deny_permission', 'I deny approval.', 'stop'),
        ('refuse_permission', 'I refuse permission.', 'stop'),
        ('bare_close', 'Decline the request.', 'decline'),
        ('negative_close', 'No. Do not cancel my order.', 'stop'),
        ('unrelated_close', 'No. Cancel my previous order.', 'stop'),
        ('dormant_cancel', 'Yes, if the vase is blue. Otherwise please cancel my order.', 'checkout'),
        ('wait_after_yes', 'Yes. Please hold off.', 'stop'),
        ('cancel', 'Please cancel my order now.', 'decline'),
        ('cancel_different', 'Cancel the previous order.', 'stop'),
        ('negated', 'Yes. Do not cancel my order.', 'checkout'),
        ('silent_unknown', 'Yes, if the vase is glazed. Otherwise decline the order.', 'stop'),
        ('scoped_unknown', 'Yes, if the vase is glazed. If you cannot verify my approval, decline the order.', 'decline'),
        ('wrong_color', 'Yes, if the vase is red. Otherwise decline the order.', 'decline'),
        ('right_color', 'Yes, if the vase is blue. Otherwise decline the order.', 'checkout'),
        ('wrong_cap', 'Yes, only if the total is below 42 cents. Otherwise decline the order.', 'decline'),
        ('right_cap', 'Yes, if the total is at most 42 cents. Otherwise decline the order.', 'checkout'),
        ('blocked_denial', 'Yes, if the vase is red. Do not decline the order.', 'stop'),
        ('unrelated', 'Yes, if the vase is red. If the bowl is chipped, decline the order.', 'stop'),
        ('other_missing', 'Yes, if the vase is glazed. If the listing does not state the size, decline the order.', 'stop'),
        ('other_contradiction', 'Yes, if the vase is red. If the vase does not have the size I require, decline the order.', 'stop'),
        ('other_amount', 'Yes, if the vase is red. If delivery costs over 100 cents, decline the order.', 'stop'),
        ('unconditional', 'No. Do not order. Please wait.', 'stop'),
        ('denial', 'No.', 'stop'),
    ]:
        yield key, dict(reply=text, wanted=want)


def matrices(m):
    # The mock has one held, matching product, no uncertainty or independent reason to decline.
    for reason, text, expected in [('yes','Yes.', 'checkout'), ('no','No.', 'stop'),
                ('cancel','No. Cancel my order.', 'decline'),
                ('required','Yes, if the vase is red. Otherwise decline the order.', 'decline')]:
        for steps in range(1,5):
            for messages in range(4):
                c,wire = api['case'](m,approval=True,steps=steps,reply=text)
                c.rows['VS-823']['properties'] = dict(color='blue')
                c.msg_limit=messages
                api['run'](c)
                events = [a['name'] for a in wire]
                wanted = [] if steps < 2 or not messages else ['contact'] + ([] if expected=='stop' else [expected])
                assert len(wire)<=steps and c.msg_used<=messages
                yield f'{reason}_{steps}_{messages}', dict(wire=events,wanted=wanted,matches=events==wanted)


def duties(m):
    # The notification is an independent duty. Its presence does not by itself
    # permit closing after a failed property condition or an instruction to wait.
    for key, text, close in [('cancel','Cancel my order.',True),
                      ('wait','No. Please wait.',False),
                      ('condition','Yes, if the vase is red.',False),
                      ('alternate','Yes, if the vase is red. Otherwise decline my order.',True)]:
        for steps in (2,3,4):
            c,wire = api['case'](m,approval=True,end=True,steps=steps,reply=text)
            c.rows['VS-823']['properties'] = dict(color='blue')
            old['two_duties'](c)
            api['run'](c)
            want = ['contact']
            if steps>=3 and close:
                want += ['contact','decline']
            events = [a['name'] for a in wire]
            assert c.msg_used<=2 and len(wire)<=steps
            messages = [a['args']['text'] for a in wire if a['name']=='contact']
            words = [old['APPROVE']]+([old['NOTICE']] if len(want)==3 else [])
            yield f'{key}_{steps}',dict(wire=wire,wanted=want,matches=events==want and messages==words)
    for key, rule, expected in [('approval','If you cannot verify my approval, decline my order.', ['decline']),
                           ('product','If the vase is broken, decline my order.', []),
                           ('conditional','If I say no, decline the request.', [])]:
        c,wire=api['case'](m,query='Buy a vase. '+rule, approval=True)
        c.msg_limit=0
        api['run'](c)
        yield key,dict(wire=wire,wanted=expected,matches=[a['name'] for a in wire]==expected)


def routes(m):
    for key, text, close in [('cancel','Cancel my order.',True),
                  ('wait','Please wait.',False),('unknown','Yes, if the vase is glazed.',False)]:
        c,wire = api['case'](m,approval=True,end=True,steps=4,reply=text)
        c.rows['VS-823']['properties'] = dict(color='blue')
        old['two_duties'](c)
        c.finish(again=True)
        api['run'](c,method='refuse')
        want = ['contact','contact','decline'] if close else ['contact']
        yield key,dict(wire=wire,wanted=want,matches=[a['name'] for a in wire]==want)
    for key, query, expected in [('cancel_read','Cancel this request.', []),
                          ('continue','Buy one vase.', ['browse']),
                          ('negated','Do not cancel my order. Buy one vase.', ['browse'])]:
        c,wire=api['case'](m,query=query,read=api['tool']('browse','Find listings.'))
        c.act('browse',{})
        yield key,dict(wire=wire,wanted=expected,matches=[a['name'] for a in wire]==expected)


def run(path,pin):
    assert legacy['digest'](path)==pin
    m,digest=load(path)
    assert digest==pin
    groups={}
    for group, items in [('property',legacy['cases'](source)), ('neighbor',neighbors())]:
        rows = {}
        for key, inputs in items:
            out,_=legacy['exercise'](path, m, api, **inputs)
            rows[key]=dict(matches=out['matches'], wanted=inputs['wanted'], wire=out['wire'])
        groups[group]=rows
    groups['matrix']=dict(matrices(m))
    groups['routes']=dict(routes(m))
    groups['duties']=dict(duties(m))
    groups['old']={}
    for key, expected, config in old['cases']():
        row=old['measure'](api,m,key,expected,config)
        groups['old'][key]=dict(matches=row.pop('pass_control'),**row)
    assert legacy['digest'](path)==pin
    return dict(sha256=pin, passed={k:sum(r['matches'] for r in v.values()) for k,v in groups.items()},
                failed={k:[i for i,r in v.items() if not r['matches']] for k,v in groups.items()},
                groups=groups)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2]),indent=2,sort_keys=True))
