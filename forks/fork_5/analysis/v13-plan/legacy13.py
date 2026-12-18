"""Reproduce the two independent historical losses during refinement."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core13 import *
from variants13 import variant,PREFINAL,INTERMEDIATE,STRICT,FINAL
def run():
    data={}
    for arm in ('v12',PREFINAL,INTERMEDIATE,STRICT,FINAL):
        code=variant(arm)
        a=ex.load(code)
        rows=[]
        def watch(f,ev,val):
            if ev=='return' and f.f_code.co_filename=='<plan>' and f.f_code.co_name=='quote_matches':
                x=f.f_locals
                rows.append(dict(text=x['question'],codes=sorted(x['codes']),unit=x['unit'],matched=val))
        old=sys.getprofile()
        try:
            sys.setprofile(watch)
            legacy=check.d.e.check.trials.run(a,'full','yes')
        finally:sys.setprofile(old)
        with patch.object(plan.history,'variant',lambda _:code):
            _,prior=plan.history.history((SELECTED,'additional'))
        assert legacy['actions']==['put','contact','pay' if arm in ('v12',FINAL) else 'leave']
        assert prior['matched']==(arm not in (PREFINAL,INTERMEDIATE))
        data[arm]=dict(trace=rows,legacy=legacy,additional=prior)
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    write('legacy.json',run())
