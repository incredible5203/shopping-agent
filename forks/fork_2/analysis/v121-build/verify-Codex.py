"""Verify the frozen bytes, the full inventory and fresh observations against the predeclared v121 selection."""
from pathlib import Path
import runpy,lzma,json,sys,zipfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
I=runpy.run_path(str(J/'implement-Codex.py'))
F,read,sha,pin,git,meta,P=[I[k]for k in ('F','read','sha','PIN','git','META','P')]
def doc(name,path=J):return read(path/(name+'-Codex.json'))
def save(name,v):(J/(name+'-Codex.json')).write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
def trace(p):
    data=lzma.open(p/'trace-Codex.json.xz').read()
    assert sha(data)==doc('trace',p)['sha256']
    r=json.loads(data)
    return r,{tuple(v[:-1]):v[-1]for v in r['runs']['selected'].pop('sites')}
def compare(p):
    x,a=trace(J)
    y,b=trace(p)
    assert x==y and a.keys()==b.keys()
    delta={k:b[k]-a[k]for k in a if b[k]!=a[k]}
    shift=delta.get(('items','get','CatalogRows.owner_of',3725),0)
    assert not delta or delta=={(key,'get','CatalogRows.owner_of',line):shift
          for key,line in [('adopted',3723),('items',3725),('owners_seen',3725)]}
    for n in ('components-Codex.json','residual-Codex.json','profile-changes-Codex.json.xz'):
        assert (p/n).read_bytes()==(J/n).read_bytes()
    return dict(owner_read_shift=shift,sha256=doc('trace',p)['sha256'])
suites='approval constraints products full-selected screen-selected dialogue accounting entry dispatch increase visits-selected selected-revisions timing later ceiling unseen holdout negation air conditions isolated challenge extra joint omission expiry trace map'.split()
def restore(data):
    if isinstance(data,dict):
        if data.get('sha256')==pin and data.get('bytes')==meta['bytes']:
            return doc('decision',P)['proposal']
        return {k:restore(v)for k,v in data.items()}
    if isinstance(data,list):return [restore(v)for v in data]
    return data
def capture(q):
    root=q.parent
    out=root/'final'
    comparisons={}
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:
        for name in suites:
            folder=q if name in suites[:5] else out
            rec=doc(name,folder)
            expected=json.loads(z.read('bounded/'+name+'.json'))
            if name in ('map','trace'):
                for ext in ('.json','.json.xz'):
                    f=folder/(name+'-Codex'+ext)
                    dest=J/('paths'if name=='trace'else 'map')
                    dst=dest.with_name(dest.name+'-Codex'+ext)
                    if '--capture'in sys.argv:dst.write_bytes(f.read_bytes())
                    assert dst.read_bytes()==f.read_bytes()
                if name=='trace':assert rec['cases']==expected['cases']==248 and rec['groups']==expected['groups']
            else:
                assert restore({k:v for k,v in rec.items()if k!='archive'})=={k:v for k,v in expected.items()if k!='archive'},name
            if 'archive'in rec:
                payload=(folder/(name+'-Codex.json.xz')).read_bytes()
                assert sha(payload)==rec['archive']
                if name not in ('map','trace')and expected['archive']!=rec['archive']:
                    a=json.loads(lzma.decompress(payload))
                    b=json.loads(lzma.decompress(z.read('rows/'+expected['archive']+'.xz')))
                    assert restore(a)==b,name
            comparisons[name]=sha(z.read('bounded/'+name+'.json'))
        for ext in ('.json','.json.xz'):
            path=out/('transition-Codex'+ext)
            if '--capture'in sys.argv:(J/path.name).write_bytes(path.read_bytes())
            assert (J/path.name).read_bytes()==path.read_bytes()
    for test in ('conditions','joint','omission'):
        assert 'reverse exact'in(out/(test+'.log')).read_text()
    assert all((out/(n+'.done')).read_text().strip()=='ok'for n in ('visits','isolated','trace','full','screen','map'))
    checks=dict(summary=comparisons,independent=read(q/'gates.json'),team=(q/'team.txt').read_text().splitlines(),
                repeat=compare(root/'again2'),programs=read(q/'meta.json'))
    if '--capture'in sys.argv:
        save('history',checks)
        (J/'development-Codex.json').write_bytes((q/'development.json').read_bytes())
    assert checks==doc('history') and read(q/'development.json')==doc('development')
def validate(q=None):
    if q is not None:
        data=(q/'arms/selected.py').read_bytes()
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==data
        capture(q)
    else:data=(F/'agent_v121.py').read_bytes()
    if '--source'in sys.argv:assert I['build']()==data
    assert sha(data)==pin and len(data)==meta['bytes']<900000
    assert sha((F/'agent_v120.py').read_bytes())==I['BASE']
    h=doc('history')
    b=doc('development')
    assert b['ok']and b['similarity_ok']and b['compared']>=177
    g=h['independent']
    assert b['artifact_sha256']==pin==g['sha256']
    assert b['source_bytes']==b['artifact_bytes']==len(data)
    assert g['current_passed']==49 and g['independent_equal'] and g['transport_equal'] and not g['static_findings']
    assert g['duties']==67 and g['holds']==56 and g['pages']==21 and g['resource_scenarios']==9
    assert h['team'][0].startswith('artifact '+pin)and h['team'][-1]=='worst 0'and len(h['team'])>=197
    assert all(r.endswith(' 0 0')for r in h['team'][1:-1])
    assert h['programs']['selected']==meta
    d=doc('decision',P)
    assert d['proposal']['sha256']==I['ORIGINAL'] and sha((P/'observations-Codex.zip').read_bytes())==d['archive']
    assert sha((P/'decision-Codex.json').read_bytes())==sha(git('show',I['PLAN']+':'+str(P/'decision-Codex.json')))
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:
        def pre(n):return json.loads(z.read('bounded/'+n+'.json'))
        assert set(h['summary'])==set(suites)
        for n,key in h['summary'].items():
            assert sha(z.read('bounded/'+n+'.json'))==key
            if 'archive'in pre(n):
                a=pre(n)['archive']
                assert sha(z.read('rows/'+a+'.xz'))==a
        assert pre('visits-selected')['by']['all']==d['mixed']
        assert pre('meta')['selected']==h['programs']['planned']
    def load(n):
        info=doc(n)
        payload=(J/(n+'-Codex.json.xz')).read_bytes()
        if 'archive'in info:assert sha(payload)==info['archive']
        raw=lzma.decompress(payload)
        if 'sha256'in info:assert sha(raw)==info['sha256']
        return json.loads(raw)
    mapping=load('map')
    rec=doc('map')['stats']
    assert sum(rec.values())==20063 and doc('map')['program']['source']==pin
    assert doc('graph')['source']==pin and not doc('graph')['unresolved']
    for n in ('graph','flow'):assert mapping[n]==load(n)
    assert len(load('paths')['rows'])==248
    transitions=load('transition')['rows']
    assert doc('transition')['programs']['selected']==meta
    assert transitions['planned']==transitions['shared']
    for a in ('planned','stock','selected'):
        assert sum(v['wrong']for v in transitions[a].values())==(0 if a=='selected'else 8)
    for k,row in transitions['selected'].items():
        assert row['correct'] and not row['wrong'] and row['visit']['result']['end']
        assert not row['visit']['result']['charge']or k.startswith('same/')
        assert row['visit']['contacts']==transitions['planned'][k]['visit']['contacts']
    assert d['mixed']['correct']==3880 and d['mixed']['lost']==d['mixed']['new_error']==0
    assert doc('trace')['coverage']['selected'] and len(trace(J)[0]['order'])==1222
    owners=json.loads(lzma.decompress((J/'owners-Codex.json.xz').read_bytes()))
    assert set(owners)=={'0','11'}
    for seed,record in owners.items():
        assert record['cases']==1222 and record['total']==sum(record['calls'].values())==doc('owners')['totals'][seed]
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json'and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='selected',status='evaluation only',
                decision=sha((P/'decision-Codex.json').read_bytes()),compared=b['compared'],team=len(h['team'])-2,
                matched_reports=len(suites),variables=rec,focus=d['mixed'],coverage=doc('trace')['coverage']['selected'],files=files)
def frozen():
    t=read(F/'agent_v121.json')
    assert t['version']==121 and t['artifact']==dict(bytes=meta['bytes'],sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v121.json')==doc('development')
    b=(F/'agent_v121.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 or sys.argv[1].startswith('--')else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:save('validation',record)
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
