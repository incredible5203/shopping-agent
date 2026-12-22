"""Verify the installed v111 evidence before freeze or check the immutable archive later."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
D=J.parent/'v111-plan'
N=D/'race61'
I=runpy.run_path(str(J/'implement-Codex.py'))
R=runpy.run_path(str(J/'reconcile-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
def doc(name,path=J):return read(path/(name+'-Codex.json'))
def validate(q=None):
    data=I['build']()
    if q is not None:
        for path in (F/'agent.py',F/'dist/agent.py',q/'arms/joint.py'):assert path.read_bytes()==data
        assert read(q/'development.json')==doc('development')
        assert len(list((q/'measure').iterdir()))==15
        for path in (q/'measure').iterdir():assert path.read_bytes()==(N/path.name).read_bytes()
    b,g,t=doc('development'),doc('independent'),(J/'team-Codex.txt').read_text().splitlines()
    assert b['ok'] and b['similarity_ok']and b['compared']>=168 and b['artifact_sha256']==pin
    assert b['source_bytes']==b['artifact_bytes']==len(data)==899972
    assert t[0].startswith('artifact '+pin)and t[-1]=='worst 0'and len(t)>=188
    checks=doc('checks',N)
    assert checks['gates']==g and g['current_passed']==49 and g['independent_equal']and g['transport_equal']
    for name in ('combined','approval','constraints','screen-joint','full-joint','products','dialogue'):
        path=J/(name+'-Codex.json.xz')
        raw=path.read_bytes()
        s=doc(name)
        if q is not None:assert raw==(q/path.name).read_bytes() and s==doc(name,q)
        assert s['archive']==sha(raw)
        if name in checks:assert s['archive']==checks[name]['archive']
        control=doc(name.replace('joint','guard'),D)
        if 'programs' in s:
            assert s['programs']['joint']==meta and s['stats']['joint']==control['stats']['guard']
            x=json.loads(lzma.decompress(raw))
            c=json.loads(lzma.decompress((D/path.name).read_bytes()))
            key='delta' if 'delta'in x else 'rows'
            assert x[key]['joint']==c[key]['guard']
            if 'base'in x:assert x['base']==c['base'] and x['inputs']==c['inputs']
        else:
            assert s['program']==meta and control==dict(s,program=control['program'],**({'arm':'guard'}if 'arm'in s else {}))
    a=doc('contracts')
    c=doc('contracts',D)
    assert a['program']==a['retained']['program']==a['sellers']['program']==meta
    for key in ('dialogue','wide','scale-actors','scale-scope','scaled'):assert a[key]==c[key]
    assert a['retained']['results']==c['retained']['results']
    seller=runpy.run_path(str(J.parent/'v107-plan/sellers-Codex.py'))
    for key,row in a['sellers']['records'].items():
        target=seller['D']['unpack'](J.parent/'v104-plan'/(key+'-Codex.json.xz'))
        obs={k:v if k=='cases' else {'joint':v['renew']} for k,v in target.items()}
        assert len(obs['cases'])==row['n'] and sha(seller['pack'](obs))==row['digest']
    graph=doc('graph')
    assert graph['source']==pin and doc('residual')['program']==pin
    assert doc('residual')['classes']==doc('residual',D)['classes']
    assert len(lzma.open(J/'variables-Codex.tsv.xz').read().splitlines())==graph['name_slots']+1
    assert len((J/'state-Codex.tsv').read_text().splitlines())==graph['fields']+1
    rec=R['reconcile'](data,False)
    assert not rec['unmatched'] and rec['fields_added']==['Loom.copy_left']
    entry=doc('entry',N)
    assert entry['stats']['joint']['correct']==96 and entry['stats']['joint']['wrong_edit']==48
    assert sum(r['correct']for r in entry['adverse']['joint'].values())==20
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json' and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='joint',status='evaluation only',
                plan_manifest=sha((N/'manifest-Codex.json').read_bytes()),compared=b['compared'],team=len(t)-2,
                contracts=a['dialogue'],variables=rec['counts'],entry=entry['stats']['joint'],products=doc('combined')['stats']['joint']['all'],
                approvals=doc('approval')['stats']['joint']['all'],constraints=doc('constraints')['stats']['joint']['all'],files=files)
def frozen():
    t=read(F/'agent_v111.json')
    assert t['version']==111 and t['artifact']==dict(bytes=899972,sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v111.json')==doc('development')
    b=(F/'agent_v111.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:(J/'validation-Codex.json').write_text(json.dumps(record,sort_keys=True,indent=1)+'\n')
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
