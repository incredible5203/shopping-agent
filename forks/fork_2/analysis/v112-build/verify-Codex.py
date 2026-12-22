"""Verify the installed v112 and its measured results, or the immutable archive alone."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v112-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
K=runpy.run_path(str(P/'decision-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
def doc(name,path=J):return read(path/(name+'-Codex.json'))
def work(report):
    return {k:{arm:{a:b for a,b in row.items()if a!='median_cpu_us'}for arm,row in table.items()}for k,table in report.items()}
def validate(q=None):
    data=I['build']()
    old=doc('history',P)['selected']
    if q is not None:
        for path in (F/'agent.py',F/'dist/agent.py',q/'arms/selected.py'):assert path.read_bytes()==data
        assert read(q/'development.json')==doc('development')
        for n in ('entry','evidence','bindings','graph'):
            for ext in ('.json','.json.xz'):
                name=n+'-Codex'+ext
                assert (q.parent/'out'/name).read_bytes()==(P/name).read_bytes(),name
        assert doc('cost',q.parent/'out')==doc('cost')
        history=K['historical'](q,'selected')
        if '--capture'in sys.argv:
            (J/'history-Codex.json').write_text(json.dumps(history,sort_keys=True,indent=1)+'\n')
        assert history==doc('history')
    t=doc('history')
    for key in ('archives','contracts','arm','program'):assert t[key]==old[key],key
    assert t['builder']==doc('development') and t['builder']['ok'] and t['builder']['similarity_ok']
    assert t['builder']['artifact_sha256']==pin and t['independent']['sha256']==pin
    assert t['independent']==dict(old['independent'],team=t['independent']['team'])
    assert work(doc('cost'))==work(doc('cost',P))
    graph=doc('graph')
    assert graph==doc('graph',P) and graph['source']==pin and graph['name_slots']==19187
    for name in ('graph','flow'):
        assert sha(lzma.decompress((J/(name+'-Codex.json.xz')).read_bytes()))==doc(name)['sha256']
    assert len(lzma.open(J/'variables-Codex.tsv.xz').read().splitlines())==graph['name_slots']+1
    assert len((J/'state-Codex.tsv').read_text().splitlines())==graph['fields']+1
    assert doc('residual')['program']==pin and doc('residual')['classes']=={'correct':34624,'edit_only':16}
    rec=doc('bindings',P)['summary']['selected']
    assert rec['matched']+rec['changed']+rec['added']==19187 and not rec['unmatched']
    assert K['raw']('bindings')['selected']['removed']=={}
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json' and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='selected',status='evaluation only',
                decision=sha((P/'decision-Codex.json').read_bytes()),compared=t['builder']['compared'],team=len(t['team'])-2,
                contracts=t['contracts']['dialogue'],variables={k:v for k,v in rec.items()if isinstance(v,int)},
                coverage=doc('trace')['coverage']['selected'],history=t['archives'],files=files)
def frozen():
    t=read(F/'agent_v112.json')
    assert t['version']==112 and t['artifact']==dict(bytes=899667,sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v112.json')==doc('development')
    b=(F/'agent_v112.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:(J/'validation-Codex.json').write_text(json.dumps(record,sort_keys=True,indent=1)+'\n')
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
