"""Verify the frozen bytes, the full inventory and fresh observations against the predeclared v122 selection."""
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
    shift=delta.get(('items','get','CatalogRows.owner_of',3734),0)
    assert not delta or delta=={(key,'get','CatalogRows.owner_of',line):shift
          for key,line in [('adopted',3732),('items',3734),('owners_seen',3734)]}
    for n in ('components-Codex.json','residual-Codex.json','profile-changes-Codex.json.xz'):
        assert (p/n).read_bytes()==(J/n).read_bytes()
    return dict(owner_read_shift=shift,sha256=doc('trace',p)['sha256'])
L=P.parent/'v121-plan'
latest='air challenge conditions cross dispatch isolated joint merchants mixed-combined omission relations-combined resources retry transition wording'.split()
earlier='approval constraints products full-selected screen-selected dialogue selected-revisions timing later ceiling unseen holdout negation extra expiry'.split()
def observed(t,plan,section,name,z):
    root=t/('history'if name in earlier[:5]else'final')
    rec=doc(name,root)
    ref=json.loads(z.read(section+'/'+name+'.json'))
    if name=='relations-combined':
        for ext in ('.json','.json.xz'):
            src=root/(name+'-Codex'+ext)
            dst=J/('map-Codex'+ext)
            if '--capture'in sys.argv:dst.write_bytes(src.read_bytes())
            assert dst.read_bytes()==src.read_bytes()
        assert rec['program']==meta and sha((J/'map-Codex.json.xz').read_bytes())==rec['archive']
        return dict(observed=rec['archive'],reference=ref['archive'],summary=sha(z.read(section+'/'+name+'.json')))
    def rekey(v):
        if isinstance(v,dict):
            if v==meta:return doc('decision',P)['proposal']
            return {k:rekey(n)for k,n in v.items()}
        if isinstance(v,list):return [rekey(n)for n in v]
        return v
    def check(a,b):
        if section=='limit':
            if 'program'in a:assert a['program']==meta
            if 'programs'in a and 'combined'in a['programs']:assert a['programs']['combined']==meta
            a=rekey(a)
            if name=='resources':
                if 'flow'in a:
                    for case,v in a['flow'].items():
                        if case.startswith('combined/'):
                            for row in v['flow']:
                                if row[2]>=1526:row[2]+=1
                for key in ('by','programs','rows'):
                    if key in b:
                        assert set(a[key])=={n for n in b[key]if n.split('/')[-1]in('base','combined')}
                        b[key]={k:b[key][k]for k in a[key]}
        else:
            if 'program'in a:
                assert a['program']==meta
                b['program']=meta
            if 'programs'in a:
                assert set(a['programs'])==set(b['programs'])
                for arm,pr in a['programs'].items():
                    if arm=='selected':assert pr==meta
                    elif arm=='base'and name in earlier[:5]:assert pr==I['I']['META']
                    else:assert pr==b['programs'][arm],(name,arm)
                b['programs']=a['programs']
        assert a==b,(name,[k for k in a if b.get(k)!=a[k]])
    first=rec.pop('archive',None)
    second=ref.pop('archive',None)
    check(rec,ref)
    if first:
        payload=(root/(name+'-Codex.json.xz')).read_bytes()
        assert sha(payload)==first
        old=z.read('rows/'+second+'.xz')
        assert sha(old)==second
        if first!=second:check(json.loads(lzma.decompress(payload)),json.loads(lzma.decompress(old)))
    else:assert not second
    return dict(observed=first,reference=second,summary=sha(z.read(section+'/'+name+'.json')))
def capture(t):
    folder=t/'history'
    comparisons={}
    for plan,section,names in ((P,'limit',latest),(L,'bounded',earlier)):
        with zipfile.ZipFile(plan/'observations-Codex.zip')as z:
            for n in names:comparisons[n]=observed(t,plan,section,n,z)
    checks=dict(summary=comparisons,independent=read(folder/'gates.json'),team=(folder/'team.txt').read_text().splitlines(),
                repeat=compare(t/'again'),programs=read(folder/'meta.json'))
    assert read(t/'verified/meta.json')['combined']==checks['programs']['selected']==meta
    if '--capture'in sys.argv:
        save('history',checks)
        (J/'development-Codex.json').write_bytes((folder/'development.json').read_bytes())
    assert checks==doc('history') and read(folder/'development.json')==doc('development')
def validate(q=None):
    if q is not None:
        data=(q/'history/arms/selected.py').read_bytes()
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==data
        capture(q)
    else:data=(F/'agent_v122.py').read_bytes()
    if '--source'in sys.argv:assert I['build']()==data
    assert sha(data)==pin and len(data)==meta['bytes']<900000
    assert sha((F/'agent_v121.py').read_bytes())==I['BASE']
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
    assert d['proposal']['sha256']==I['ORIGINAL']
    prior=(J/'initial-comparison-Codex.txt').read_text().splitlines()
    assert prior[0].startswith('artifact '+I['ORIGINAL'])and prior[-1]=='worst 1'
    for plan,section,names in ((P,'limit',latest),(L,'bounded',earlier)):
        assert sha((plan/'observations-Codex.zip').read_bytes())==doc('decision',plan)['archive']
        with zipfile.ZipFile(plan/'observations-Codex.zip')as z:
            for n in names:
                rec=h['summary'][n]
                blob=z.read(section+'/'+n+'.json')
                assert sha(blob)==rec['summary']
                a=json.loads(blob).get('archive')
                assert a==rec['reference']and(not a or sha(z.read('rows/'+a+'.xz'))==a)

            if section=='limit':
                mapped=doc('map')
                mapping=json.loads(lzma.decompress((J/'map-Codex.json.xz').read_bytes()))
                mixed=json.loads(z.read('limit/mixed-combined.json'))['by']['all']
    assert sha((J/'map-Codex.json.xz').read_bytes())==mapped['archive']
    rec=mapped['mapped']
    assert sum(rec.values())==20128 and mapped['program']==meta and mapped['archive']==h['summary']['relations-combined']['observed']
    assert doc('graph')['source']==pin and not doc('graph')['unresolved']
    for n in ('graph','flow'):
        data=lzma.decompress((J/(n+'-Codex.json.xz')).read_bytes())
        assert sha(data)==doc(n)['sha256']and mapping[n]==json.loads(data)
    assert mixed['correct']==3880 and not mixed['changed']
    assert doc('trace')['coverage']['selected'] and len(trace(J)[0]['order'])==1222
    owners=json.loads(lzma.decompress((J/'owners-Codex.json.xz').read_bytes()))
    assert set(owners)=={'0','11'}
    for seed,record in owners.items():
        assert record['cases']==1222 and record['total']==sum(record['calls'].values())==doc('owners')['totals'][seed]
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json'and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='selected',status='evaluation only',
                decision=sha((P/'decision-Codex.json').read_bytes()),compared=b['compared'],team=len(h['team'])-2,
                matched_reports=len(latest+earlier),variables=rec,focus=mixed,coverage=doc('trace')['coverage']['selected'],files=files)
def frozen():
    t=read(F/'agent_v122.json')
    assert t['version']==122 and t['artifact']==dict(bytes=meta['bytes'],sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v122.json')==doc('development')
    b=(F/'agent_v122.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 or sys.argv[1].startswith('--')else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:save('validation',record)
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
