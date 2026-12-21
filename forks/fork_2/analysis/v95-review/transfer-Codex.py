"""Cost and interaction test of the selected v95 edit rules on an isolated v96 copy."""
from pathlib import Path
from multiprocessing import get_context
import runpy,sys
A=Path(__file__).resolve().parent
B=runpy.run_path(str(A/'followup-Codex.py'))
T,H,D,sha,pack=[B[k]for k in ('T','H','D','sha','pack')]
J=A.parent/'v97-plan'
L=runpy.run_path(str(J/'trials-Codex.py'))
def build():
    control=L['original']()
    old=T['compact']().splitlines(True)
    new=H['source']('phrases').splitlines(True)
    assert new[:8012]==old[:8012] and new[8014:8207]==old[8014:8207] and new[8208:]==old[8207:]
    def apply(s,alias):
        for i in (8012,8013,8207):
            a=old[i]
            b=new[i]+(a if i==8207 else '')
            if alias:a,b=[v.replace('getattr(','_ga(')for v in (a,b)]
            s=T['once'](s,a,b)
        return s
    direct=apply(control,False)
    compact=L['compact'](control)
    trial=apply(compact,True)
    assert trial.replace('_ga=getattr\n','').replace('_ga(','getattr(')==direct
    assert len(trial.encode())<900000<=len(direct.encode())
    for s in (compact,trial):compile(s,'scratch.py','exec')
    return dict(base96=control,compact96=compact,forward=trial),T['meta'](direct)
def run(arm):
    pair=H['load'](str(q/(arm+'.py')))
    rows={k:H['visit'](m,pair,c)for k,(m,c)in sorted(deck.items(),reverse=arm=='forward')}
    print(arm,len(rows),flush=True)
    return arm,rows
if __name__=='__main__':
    q=Path(sys.argv[1])
    sources,direct=build()
    for a,s in sources.items():(q/(a+'.py')).write_text(s)
    groups={'protected':H['sample'](),'adverse':B['fresh']()}
    deck=groups['protected']|groups['adverse']
    write='--generate'in sys.argv
    if write:
        with get_context('fork').Pool(3)as workers:raw=dict(workers.map(run,sources))
        assert raw['compact96']==raw['base96']
        rows={a:{k:r for k,r in v.items()if a=='base96'or r!=raw['base96'][k]} for a,v in raw.items()}
    else:rows=D['unpack'](A/'transfer-Codex.json.xz')
    assert not rows['compact96']
    evidence=dict(programs={a:T['meta'](s)for a,s in sources.items()},direct=direct,groups={})
    for n,g in groups.items():
        cs={k:c for k,(m,c)in g.items()}
        assert sha(pack(cs))==H['read'](A/(n+'-Codex.json'))['inputs']
        scores=H['assess'](cs,dict(base95=rows['base96'],forward=rows['forward']))
        for rec in scores.values():rec['base96']=rec.pop('base95')
        evidence['groups'][n]=scores
        print(n,scores['all']['forward'],flush=True)
    H['store']('transfer',evidence,rows,write)
