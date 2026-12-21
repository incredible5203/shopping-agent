"""Re-run the selected bytes and frozen baseline against the pre-existing customer contracts."""
from pathlib import Path
from collections import Counter
import runpy,sys,json
from multiprocessing import get_context
J=Path(__file__).resolve().parent
P=J.parent/'v92-plan'
G=runpy.run_path(str(P/'dialogue-Codex.py'))
pack,sha=G['pack'],G['sha']
arms=('base91','terms92')
names=('studio','new','scope','field','paper','currency','wording')
def run(job):G['execute'](job)
def check(q,name):
    module,cases=G['cases'](name)
    spec=P/f'dialogue-{name}-Codex.json'
    summary=json.loads(spec.read_bytes())
    archive=spec.with_suffix('.json.xz')
    assert summary['archive']==sha(archive.read_bytes()) and summary['inputs']==sha(pack(cases))
    data=G['unpack'](archive)
    prior=G['control'](name)or data['base']
    report={}
    for arm in arms:
        rows=prior|data['delta'][arm]
        ref=summary['results'][arm]
        if q!=J:
            observed=json.loads((q/f'{name}-{arm}.json').read_bytes())
            assert rows==observed
        assert rows.keys()==cases.keys()and sha(pack(rows))==ref['digest']
        total=Counter()
        for k,r in rows.items():
            c=cases[k]
            if name=='studio':
                metrics,errors=module['inspect'](c,r)
                total.update(metrics)
            elif name=='paper':
                errors,metrics=G['L']['inspect'](c,r)
                total.update(metrics)
                total.update(visits=1)
            else:
                errors=module['issues'](c,r)
                total.update(visits=1,correct=int(not errors),steps=r['effort']['steps'],contacts=len(r['contacts']))
            old=prior[k]
            assert r['contacts']==old['contacts']and r['local']==old['local']
            assert all(v<=old['effort'][f]for f,v in r['effort'].items())
            if r['actions']!=old['actions']:
                assert not errors
                if old['result']==r['result']:
                    assert name=='currency'and k.startswith('explicit-stop/linked/')
                    assert [a['role']for a in old['actions']]==['ask','ask','cart','cart','open','open','refuse']
                    assert [a['role']for a in r['actions']]==['ask','ask','cart','cart','refuse']
                    total.update(shorter=1)
                    continue
                assert old['result']['paid']>0 and not r['result']['paid']
                assert old['result']['cart']==r['result']['cart']and old['result']['writes']==r['result']['writes']
                total.update(prevented=1)
            elif r!=old:total.update(internal=1)
        assert total['correct']==ref['groups']['all']['correct']
        assert total['prevented']==ref['groups']['all']['gains']
        assert total['internal']+total['prevented']+total['shorter']==ref['groups']['all']['changed']
        if name=='studio':
            assert total['legal']==608 and total['billed']==128 and total['incompatible']==8
        report[arm]=dict(totals=total,digest=ref['digest'],program=ref['program'])
        print(name,arm,total['visits'],total['correct'],total['prevented'],flush=True)
    return report
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J:
        with get_context('fork').Pool(4,maxtasksperchild=1)as pool:
            pool.map(run,[(n,arm,q)for n in names for arm in arms],chunksize=1)
    result={name:check(q,name)for name in names}
    output=q/'contracts-Codex.json'
    if q==J:assert json.loads(output.read_bytes())==result
    else:output.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
