"""Reapply the action profiler to the frozen control. Check actual customer statements on the paired trial."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).parent
N=J.parent/'v79-plan'
def run(q):
    source=(N/'repeats-Codex.py').read_text()
    for before,after in [("c['use']('v78')","c['use']('v79')"),('13750','13388'),
        ("{r['scenario']+'/'+r['stub']:r for r in json.loads((q/'pack-nrac.json').read_bytes())}","json.loads((q/'basket-v79.json').read_bytes())")]:
        assert source.count(before)==1
        source=source.replace(before,after)
    env={'__name__':'trace'}
    exec(compile(source,'<v79 trace positions>','exec'),env)
    trace=env['run'](q)
    (q/'repeats.json').write_text(json.dumps(trace,sort_keys=True))
    print(trace['summary'],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]).parent)
