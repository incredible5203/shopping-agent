"""Independently replay the planned v90 bytes on all product-change and caption controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,runpy,json,lzma
J=Path(__file__).parent
C=runpy.run_path(str(J/'change-Codex.py'))
L=runpy.run_path(str(J/'caption-stress-Codex.py'))
A=C['A']
sha,pack=C['sha'],C['pack']
PIN='84061cf2646bffbd1e3794ffc69301a354b45fd569bd42a02dcd6bac188f1315'
def generate(q,path):
    s=path.read_text()if path else runpy.run_path(str(A/'v90-plan/trials-Codex.py'))['build']('wait90')
    assert sha(s.encode())==PIN
    specs=C['contracts']()
    specs['caption']=L['R']['contracts']()
    specs['stress']=L['cases']()
    q.mkdir(exist_ok=True,parents=True)
    records={}
    with TemporaryDirectory(dir=q)as folder:
        source=Path(folder)/'wait90.py'
        source.write_text(s)
        for group,cases in specs.items():
            if group in ('caption','stress'):
                h=L['H']
                pair=h['FIX']['load'](str(source))
                rows={k:h['visit'](pair,c)for k,c in cases.items()}
                for k in list(rows)[::-17]:assert rows[k]==h['visit'](pair,cases[k])
            else:rows=C['M']['sample'](source,group,cases)
            records[group]=rows
            print(group,len(rows),sha(pack(rows)),flush=True)
    return records
def baselines(q):
    def read(name):
        data=(q/(name+'-Codex.json.xz')).read_bytes()
        assert sha(data)==json.loads((q/(name+'-Codex.json')).read_bytes())['archive']
        return json.loads(lzma.decompress(data))
    original=read('change')
    base=original['rows']['v89']
    cases=original['cases']
    for k,n in [('caption','caption'),('stress','caption-stress')]:
        data=read(n)
        cases[k]=data['cases']
        base[k]=data['rows']['v89'] if k=='caption'else data['rows']['v89']['new']
    return cases,base
def check_rows(q,reference,records,check):
    cases,base=baselines(reference)
    f=q/'change-wait-Codex.json.xz'
    g=q/'change-wait-Codex.json'
    if not check:
        obs=json.loads(pack(records))
        assert obs.keys()==base.keys()
        assert all(obs[n].keys()==v.keys()for n,v in base.items())
        delta={n:{k:r for k,r in rows.items()if r!=base[n][k]}for n,rows in obs.items()}
        f.write_bytes(lzma.compress(pack(delta),preset=4))
    delta=json.loads(lzma.decompress(f.read_bytes()))
    info=dict(program=PIN,archive=sha(f.read_bytes()),panels={})
    assert delta.keys()==base.keys()
    for name,b in base.items():
        differences=delta[name]
        assert differences.keys()<=b.keys()and all(r!=b[k]for k,r in differences.items())
        r=b|differences
        stats=L['R']['assess'](cases[name],b,r)['total']if name in ('caption','stress')else C['M']['compare'](cases[name],r,b)['all']
        info['panels'][name]=dict(tests=len(b),changed=len(differences),baseline_sha256=sha(pack(b)),
           observed_sha256=sha(pack(r)),inputs=sha(pack(cases[name])),metrics=stats)
        print(name,len(b),len(differences),stats,flush=True)
    if check:assert json.loads(g.read_bytes())==info
    else:g.write_text(json.dumps(info,indent=1,sort_keys=True)+'\n')
def main():
    check=sys.argv[1]=='--archive'
    q=J if check else Path(sys.argv[1])
    path=Path(sys.argv[2])if len(sys.argv)>2 else None
    if check:
        build=runpy.run_path(str(A/'v90-plan/trials-Codex.py'))['build']
        assert sha(build('wait90').encode())==PIN
    rows=None if check else generate(q,path)
    check_rows(q,J,rows,check)
if __name__=='__main__':main()
