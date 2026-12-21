"""Re-run the selected correction on the held-out orchard and the word/digit pairs."""
from pathlib import Path
from hashlib import sha256
import json,lzma,runpy,sys
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=runpy.run_path(str(J/'spelling-Codex.py'))
R=A['R']
def unpack(p):return json.loads(lzma.decompress(p.read_bytes()))
def digest(d):return sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def compare(q,check):
    old=unpack(J.parent/'v86-build/orchard-Codex.json.xz')
    pairs=unpack(J/'spelling-Codex.json.xz')
    cases=R['contracts']()
    target={'orchard':cases,'quantities':A['contracts']()}
    for k,data in [('orchard',old['contracts']),('quantities',pairs['cases'])]:assert json.loads(json.dumps(target[k]))==data
    ref={'orchard':old['rows']['v86'],'quantities':pairs['rows']['together']}
    report={}
    delta=q/'revised-stores-Codex.json.xz'
    for arm in ('confirmed','verified'):
        s=T['build'](arm)
        m=report[arm]=dict(program=T['meta'](s))
        for group,visits in target.items():
            prior=ref[group]
            correction=group=='quantities'and arm=='confirmed'
            if correction:prior=pairs['rows']['current']
            if not check:
                path=q/f'arms/{arm}.py'
                assert path.read_text()==s
                pair=R['FIX']['load'](str(path))
                rows={k:R['visit'](pair,c)for k,c in visits.items()}
                for k in list(rows)[::-29]:assert R['visit'](pair,visits[k])==rows[k]
                if correction:
                    diff={k:r for k,r in rows.items()if json.loads(json.dumps(r))!=prior[k]}
                    delta.write_bytes(lzma.compress(json.dumps(diff,sort_keys=True).encode()))
                else:assert json.loads(json.dumps(rows))==prior,(arm,group,[k for k in rows if json.loads(json.dumps(rows[k]))!=prior[k]][:5])
                print(arm,group,len(rows),'compared',flush=True)
            if correction:
                diff=unpack(delta)
                assert set(diff)=={k for k in visits if k.startswith('digit/')and k.split('/')[3]in ('withdraw','second')}
                assert len(diff)==40
                for k,r in diff.items():
                    assert 'unauthorized edit'in prior[k]['errors']and not r['errors']and r==pairs['rows']['together'][k]
                prior=prior|diff
                m['delta']=sha256(delta.read_bytes()).hexdigest()
            m[group]=dict(cases=len(visits),sha256=digest(prior),correct=sum(not x['errors']for x in prior.values()))
    dest=q/'revised-stores-Codex.json'
    if check:assert json.loads(dest.read_bytes())==report
    else:dest.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':compare(J if sys.argv[1]=='--archive'else Path(sys.argv[1]),sys.argv[1]=='--archive')
