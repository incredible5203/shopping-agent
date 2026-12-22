"""Pin the candidate and reconcile order history, request usage, scopes and immutable control."""
from pathlib import Path
import runpy,lzma,json,sys,zipfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
I=runpy.run_path(str(J/'implement-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
U=I['U']
old=runpy.run_path(str(J/'resources-Codex.py'))['archived']
def doc(name,path=J):return read(path/(name+'-Codex.json'))
def save(name,v):(J/(name+'-Codex.json')).write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
def raw(name,path=J):
    data=(path/(name+'-Codex.json.xz')).read_bytes()
    if name not in ('profile-changes','owners'):assert sha(data)==doc(name,path)['archive']
    return json.loads(lzma.decompress(data))
def trace(p):
    data=lzma.open(p/'trace-Codex.json.xz').read()
    assert sha(data)==doc('trace',p)['sha256']
    r=json.loads(data)
    return r,{tuple(v[:-1]):v[-1]for v in r['runs']['selected'].pop('sites')}
def compare(p):
    x,a=trace(J)
    y,b=trace(p)
    assert x==y and a.keys()==b.keys()
    delta={k:b[k]-a[k]for k in b if a[k]!=b[k]}
    shift=delta.get(('items','get','CatalogRows.owner_of',3725),0)
    assert not delta or delta=={(key,'get','CatalogRows.owner_of',line):shift
          for key,line in [('adopted',3723),('items',3725),('owners_seen',3725)]}
    assert doc('components')==doc('components',p)and doc('residual')==doc('residual',p)
    assert raw('profile-changes')==raw('profile-changes',p)
    return dict(owner_read_shift=shift,sha256=doc('trace',p)['sha256'])
def capture(q):
    for folder,names in [(q,'approval constraints combined dialogue full-selected products screen-selected selected-retained base-retained contracts'),
                         (q.parent/'out','accounting adverse air baskets bindings brief ceiling conditions increase inventory later order ownership partial pricing resource selected-revisions selected-visits sellers separate states timing trace-pairs')]:
        for n in names.split():
            for p in folder.glob(n+'-Codex.*'):
                if p.suffix in ('.json','.xz','.tsv'):
                    if '--capture'in sys.argv:(J/p.name).write_bytes(p.read_bytes())
                    assert p.read_bytes()==(J/p.name).read_bytes()
    h=dict(builder=read(q/'development.json'),independent=read(q/'gates.json'),team=(q/'team.txt').read_text().splitlines(),
           profiles=compare(q.parent/'repeat'),programs=read(q/'meta.json'))
    if '--capture'in sys.argv:save('history',h)
    assert h==doc('history')
def validate(q=None):
    if q is not None:
        data=(q/'arms/selected.py').read_bytes()
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==data
        capture(q)
    else:data=(F/'agent_v119.py').read_bytes()
    if '--source'in sys.argv:assert I['build']()==data
    assert sha(data)==pin and len(data)==meta['bytes']<900000
    assert sha((F/'agent_v118.py').read_bytes())==I['BASE']
    h=doc('history')
    b=h['builder']
    assert b==doc('development')and b['ok']and b['similarity_ok']and b['compared']>=177
    assert b['artifact_sha256']==pin==h['independent']['sha256']
    assert b['source_bytes']==b['artifact_bytes']==len(data)
    assert h['independent']['current_passed']==49 and h['independent']['independent_equal'] and h['independent']['transport_equal']
    assert h['team'][0].startswith('artifact '+pin)and h['team'][-1]=='worst 0'and len(h['team'])>=197
    assert h['programs']['selected']==meta and h['programs']['reference']['sha256']==doc('audit',U)['reference']
    for p in J.glob('*-Codex.json.xz'):
        name=p.name.split('-Codex.')[0]
        if name in ('profile-changes','cases','owners'):continue
        info=doc(name)
        if 'archive'in info:assert sha(p.read_bytes())==info['archive'],name
        else:assert sha(lzma.decompress(p.read_bytes()))==info['sha256'],name
    assert sha((U/'observations-Codex.zip').read_bytes())==doc('audit',U)['archive']
    with zipfile.ZipFile(U/'observations-Codex.zip')as z:
        for n in ('full-selected','screen-selected','products'):
            assert json.loads(z.read('replay/'+n+'-Codex.json'))['archive']==doc(n)['archive']
    for n in ('approval','constraints'):
        d=raw(n)['rows']
        assert d['base']==d['selected']
    for n in ('states','ceiling','increase'):assert old(n)==raw(n)
    for n in ('timing','later','conditions','air'):
        d=raw(n)
        ref=old(n)
        assert d['inputs']==ref['inputs']and d['rows']['selected']==ref['rows']['local_explicit_pause']
    for n in ('visits','revisions'):assert raw('selected-'+n)==old('local_explicit_pause-'+n)
    assert doc('trace-pairs')['turns']==dict(base=3510,selected=3510)
    assert doc('ownership')['base']==doc('ownership')['selected']
    assert len(doc('separate')['selected'])==11 and all(v['n']>0 for v in doc('separate')['selected'].values())
    assert sum(v['n']for v in doc('separate')['selected'].values())==3880
    v=doc('selected-visits')['by']['all']
    assert [v[n] for n in 'n correct gain lost charged edits miss new_charge new_edit new_error extra_step altered_contacts altered_model'.split()]==[3880,3632,120,0,80,40,128,0,0,0,0,0,0]
    assert doc('residual')['classes']==dict(correct=34624,edit_only=16)
    assert doc('contracts')['program']==meta and len(set(doc('contracts')['dialogue']))==1
    d=raw('dialogue')
    assert old('dialogue')=={n+'/'+k:t for n,hist in d['delta']['selected'].items()for k,t in hist.items()}
    y=raw('selected-retained')['results'];x=raw('base-retained')['results']
    assert dict(x,contrast=y['contrast'])==y
    assert doc('selected-retained')['results']['contrast']['fields']==dict(frames=150)
    assert doc('contracts')['retained']==doc('selected-retained')
    prior,trial=[t['contrast']['delta'] for t in (x,y)]
    assert prior.keys()<=trial.keys()
    from collections import Counter
    changes=Counter()
    for k,(_,a,t)in trial.items():
        if k in prior:a=prior[k][2]
        assert dict(a,frames=t['frames'])==t and len(a['frames'])==len(t['frames'])
        if a!=t:changes['rows']+=1
        for before,after in zip(a['frames'],t['frames']):
            for f in before.keys()|after.keys():
                if before.get(f)!=after.get(f):changes[f,before.get(f),after.get(f)]+=1
    assert changes=={'rows':112,('mandate','','stop'):214,('mandate','','hold'):7,('paused',False,True):5}

    for section in (y['contrast']['delta'],*raw('profile-changes').values()):
        for _,a,t in section.values():assert dict(a,frames=t['frames'])==t
    for name in ('resource','accounting'):
        for deck,good,n in [('challenge',128,128),('episodes',52,104)]:
            t=doc(name)['by'][deck+'/selected']['all']
            assert t['correct']==good and t['n']==n
            assert not any(t[k] for k in 'lost new more more_base actions unfinished crash'.split())
    assert doc('adverse')['by']['selected']==dict(n=96,early=0,clean=4,approved=8)
    graph=doc('graph')
    assert graph['source']==pin and graph['name_slots']==20049 and graph['fields']==619 and not graph['unresolved']
    assert doc('inventory')['current']=={k:v for k,v in graph.items()if k!='sha256'} and doc('inventory')['after']==doc('flow')
    assert doc('bindings')['graph']==graph['sha256']
    rec={k:v for k,v in doc('bindings')['summary']['selected'].items() if isinstance(v,int)}
    assert rec['matched']+rec['changed']+rec['added']==20049 and not rec['unmatched']
    for seed,record in raw('owners').items():
        assert record['cases']==1222 and record['total']==sum(record['calls'].values())==doc('owners')['totals'][seed]
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json'and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='selected',status='evaluation only',
                decision=sha((U/'audit-Codex.json').read_bytes()),compared=b['compared'],team=len(h['team'])-2,
                contracts=doc('contracts')['dialogue'],variables=rec,focus=v,coverage=doc('trace')['coverage']['selected'],files=files)
def frozen():
    t=read(F/'agent_v119.json')
    assert t['version']==119 and t['artifact']==dict(bytes=meta['bytes'],sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v119.json')==doc('development')
    b=(F/'agent_v119.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 or sys.argv[1].startswith('--')else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:save('validation',record)
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
