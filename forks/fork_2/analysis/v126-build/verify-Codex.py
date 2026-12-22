"""Verify the frozen bytes, the full inventory and fresh observations against the predeclared v126 selection."""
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
    shift=delta.get(('items','get','CatalogRows.owner_of',3767),0)
    assert not delta or delta=={(key,'get','CatalogRows.owner_of',line):shift
          for key,line in [('adopted',3765),('items',3767),('owners_seen',3767)]}
    for n in ('components-Codex.json','residual-Codex.json','profile-changes-Codex.json.xz'):
        assert (p/n).read_bytes()==(J/n).read_bytes()
    return dict(owner_read_shift=shift,sha256=doc('trace',p)['sha256'])
E=runpy.run_path(str(P/'evidence-Codex.py'))
def observations(t=None):
    decision=doc('decision',P)
    assert decision['control']==I['BASE'] and decision['program']==meta
    assert sha(E['archive'].read_bytes())==decision['archive']
    out={}
    with zipfile.ZipFile(E['archive'])as z:
        def check(name,report,folder):
            text=z.read(report+'.json')
            card=json.loads(text)
            h=card['archive']
            assert sha(z.read('rows/'+h+'.xz'))==h
            if t:
                file=t/folder/(name+'-Codex.json')
                assert read(file)==card,(name,'report')
                assert sha(file.with_suffix('.json.xz').read_bytes())==h,(name,'case observations')
            out[report]=dict(archive=h,card=sha(text))
        for name in E['extra']:check(name,'final/'+name,'new')
        for name in decision['history']:check(name,'history/'+name,'history')
        for name in ('fees','freight'):check(name,'fees/'+name,'fees')
        assert len(out)==58
        assert len(E['rows'](z,'final/confirm'))==24
        E['check_direction'](z)
        assert len(E['rows'](z,'final/replacement'))==32
        assert len(E['rows'](z,'final/watch'))==24
        assert E['rows'](z,'final/stale')['base']==E['rows'](z,'final/stale')['combined']
        graph=E['rows'](z,'final/relations-combined')
        for n in ('graph','flow'):
            data=lzma.decompress((J/(n+'-Codex.json.xz')).read_bytes())
            assert sha(data)==doc(n)['sha256']and graph[n]==json.loads(data)
        assert not graph['graph']['unresolved']and graph['graph']['source']==pin
        assert sum(map(len,graph['origin'].values()))==20144
        assert sum(len(c['names'])for c in graph['graph']['code'].values())==20184
        assert doc('graph')['functions']==1318 and doc('graph')['fields']==621 and doc('graph')['checked_reads']==157
        assert decision['bindings']==json.loads(z.read('final/relations-combined.json'))['mapped']
    return out
def validate(q=None):
    if q is not None:
        data=(q/'proposed/arms/combined.py').read_bytes()
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==data==(q/'history/arms/selected.py').read_bytes()
        b=read(q/'development.json')
        record=dict(summary=observations(q),independent=read(q/'history/gates.json'),
                    team=(q/'team.log').read_text().splitlines(),repeat=compare(q/'again'),
                    programs=read(q/'history/meta.json'))
        peer=(q/'new/peer.log').read_text().splitlines()
        assert peer==record['team'] and peer[-1]=='worst 0'
        assert all(r.endswith(' 0 0')for r in peer[1:-1])
        assert len(peer)>=202
        record['replay_team']=peer
        if '--capture'in sys.argv:
            save('history',record)
            (J/'development-Codex.json').write_bytes((q/'development.json').read_bytes())
        assert record==doc('history')and b==doc('development')
    else:
        data=(F/'agent_v126.py').read_bytes()
        assert doc('history')['summary']==observations()
    if '--source'in sys.argv:assert I['build']()==data
    assert sha(data)==pin and len(data)==meta['bytes']<900000
    assert sha((F/'agent_v125.py').read_bytes())==I['BASE']
    h=doc('history')
    b=doc('development')
    assert b['ok']and b['similarity_ok']and b['compared']>=181
    g=h['independent']
    assert b['artifact_sha256']==pin==g['sha256']
    assert b['source_bytes']==b['artifact_bytes']==len(data)
    assert g['current_passed']==49 and g['independent_equal'] and g['transport_equal'] and not g['static_findings']
    assert g['duties']==67 and g['holds']==56 and g['pages']==21 and g['resource_scenarios']==9
    assert h['team'][0].startswith('artifact '+pin)and h['team'][-1]=='worst 0'and len(h['team'])>=202
    assert all(r.endswith(' 0 0')for r in h['team'][1:-1])
    assert h['programs']['selected']==meta
    assert doc('trace')['coverage']['selected']and len(trace(J)[0]['order'])==1222
    owners=json.loads(lzma.decompress((J/'owners-Codex.json.xz').read_bytes()))
    assert set(owners)=={'0','11'}
    for seed,record in owners.items():
        assert record['cases']==1222 and record['total']==sum(record['calls'].values())==doc('owners')['totals'][seed]
    sim=doc('similarity')
    for label,record in [('v97',sim['source']),('v125',sim['forks']['v125'])]:
        assert sha((F/('agent_'+label+'.py')).read_bytes())==record['sha256']
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json'and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='final/combined',status='evaluation only',
                decision=sha((P/'decision-Codex.json').read_bytes()),compared=b['compared'],team=len(h['team'])-2,
                matched_reports=len(h['summary']),variables=doc('decision',P)['bindings'],coverage=doc('trace')['coverage']['selected'],files=files)
def frozen():
    t=read(F/'agent_v126.json')
    assert t['version']==126 and t['artifact']==dict(bytes=meta['bytes'],sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v126.json')==doc('development')
    b=(F/'agent_v126.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 or sys.argv[1].startswith('--')else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:save('validation',record)
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
