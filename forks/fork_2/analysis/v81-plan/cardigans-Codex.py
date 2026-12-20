"""Reproduce the only historical matrix change with the original 20 decisions and both quantity readers."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
M=runpy.run_path(str(A/'v29-plan/matrix-Codex.py'))
C=M['C']
F=C['J']
def evaluate(q):
    rows={}
    for arm in ('v80','b','s',T['flags']):
        p=q/f'arms/{arm}.py'
        assert p.read_text()==T['build'](arm)
        raw=F['A']['extra'](F['F']['load'](str(p)))
        rows[arm]={k:C['project'](F['R']['normalize'](dict(v,cost=0),True))for k,v in raw.items()}
    assert rows['v80']==rows['b']and rows['s']==rows[T['flags']]
    before,after=rows['v80'],rows[T['flags']]
    result=M['compare'](after,before)
    assert result==json.loads((q/'retained-bsqwch/history/matrix.json').read_bytes())['arms'][T['flags']]['changes']['extra_initial'],result
    for k,v in before.items():
        w=after[k]
        if k not in result['gains']:
            assert v==w
            continue
        assert v['charge']==2200 and v['buy']==1 and not w['charge']and not w['buy']
        assert w['state']=='declined' and not w['errors']and w['steps']<=v['steps']
        assert (w['edits'],w['cart'])==((0,{})if k.startswith('Browse')else (1,v['cart']))
    return dict(control=before,scope=after,effect=result)
if __name__=='__main__':print(json.dumps(evaluate(Path(sys.argv[1])),indent=1))
