"""Replay the released candidate on the selected schedules, using the original control evidence."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'v12-plan')]
import build12 as build
import verify12 as plan
import independent
from verify12 import SELECTED, base, check

SOURCES = ('agent.py','dist/agent.py','agent_v12.py')
HISTORY = 'history-'+SELECTED+'.json'

def load(code):
    a=check.load(code)
    allowed=set(json.loads((HERE/'allowlist.json').read_bytes())['models'])
    assert {a.LIGHT,a.HEAVY,a.SPARE} == {
        'anthropic/claude-haiku-5.5','anthropic/claude-sonnet-5.5','openai/gpt-6-luna'} <= allowed
    assert a._Limits().spend_hard == .048855
    return a

def compare(key,current,expected):
    if current==expected:
        return
    if isinstance(current,dict) and isinstance(expected,dict):
        assert current.keys()==expected.keys(),(key,current.keys()^expected.keys())
        for k,r in current.items():
            compare(key+'/'+k,r,expected[k])
    else:
        raise AssertionError((key,str(current)[:350],str(expected)[:350]))

def test(pair):
    target,key=pair
    code=build.source(target)
    kind,_,label=key.partition('/')
    if kind=='study':
        with patch.object(plan.study,'variant',lambda _:code):
            _,rows=plan.study.study(SELECTED)
        compare(key,rows,plan.read('study.json.xz')[SELECTED])
    elif kind=='panel':
        with patch.object(plan.panels,'variant',lambda _:code):
            _,_,rows=plan.panels.panel((SELECTED,label))
        compare(key,rows,plan.read('panels.json.xz')[label][SELECTED])
    elif kind=='history':
        with patch.object(plan.history,'variant',lambda _:code):
            _,rows=plan.history.history((SELECTED,label))
        expected=plan.read(HISTORY)[label]
        assert rows['matched']==expected['matched']
        if not rows['matched']:
            assert rows==expected,(label,rows)
    elif kind=='independent':
        rows=independent.evidence(code)
    elif kind in ('projection','tail'):
        with patch.object(plan.projection,'variant',lambda arm:code if arm==SELECTED else plan.control.CONTROL.decode()):
            if kind=='projection':
                rows=plan.projection.study()
                compare(key,rows,plan.read('projection.json'))
            else:
                rows=plan.projection.independent_tail()
                expected=plan.read('tail.json')
                # independent_tail verifies the old public record with the candidate hash rebound.
                expected['digests']['previous']=rows['digests']['previous']
                compare(key,rows,expected)
    else:
        raise AssertionError(key)
    print('Checked',key,flush=True)
    return key,rows

def run(target,workers):
    code=build.source(target)
    load(code)
    studies=plan.read('study.json.xz')
    panels=plan.read('panels.json.xz')
    ref=plan.read(HISTORY)
    assert set(ref)==set(check.ex.SUITES)-{'terms'}
    tasks=['study','history/restored','tail','projection','history/panel','history/earlier',
           'history/stores','independent']
    tasks += ['panel/'+k for k in sorted(panels,key=lambda k:-len(panels[k][SELECTED]))]
    tasks += ['history/'+k for k in ref if 'history/'+k not in tasks]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results=dict(pool.map(test,[(target,k) for k in tasks]))
    studies[SELECTED]=results['study']
    for k in panels:
        panels[k][SELECTED]=results['panel/'+k]
    plan.validate(studies,panels)
    effects,summary=plan.tables(studies,panels)
    assert effects==(plan.HERE/'effects.csv').read_text() and summary==plan.read('summary.json')
    history={k:results['history/'+k] for k in ref}
    assert {k for k,v in history.items() if not v['matched']}=={'earlier','edges'}
    data=dict(sha256=build.SHA,reference=build.PREVIOUS,trial=plan.read('inventory.json')['sha256'],
              pairs=summary['pairs'],effects=base.sha(effects.encode()),history=history,
              projections=results['projection']['counts'],tail=results['tail'],
              study={k:len(rows) for k,rows in results['study'].items()},
              schedules={k:len(v[SELECTED]) for k,v in panels.items()},
              digests={k:base.prior.digest(v) for k,v in results.items()})
    return {'behavior.json':data,'independent.json':results['independent']}

def replay(target,workers,write=False):
    for name,value in run(target,workers).items():
        raw=base.encode(value)
        if write:
            assert target=='dist/agent.py'
            (HERE/name).write_text(raw)
        assert raw==(HERE/name).read_text(),name
    print('Reproduced',target,build.SHA)

if __name__=='__main__':
    assert __debug__
    arg=argparse.ArgumentParser()
    arg.add_argument('--source',choices=SOURCES,default='agent_v12.py')
    arg.add_argument('--workers',type=int,default=4)
    arg.add_argument('--write',action='store_true')
    args=arg.parse_args()
    replay(args.source,args.workers,args.write)
