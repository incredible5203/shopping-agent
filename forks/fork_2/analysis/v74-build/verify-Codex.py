"""Audit the exact plan, the failed candidate, corrected implementation, and unchanged recorded controls."""
import ast,json,lzma,sys,inspect,runpy,subprocess
from pathlib import Path
from collections import Counter
from hashlib import sha256
T=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
D=A/"v74-plan"
PLAN="dfa5cf718fdaf891145c82ff2493603c54c8c25e"
PIN="b7be3539e1f5576641a3d473a54a98e7fe2a4baf12db9278adafd86464d14aaa"
gen=runpy.run_path(str(T/'implement-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
digest=lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
git=lambda *args:subprocess.check_output(['git','--no-optional-locks',*args])
def source(root):
    paths=git('ls-tree','-r',PLAN,'--',str(D),str(F/'update-plan-agent-v74-Codex-2026-12-20.md'),str(F/'agent_v73.py'),str(F/'agent_v73.json')).decode().splitlines()
    assert len(paths)==26
    assert git('hash-object','--',*[r.split('\t')[1]for r in paths]).decode().splitlines()==[r.split()[2]for r in paths]
    raw=gen['build']().encode()
    assert len(raw)==899450 and sha256(raw).hexdigest()==PIN and raw==(root/'fix/arms/k.py').read_bytes()
    assert (root/'safe/arms/k.py').read_text()==gen['k']
    if '--working'in sys.argv:assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==raw
    def methods(data):
        t=ast.parse(data)
        functions={(cl.name,m.name):m for cl in t.body if isinstance(cl,ast.ClassDef)for m in cl.body if isinstance(m,ast.FunctionDef)}
        return t,functions,[ast.dump(m.args)for m in ast.walk(t)if isinstance(m,ast.FunctionDef)]
    old,before,x=methods(gen['v73'])
    new,after,y=methods(raw)
    assert x==y and before.keys()==after.keys()
    change=[name for name in before if ast.dump(before[name])!=ast.dump(after[name])]
    assert change==[('Interview','note_reply'),('CartGate','purchase_duty_hold')]
    for name in change:after[name].body=before[name].body
    assert ast.dump(old)==ast.dump(new)
    proof=read(root/'fix/layout.json')
    assert (proof['lines'],proof['saved'],proof['blocks'])==(201,1455,2122)
    return dict(plan=PLAN,pinned_files=len(paths),signatures=len(x),changed=change,bytes=len(raw),sha256=PIN,layout=proof)
def compare(root):
    # The original comparison uses a fixed coordinate offset for the rejected question arm.
    # Only the two lines inserted after 8715 move the new note_reply trace. Compare actual lines as well.
    lib=runpy.run_path(str(D/'retain-audit-Codex.py'))
    ref=read(D/'retention-Codex.json')['k']
    old=lib['check'](root/'safe','k')
    assert json.loads(json.dumps(old))==ref
    src=inspect.getsource(lib['check'])
    coord="before=ln-(2 if 'u' in arm else 0)"
    assert src.count(coord)==1
    exec(compile(src.replace(coord,'before=ln-(2 if ln>=8718 else 0)'),'<verify relocated trace>','exec'),lib)
    fixed=lib['check'](root/'fix','k')
    assert fixed['normalized_results']==old['normalized_results']
    for folder,label in [('safe','development'),('fix','final')]:
        report=read(root/(label+'.json'))
        assert report==dict(read(root/folder/'build.json'),artifact='forks/fork_2/dist/agent.py')
    return fixed
def paired(root):
    w=root/'work'
    report={}
    past=json.loads(lzma.decompress((D/'outcomes-Codex.json.xz').read_bytes()))
    def old(panel,arm):
        data=read(w/(panel+'-'+arm+'.json'))
        if panel=='pack':data={r['scenario']+'/'+r['stub']:r for r in data}
        return data
    for panel in ('pack','fresh','conflict','duties','permission','new'):
        a,b,c=[old(panel,arm)for arm in ('v73','k','fixed')]
        assert a==past[panel] and b==past[panel]|past[panel+'/k'] and c==b,panel
        def stat(v):
            return dict(passed=sum(r['grade']for r in v.values()),wrong=sum(not r['grade']and r['final']['decision']=='order'for r in v.values()))
        report[panel]=dict(cases=len(a),before=stat(a),after=stat(c),digest=digest(c))
    return report
def extra(root):
    w=root/'work'
    data={}
    result={}
    for name in ('stress-results','baskets'):
        a,b,c=[read(w/(name+'-'+arm+'.json'))for arm in ('v73','k','fixed')]
        assert a.keys()==b.keys()==c.keys()
        data[name]=dict(v73=a,original={k:b[k]for k in a if b[k]!=a[k]},correction={k:c[k]for k in a if c[k]!=b[k]})
        if name=='stress-results':
            assert len(a)==74 and b==c
            for key,r in c.items():
                assert r['final'] and r['grade']==a[key]['grade'] and r['cost']<5/90-.0067 and r['clock_s']<=300
                if r!=a[key]:
                    assert r['final']['decision']=='decline' and a[key]['final']['decision']=='order'
                    assert r['actions'][:-1]==a[key]['actions'][:-1] and not r['approved']
                    assert all(r[i]==a[key][i] for i in ('steps','messages','errors','events'))
            def stats(db):
                return dict(passed=sum(r['grade']for r in db.values()),
                            wrong=[k for k,r in db.items() if not r['grade']and r['final']['decision']=='order'],
                            max_cost=max(r['cost'] for r in db.values()),max_seconds=max(r['clock_s']for r in db.values()),
                            max_attempts=max(r['model_calls']for r in db.values()))
            assert (len(stats(a)['wrong']),len(stats(c)['wrong']))==(40,6)
        else:
            assert len(a)==76
            def stats(db):return dict(Counter(e for r in db.values()for e in r['errors']))
            assert stats(a)=={'unauthorized payment':24} and stats(b)=={'unauthorized payment':8,'missed order':8}
            assert stats(c)=={'unauthorized payment':8}
            for key,r in c.items():
                assert not r['errors'] or r==a[key]
                if r!=b[key]:assert r==a[key] and key.split('/')[0]in ('yes','approve') and key.endswith('/0')
                if r!=a[key]:
                    assert r['public']['writes']==a[key]['public']['writes'] and not r['public']['paid']
        result[name]=dict(cases=len(a),v73=stats(a),planned=stats(b),corrected=stats(c))
    cases=read(w/'expiry.json')
    assert len(cases)==42 and all(r['blocked']!=r['expected']for r in cases.values())
    data['expiry']=cases
    result['expiry']=dict(cases=len(cases),blocked=sum(r['blocked']for r in cases.values()))
    out=root/'changes.json.xz'
    out.write_bytes(lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode()))
    result['records']=sha256(out.read_bytes()).hexdigest()
    return result
def frozen():
    stamp=read(F/'agent_v74.json')
    raw=(F/'agent_v74.py').read_bytes()
    assert sha256(raw).hexdigest()==PIN==stamp['artifact']['sha256']
    for name in ('agent.py','dist/agent.py'):
        assert git('show',stamp['build_commit']+':'+str(F/name))==raw
    report=read(F/'dist/gate-v74.json')
    assert report==read(T/'development-Codex.json')
    assert report['compared']==stamp['gates']['compared'] and report['artifact_sha256']==PIN
    assert stamp['version']==74 and not stamp['submissions']and not stamp['paid_evaluations']
if __name__=='__main__':
    if not __debug__:raise SystemExit('require assertions')
    if '--frozen' in sys.argv:frozen()
    if not sys.argv[1].startswith('--'):
        root=Path(sys.argv[1])
        results=dict(source=source(root),retained=compare(root),paired=paired(root),independent=extra(root),release=False)
        if '--release'in sys.argv:raise SystemExit('Release blocked by reproducible unauthorized payments and cart changes.')
        print(json.dumps(results,sort_keys=True,indent=1))
