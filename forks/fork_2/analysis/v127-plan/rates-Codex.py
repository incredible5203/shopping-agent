"""Vary only fixture-supplied accounting detail. Never estimate an unreported split for deployment."""
from pathlib import Path
from collections import Counter
import runpy,sys,inspect,json,zipfile
K=Path(__file__).resolve().parent
X=runpy.run_path(str(K/'cost-Codex.py'))
R,E,N=X['R'],X['E'],X['N']
def scenario(fraction):
    text=inspect.getsource(R['accounting'])
    marker='                t.result=types.SimpleNamespace'
    assert text.count(marker)==1
    extra=("                usage['cost_details']=dict(upstream_inference_prompt_cost=usage['cost']*"+str(fraction)+
              ",upstream_inference_completions_cost=usage['cost']*(1-"+str(fraction)+"))\n")
    env=dict(R)
    exec(compile(text.replace(marker,extra+marker),'tariff-transport','exec'),env)
    return env['accounting']()
def main(q,z):
    rows={};by={}
    with zipfile.ZipFile(N['archive'])as archive:
        for panel in ('tariffs','validation'):
            d=N['rows'](archive,'final/'+panel)
            targets=d['rows']['base']|d['rows']['combined']
            keys=[k for k in sorted(targets)if targets[k]['errors']]
            negatives=[k for k in sorted(targets)if not d['inputs'][k]['positive']and k.endswith('/0.005')]
            lower=[k.rsplit('/',1)[0]+'/0.00015' for k in keys[::4]]
            cases=keys+negatives[::max(1,len(negatives)//12)]+lower
            assert len(set(cases))==len(cases)
            for fraction in (None,0.1,0.5,0.9):
                label=panel+'/'+str(fraction)
                run=R['accounting']()if fraction is None else scenario(fraction)
                pair=R['load'](q,'base')
                out=rows[label]={}
                stats=by[label]=Counter()
                for key in cases:
                    c=d['inputs'][key]
                    ref=targets[key]
                    result=out[key]=json.loads(E['pack'](run(pair,c,'live')))
                    if fraction is None:assert result==ref
                    a=result['account']
                    assert a['charged']<=a['cap']and len(result['messages'])<=c['count']and len(result['actions'])<=c['cap']
                    stats.update(n=1,correct=int(not result['errors']),gain=int(bool(ref['errors'])and not result['errors']),
                          lost=int(not ref['errors']and bool(result['errors'])),wrong=int(bool(result['charge'])and not c['positive']),
                          micro=round(a['charged']*1e6),invocations=a['invocations'])
                print(label,stats,flush=True)
    E['save'](z,'rates',rows,dict(by=by,program=json.loads((q/'meta.json').read_bytes())['base']))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
