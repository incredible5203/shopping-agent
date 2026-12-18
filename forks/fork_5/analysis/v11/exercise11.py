"""Exercise the selected file on the original histories with fresh transport responses."""
import argparse
import contextlib
import csv
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'v11-plan')]
import build11 as build
import base11 as baseline
import panel11, stores11, edges11
from base11 import ex, prior, d, p, m
from panel11 import FINAL

SOURCES = ('agent.py','dist/agent.py','agent_v11.py')
PANELS = tuple(panel11.GROUPS)
NEW = ('checkout','contrasts','observations','independent')
SUITES = ex.SUITES + PANELS + NEW

def load(code):
    agent = ex.load(code)
    allowed = set(json.loads((HERE/'allowlist.json').read_bytes())['models'])
    assert {agent.LIGHT,agent.HEAVY,agent.SPARE} <= allowed
    assert agent._Limits().spend_hard == .048855
    return agent

def legacy(k,code):
    with patch.object(ex.build,'source',lambda _:code),patch.object(ex.build,'SHA',build.SHA):
        actual = ex.exercise(k,'agent.py')
        if k == 'additional':
            expected = dict(baseline.read('../v10/additional.json'),sha256=build.SHA)
            assert d.e.normalized(actual) == expected
        return actual

def observations(a):
    with (baseline.HERE/'questions.csv').open() as stream:
        cases = {r['task']:r for r in csv.DictReader(stream)}
    out = {}
    for c,t in baseline.inputs():
        key = c['task']
        if key not in cases:
            continue
        r = cases[key]
        q = p.setup(a,c)
        panel11.set_duty(a,c,q,'literal')
        before = {}
        for shop,i,act,obs in p.replay(c,t):
            name = act['name']
            if name in ('find_goods','detail_product','contrast_products'):
                q.absorb(q.unspelled(name,obs))
            if name == 'put_quantity' and shop.cart != before:
                before = dict(shop.cart)
                q.cart_lines = dict(before)
                q.cart_at = i
                q.cart_view = None
            if name == 'trolley_contents':
                q.cart_view = obs
                q.cart_seen_at = i
            if name == 'contact_customer':
                if i == int(r['turn']):
                    q.env.step = i-1
                    q.msg_used = shop.messages-1
                    text = act['args']['note_text']
                    assert text == r['message']
                    values = [q.approval_context(),q.simple_permission(text),q.quote_matches(text,False),q.quote_matches(text,True)]
                    assert list(map(int,values)) == [int(r[k]) for k in ('guide',FINAL,'quote','price')],key
                    out[key] = values
                    break
                q.bind_field(obs,('order',''))
    assert len(out) == len(cases) == 137
    return out

def contrasts(a):
    data = baseline.read('edges.json.xz')
    checks = {}
    for name in ('prompt','proposal','revision'):
        cases = data[name][FINAL]
        if name == 'prompt':
            rows = {k:edges11.guide(a,key,flag=='1') for k in cases for key,flag in [k.split('/')]}
        elif name == 'revision':
            rows = {k:edges11.revision(a,k) for k in cases}
        else:
            c = next(c for c in p.panel.schedule() if c['mode']=='specified' and len(list(m.proposed(c)))==2 and len(c['lines'])==1)
            ids = list(m.proposed(c))[1][1]
            rows = {k:edges11.advisory(a,c,ids,k) for k in cases}
        compare(name,rows,cases)
        checks[name] = dict(matched=len(rows),digest=prior.digest(rows))
    return checks

def compare(k,actual,expected):
    data = d.e.normalized(actual)
    assert set(data)==set(expected),k
    for key,v in data.items():
        ref = expected[key]
        if v != ref:
            raise AssertionError((k,key,[f for f in set(v)|set(ref) if v.get(f)!=ref.get(f)]))
    return dict(sha256=build.SHA,matched=len(data),digest=prior.digest(data))

def checkout(a):
    cases = baseline.read('stores.json.xz')[FINAL]
    assert set(cases) == set(stores11.CASES) and len(cases) == 80
    actual = {k:stores11.test(a,k) for k in cases}
    skips = {}
    for k,micro in (('two-left',4000),('two-sold',4000),('late',7000)):
        # The shared reserve guard now precedes the proposal's quote check.
        skipped = ['quote_matches',1,0,micro,'True']
        expected = cases[k]['methods']
        assert expected.count(skipped)==1 and skipped not in actual[k]['methods']
        expected.remove(skipped)
        skips[k] = skipped
    return dict(compare('checkout',actual,cases), skipped_checks=skips)

def exercise(k,target):
    code = build.source(target)
    if k in ex.SUITES:
        return legacy(k,code)
    if k in PANELS:
        with patch.object(panel11,'trial',lambda _:code),contextlib.redirect_stdout(io.StringIO()):
            _,_,rows = panel11.group((FINAL,k))
        return compare(k,rows,baseline.read('panel.json.xz')[k][FINAL])
    a = load(code)
    if k == 'checkout':
        return checkout(a)
    if k == 'contrasts':
        return dict(sha256=build.SHA,checks=contrasts(a))
    if k == 'observations':
        return dict(sha256=build.SHA,questions=observations(a))
    if k == 'independent':
        import extra11
        return extra11.run(a)
    raise ValueError(k)

if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument('suite',choices=SUITES)
    parser.add_argument('--source',choices=SOURCES,default='agent.py')
    args = parser.parse_args()
    print(baseline.encode(exercise(args.suite,args.source)),end='')
