"""Verify train v114 source identity, actual replay and static/dynamic evidence. Never install on verification."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v114-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
K=runpy.run_path(str(J.parent/'v112-plan/decision-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
def doc(name,path=J):return read(path/(name+'-Codex.json'))
def owner_reads():
    def trace(d):
        payload=lzma.open(d/'trace-Codex.json.xz').read()
        assert sha(payload)==doc('trace',d)['sha256']
        r=json.loads(payload)
        rows=r['runs']['selected'].pop('sites')
        return r,{tuple(v[:-1]):v[-1]for v in rows}
    prior,a=trace(P)
    current,b=trace(J)
    assert prior==current and a.keys()==b.keys()
    changes={k:(a[k],b[k])for k in a if b[k]!=a[k]}
    assert changes=={(key,'get','CatalogRows.owner_of',line):(108588,107386)
                     for key,line in [('adopted',3663),('owners_seen',3665),('items',3665)]}
    def state(d):
        rows=(d/'state-Codex.tsv').read_text().splitlines()
        for row in rows:
            v=row.split('\t')
            if v[0]in ('Loom.adopted','Loom.items','Loom.owners_seen'):
                if d==J:v[6]=str(int(v[6])+1202)
            yield v
    assert list(state(P))==list(state(J))
    obs=json.loads(lzma.open(J/'owners-Codex.json.xz').read())
    runs=doc('owners')
    assert set(runs['totals'])==set(obs)
    for seed,record in obs.items():
        assert record['cases']==1222 and record['total']==runs['totals'][seed]
        assert record['total']==sum(record['calls'].values())
    changing={k for k in set().union(*(v['calls']for v in obs.values()))if len({v['calls'].get(k,0)for v in obs.values()})>1}
    assert changing==set(runs['different'])=={'Interview.adopt_labels.<locals>.<genexpr>@7713'}
    assert len(set(runs['totals'].values()))>=2
    return runs
def validate(q=None):
    data=I['build']()
    old=doc('history',P)
    if q is not None:
        for path in (F/'agent.py',F/'dist/agent.py',q/'arms/selected.py'):assert path.read_bytes()==data
        assert read(q/'development.json')==read(q/'builder.json')==doc('development')
        for n in ('bindings','graph','baskets','partial','pricing','order','engraving','interventions'):
            for ext in (('.json','.json.xz')if n in ('graph','bindings','baskets','engraving','interventions')else ('.json',)):
                path=n+'-Codex'+ext
                assert (q.parent/'out'/path).read_bytes()==(P/path).read_bytes(),path
        for n in ('combined','constraints','approval'):
            for ext in ('.json','.json.xz'):
                name=n+'-Codex'+ext
                assert (q/name).read_bytes()==(J/name).read_bytes()
        for n in ('products','combined',*old['archives']):
            record=doc(n,q)
            assert record.get('program',record.get('programs',{}).get('selected'))==meta
            assert sha((q/(n+'-Codex.json.xz')).read_bytes())==record['archive']
            if n=='products':assert record==doc(n,P)
            elif n=='combined':assert record==old['revisions']
            else:assert record['archive']==old['archives'][n]
        assert doc('contracts',q)==old['contracts']
        history=dict(old,builder=doc('development'),independent=read(q/'gates.json'),team=(q/'team.txt').read_text().splitlines())
        if '--capture'in sys.argv:
            (J/'history-Codex.json').write_text(json.dumps(history,sort_keys=True,indent=1)+'\n')
        assert history==doc('history')
    t=doc('history')
    assert all(t[k]==old[k]for k in old if k not in ('builder','independent','team'))
    assert t['builder']==doc('development') and t['builder']['ok'] and t['builder']['similarity_ok']
    assert t['builder']['artifact_sha256']==pin==t['independent']['sha256']
    assert t['builder']['source_bytes']==t['builder']['artifact_bytes']==len(data)
    assert t['independent']==dict(old['independent'],team=t['independent']['team'])
    assert t['independent']['current_passed']==49 and t['team'][0].startswith('artifact '+pin)and t['team'][-1]=='worst 0'
    assert doc('combined')==t['revisions']
    for n in ('combined','constraints','approval'):
        assert K['raw'](n,J)['programs']['selected']==meta
        if n!='combined':assert doc(n)['archive']==t['archives'][n]
    graph=doc('graph')
    assert graph['source']==pin and graph['name_slots']==19243 and graph['fields']==620 and not graph['unresolved']
    for n in ('graph','flow','components','residual','conditional','functions','variables','cases','order'):
        for p in P.glob(n+'-Codex.*'):
            if p.suffix not in ('.py','.md'):assert p.read_bytes()==(J/p.name).read_bytes(),p.name
    assert len(lzma.open(J/'variables-Codex.tsv.xz').read().splitlines())==graph['name_slots']+1
    assert len((J/'state-Codex.tsv').read_text().splitlines())==graph['fields']+1
    rec=doc('bindings',P)['summary']['selected']
    assert rec['matched']+rec['changed']+rec['added']==19243 and not rec['unmatched']
    assert not K['raw']('bindings',P)['selected']['removed']
    assert doc('engraving',P)['transitions']==dict(gain=104,open=104,stable=136)
    assert doc('combined')['stats']['selected']['all']['correct']==3040
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json' and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='selected',status='evaluation only',
                decision=sha((P/'decision-Codex.json').read_bytes()),compared=t['builder']['compared'],team=len(t['team'])-2,
                contracts=t['contracts']['dialogue'],variables={k:v for k,v in rec.items()if isinstance(v,int)},
                owner_reads=owner_reads(),coverage=doc('trace')['coverage']['selected'],history=t['archives'],files=files)
def frozen():
    t=read(F/'agent_v114.json')
    assert t['version']==114 and t['artifact']==dict(bytes=899843,sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v114.json')==doc('development')
    b=(F/'agent_v114.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:(J/'validation-Codex.json').write_text(json.dumps(record,sort_keys=True,indent=1)+'\n')
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
