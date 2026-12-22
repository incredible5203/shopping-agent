"""Verify the installed v113 and its measured results, or the immutable archive alone."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v113-plan'
D=P/'decision'
I=runpy.run_path(str(J/'implement-Codex.py'))
K=runpy.run_path(str(J.parent/'v112-plan/decision-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
def doc(name,path=J):return read(path/(name+'-Codex.json'))
def validate(q=None):
    data=I['build']()
    old=doc('history',D)
    if q is not None:
        for path in (F/'agent.py',F/'dist/agent.py',q/'arms/selected.py'):assert path.read_bytes()==data
        assert read(q/'development.json')==doc('development')
        for name in ('entry','graph','bindings','baskets','boundary','partial','pricing'):
            for ext in (('.json','.json.xz')if name in ('graph','bindings','baskets')else ('.json',)):
                path=name+'-Codex'+ext
                assert (q.parent/'out'/path).read_bytes()==(D/path).read_bytes(),path
        for n in ('combined','constraints','approval'):
            for ext in ('.json','.json.xz'):
                name=n+'-Codex'+ext
                assert (q/name).read_bytes()==(J/name).read_bytes()
        history=K['historical'](q,'selected')
        if '--capture'in sys.argv:
            (J/'history-Codex.json').write_text(json.dumps(history,sort_keys=True,indent=1)+'\n')
        assert history==doc('history')
    t=doc('history')
    for key in ('archives','contracts','arm','program'):assert t[key]==old[key],key
    assert t['builder']==doc('development') and t['builder']['ok'] and t['builder']['similarity_ok']
    assert t['builder']['artifact_sha256']==pin and t['independent']['sha256']==pin
    assert t['independent']==dict(old['independent'],team=t['independent']['team'])
    assert doc('baskets',D)['stats']['selected']['core/veto']['edits']==0
    graph=doc('graph')
    assert graph==doc('graph',D) and graph['source']==pin and graph['name_slots']==19214
    for name in ('graph','flow'):
        assert sha(lzma.decompress((J/(name+'-Codex.json.xz')).read_bytes()))==doc(name)['sha256']
    assert len(lzma.open(J/'variables-Codex.tsv.xz').read().splitlines())==graph['name_slots']+1
    assert len((J/'state-Codex.tsv').read_text().splitlines())==graph['fields']+1
    assert doc('residual')['program']==pin and doc('residual')['classes']=={'correct':34624,'edit_only':16}
    rec=doc('bindings',D)['summary']['selected']
    assert rec['matched']+rec['changed']+rec['added']==19214 and not rec['unmatched']
    assert K['raw']('bindings',D)['selected']['removed']=={}
    runs=doc('order')
    assert len(runs)==8 and all(x['count']==252 and not x['failures']for x in runs)
    assert len({x['digest'] for x in runs})==1
    traces=K['raw']('baskets',D)['traces']['selected']
    assert len(traces)==102 and all('initial_read' not in x[0]['before']for x in traces.values())
    assert sum(any(e['after'].get('initial_read')for e in x)for x in traces.values())==92
    assert doc('graph')['fields']==617 and doc('graph')['unresolved']==[]
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json' and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='decision/selected',status='evaluation only',
                decision=sha((P/'decision-Codex.json').read_bytes()),compared=t['builder']['compared'],team=len(t['team'])-2,
                contracts=t['contracts']['dialogue'],variables={k:v for k,v in rec.items()if isinstance(v,int)},
                coverage=doc('trace')['coverage']['selected'],history=t['archives'],files=files)
def frozen():
    t=read(F/'agent_v113.json')
    assert t['version']==113 and t['artifact']==dict(bytes=899996,sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v113.json')==doc('development')
    b=(F/'agent_v113.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:(J/'validation-Codex.json').write_text(json.dumps(record,sort_keys=True,indent=1)+'\n')
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
