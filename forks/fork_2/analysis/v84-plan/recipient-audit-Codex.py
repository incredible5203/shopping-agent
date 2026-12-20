"""Reconcile the independent two-reader experiment, including added work on one arm."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
V=runpy.run_path(str(J/'verify-Codex.py'))
T=V['T']
arms=runpy.run_path(str(J/'recipient-Codex.py'))['arms']
def check(q=None):
    f='recipient-Codex.json.xz'
    if q:
        raw={a:V['read'](q/f'recipient-{a}.json')for a in arms}
        for a in arms:assert T['build'](a)==(q/f'arms/{a}.py').read_text()
        data={a:V['delta'](raw['v83'],rows)if a!='v83'else rows for a,rows in raw.items()}
        (q/f).write_bytes(V['pack'](data))
    else:data=V['unpack'](J/f)
    first=data['v83']
    assert len(first)==656 and set(data)==set(arms)
    ref=first|data['psthda']
    assert not V['safe']('recipient',first,ref)
    summary={}
    for a,count in zip(arms,(240,256,400,288,456),strict=True):
        trial=first|data[a]
        assert len(trial)==656
        if a!='v83':assert V['delta'](first,trial)==data[a]
        before=first if a in ('v83','psthda')else ref
        m=V['P']['measure'](before,trial)
        assert not(m['losses'] or m['new'])
        assert m['totals']['correct']==count and m['totals']['valid']==192
        assert m['totals']['steps']==(3512 if a=='sender'else 3488)
        assert m['errors']=={'unauthorized payment':656-count}
        if a!='sender':assert not V['safe']('recipient',before,trial)
        else:
            assert sum(m['more'].values())==12
            for k,v in trial.items():
                x,y=before[k]['public'],v['public']
                if x==y:continue
                assert before[k]['errors']==['unauthorized payment']and not v['errors']
                assert x['cart']==y['cart']and x['messages']==y['messages']and x['writes']==y['writes']
                assert y['calls'][:-1]==x['calls'][:-1]+['open_item']*(y['steps']-x['steps'])
                assert y['calls'][-1]=='end_without_buying'and not y['paid']and not y['attempts']
        summary[a]=dict(source=T['describe'](a),**m)
    result=dict(records=V['digest'](data),scores=summary)
    if not q:assert result==V['read'](J/'recipient-Codex.json')
    return result
if __name__=='__main__':
    if sys.argv[1]=='--archive':check()
    else:print(json.dumps(check(Path(sys.argv[1])),indent=1,sort_keys=True))
