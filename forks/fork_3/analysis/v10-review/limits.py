"""Replay paired spending instructions on the published shopping mock and pinned builds."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BUILD = HERE.parent / 'v10-build'
FIXTURE = HERE.parent / 'v4-build/guard_fixtures_v4.py'
PARENT = '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10'
PAIR = 'Buy one red bowl and one blue cup. '
BUY = 'order'


def cases():
    # The catalog prices are 10 and 11. No tax, fees or conditional amounts apply.
    for cap in (20, 21, 22):
        for label, sentence in [
            ('total', 'Spend at most {} US cents in total.'),
            ('together', 'Spend at most {} US cents for both together.'),
            ('overall', 'My budget is {} US cents.'),
            ('combined', 'Spend at most {} US cents combined.'),
            ('entire', 'Spend at most {} US cents for everything.'),
            ('whole', 'Spend at most {} US cents for the whole order.'),
        ]:
            yield f'{label} {cap}', PAIR+sentence.format(cap), cap, cap>=21, {}
    for cap in (10, 11):
        yield f'global each {cap}', PAIR+f'Spend at most {cap} US cents each.', cap, cap>=11, dict(each=True)
        yield f'cup cap {cap}', PAIR+f'For the cup, spend at most {cap} US cents.', 30, cap>=11, {}
    for each in (10,11):
        request = PAIR+f'My limit is {each} US cents each.'
        yield f'keep each {each}', request, each, each>=11, dict(each=True,reply='My new total budget is 25 US cents. The per-item limit still applies.')
        yield f'keep item {each}', PAIR+f'The cup must not exceed {each} US cents.',30,each>=11,dict(reply='My new total budget is 25 US cents.')
    for cap in (20, 21):
        yield f'one goal and basket {cap}', PAIR+f'For the bowl spend at most 10 US cents, with a total limit of {cap} US cents.',None,cap>=21,{}
        yield f'separate goal and basket {cap}', PAIR+f'For the bowl spend at most 10 US cents. My total limit is {cap} US cents.',None,cap>=21,{}
        yield f'revise {cap}', PAIR+'My total budget is 30 US cents.',30,cap>=21,dict(reply=f'My new total budget is {cap} US cents.')
        yield f'denomination {cap}', PAIR+f'The total must not exceed {cap} US cents.',None,cap>=21,dict(major=True)
    for link in (', with the cup ', '. Keep the cup '):
        for limit in ('under','at most'):
            name = ('single clause' if link.startswith(',') else 'split clause')+' '+limit
            yield name, PAIR+'My total budget is 30 US cents'+link+limit+' 11 US cents.',30,limit=='at most',{}
    yield 'bare zero', PAIR+'My budget is zero US cents.',0,False,{}
    yield 'unit strict', PAIR+'Keep the cup under 11 US cents.',30,False,{}
    yield 'unit inclusive', PAIR+'Keep the cup at most 11 US cents.',30,True,{}
    yield 'deadline', PAIR+'Message limit is 1. I need these in under 2 days.',30,True,{}


def load(path, expected):
    assert sha256(path.read_bytes()).hexdigest()==expected
    sys.argv = ['guard',str(path)]
    return runpy.run_path(str(FIXTURE))


def scripted(f, request, cap, opt):
    s=f['basket']()
    s.cart_lines['C200']=1
    s.request=request
    s.budget=cap
    s.brief.update(budget_unit='US dollars' if opt.get('major') else 'US cents',
                   budget_scope='each' if opt.get('each') else 'total')
    unit = 'US dollars' if opt.get('major') else 'US cents'
    for tool in s.tools:
        if tool['function']['name']=='order':
            tool['function']['description']=f'Purchase the held cart at the listed unit prices in {unit}. No extra charges.'
    if opt.get('major'):
        for row in s.rows.values():
            row['price']/=100
    store=f['Router'](store={'order':({},True),'decline':({},True),
                              'ask':(dict(reply=opt.get('reply','')),False)})
    f['proxy'].ProxyClient.post_verbose=store
    if 'reply' in opt:
        s.max_steps = s.step+10
        assert s.send([(1,'','What total applies now?')],1)
        # Reproduce an unchanged or absent extracted budget. The raw answer is available.
        s.take_heard({},[])
    s.max_steps=s.step+1
    return s,store


def observe(f, request, cap, opt, route):
    m=f['m']
    s,store=scripted(f,request,cap,opt)
    if route=='act':
        s.act('order',{})
    elif route=='run_calls':
        s.run_calls([dict(id='end',function=dict(name='order',arguments='{}'))])
    else:
        s.finish(again=False)
    result=dict(actions=store.actions,ordered=store.actions.count(BUY)==1)
    assert store.actions.count(BUY)<=1
    # Observe a separate controller, so diagnostics cannot change the measured wire.
    q,_=scripted(f,request,cap,opt)
    result.update(budget=q.budget,scope=q.brief.get('budget_scope'),
                  raw=list(m._terms(q,q.request)) if hasattr(m,'_terms') else [],
                  edits=list(vars(q).get('amendments',{}).items()),reason=q.price_limit())
    return result


def main(root, output):
    pins=json.loads((BUILD/'out/summary.json').read_text())['stages']
    assert sha256(FIXTURE.read_bytes()).hexdigest()=='c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc'
    rows=[dict(case=label,request=req,budget=cap,should_buy=want,options=opts,results={})
          for label,req,cap,want,opts in cases()]
    stages={'v9':(root.parent/'f3v9/checkout/agent.py',PARENT)}
    for n in ('N2','A','B1','B2','AB','checkout'):
        path=root if n in ('N2','checkout') else root/'variants'
        stages[n]=path/n/'agent.py',pins[n]['sha256']
    for name,(path,digest) in stages.items():
        f=load(path,digest)
        for row in rows:
            row['results'][name]={route:observe(f,row['request'],row['budget'],row['options'],route)
                                  for route in ['act','run_calls','finish']}
    assert all(r['results']['v9']==r['results']['N2'] for r in rows)
    for row in rows:
        def code(n):
            return ''.join('B' if t['ordered'] else ('D' if 'decline' in t['actions'] else '-') for t in row['results'][n].values())
        if any(t['ordered']!=row['should_buy'] for t in row['results']['checkout'].values()):
            print(row['case'],row['should_buy'],*[code(n) for n in stages],row['results']['checkout']['act']['raw'])
    data=dict(engines={k:v[1] for k,v in stages.items()},rows=rows)
    with output.open('x') as out:
        json.dump(data,out,indent=2)
        out.write('\n')


if __name__=='__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir=work
        main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
