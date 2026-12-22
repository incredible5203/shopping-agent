"""Verify the reversible v116 build, every retained replay and the numbered archive."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v116-plan'
D=P/'decision'
I=runpy.run_path(str(J/'implement-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
def doc(name,path=J):return read(path/(name+'-Codex.json'))
def save(name,v):(J/(name+'-Codex.json')).write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
def trace(p):
    s=lzma.open(p/'trace-Codex.json.xz').read()
    assert sha(s)==doc('trace',p)['sha256']
    r=json.loads(s)
    rows=r['runs']['selected'].pop('sites')
    return r,{tuple(v[:-1]):v[-1]for v in rows}
def compare(p):
    x,a=trace(D)
    y,b=trace(p)
    assert x==y and a.keys()==b.keys()
    delta={k:b[k]-a[k]for k in b if a[k]!=b[k]}
    shift=delta.get(('items','get','CatalogRows.owner_of',3670),0)
    assert not delta or delta=={(key,'get','CatalogRows.owner_of',line):shift
          for key,line in [('adopted',3668),('items',3670),('owners_seen',3670)]}
    assert doc('components',D)==doc('components',p)
    assert doc('residual',D)==doc('residual',p)
    return dict(owner_read_shift=shift,sha256=doc('trace',p)['sha256'])
def validate(q=None):
    data=I['build']()
    old=doc('history',D)
    if q is not None:
        for path in (F/'agent.py',F/'dist/agent.py',q/'arms/selected.py'):assert path.read_bytes()==data
        assert read(q/'development.json')==doc('development')
        for n in ('bindings','graph','baskets','partial','pricing','order','combined','constraints','approval','products','full-selected','screen-selected','dialogue'):
            folder=q.parent/'out'if n in ('bindings','graph','baskets','partial','pricing','order')else q
            for ext in (('.json',)if n in ('partial','pricing','order')else ('.json','.json.xz')):
                name=n+'-Codex'+ext
                b=(folder/name).read_bytes()
                assert b==(D/name).read_bytes(),name
                if '--capture'in sys.argv and n!='graph':(J/name).write_bytes(b)
        assert doc('contracts',q)==old['contracts']
        assert doc('focus')==doc('focus',q.parent/'repeat')
        runs={k:compare(path)for k,path in [('working',J),('distribution',q.parent/'repeat')]}
        h=dict(old,builder=doc('development'),independent=read(q/'gates.json'),team=(q/'team.txt').read_text().splitlines(),profiles=runs)
        if '--capture'in sys.argv:save('history',h)
        assert h==doc('history')
    t=doc('history')
    assert all(t[k]==old[k]for k in old if k not in ('builder','independent','team'))
    assert t['profiles']['working']==compare(J)
    b=t['builder']
    assert b==doc('development')and b['ok']and b['similarity_ok']and b['compared']>=old['builder']['compared']
    assert b['artifact_sha256']==pin==t['independent']['sha256']
    assert b['source_bytes']==b['artifact_bytes']==len(data)
    assert t['independent']==dict(old['independent'],team=t['independent']['team'])
    assert t['independent']['current_passed']==49 and t['team'][0].startswith('artifact '+pin)and t['team'][-1]=='worst 0'
    assert len(t['team'])>=len(old['team'])and doc('combined')==t['revisions']
    for n in ('graph','flow','conditional','functions','variables','cases','order','bindings','baskets','partial','pricing','combined',*old['archives']):
        for p in D.glob(n+'-Codex.*'):
            if p.suffix not in ('.md','.py'):assert p.read_bytes()==(J/p.name).read_bytes(),p.name
    graph=doc('graph')
    assert graph['source']==pin and graph['name_slots']==19314 and graph['fields']==619 and not graph['unresolved']
    evidence=json.loads(lzma.open(J/'owners-Codex.json.xz').read())
    witnesses=doc('owners')
    assert set(evidence)=={'0','11'}
    for seed,record in evidence.items():
        assert record['cases']==1222 and record['total']==sum(record['calls'].values())==witnesses['totals'][seed]
    different={k for k in set().union(*(v['calls']for v in evidence.values()))if len({v['calls'].get(k,0)for v in evidence.values()})>1}
    assert different==set(witnesses['different'])=={'Interview.adopt_labels.<locals>.<genexpr>@7718'}
    shift=t['profiles']['working']['owner_read_shift']
    state=(J/'state-Codex.tsv').read_text().splitlines()
    assert len(state)==graph['fields']+1
    for i,line in enumerate((D/'state-Codex.tsv').read_text().splitlines()):
        row=line.split('\t')
        if row[0]in ('Loom.items','Loom.adopted','Loom.owners_seen'):row[6]=str(int(row[6])+shift)
        assert '\t'.join(row)==state[i]
    rec=doc('bindings')['summary']['selected']
    assert rec['matched']+rec['changed']+rec['added']==19314 and not rec['unmatched']
    focus=doc('focus')
    assert focus['program']==meta and len(set(focus['digests'].values()))==1
    assert [focus['by']['all'][n]for n in ('n','correct','gain','lost','new_error','new_charge','new_edit','higher_cost','extra_step','altered_contacts','altered_model')]==[1672,1616,376,0,0,0,0,0,0,0,0]
    assert focus['extra']==dict(boundary=192,interleave=44,brief=21,literal=144,ownership=8)
    scoped=doc('scoped-bindings')
    middle=doc('patch')['scoped']
    assert scoped['programs']['scoped']['sha256']==middle['hash']
    rec2=scoped['summary']['scoped']
    assert rec2['matched']+rec2['changed']==19246 and not rec2['unmatched']
    for name in ('scoped-visits','scoped-revisions','scoped-bindings'):
        assert sha((J/(name+'-Codex.json.xz')).read_bytes())==doc(name)['archive']
        if name!='scoped-bindings':assert doc(name)['program']==scoped['programs']['scoped']
    assert doc('scoped-visits')['by']['all']['lost']==0
    assert doc('scoped-visits')['by']['all']['correct']==1576
    assert doc('scoped-revisions')['stats']['changed']==0
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json'and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='limited',status='evaluation only',
                decision=sha((P/'decision-Codex.json').read_bytes()),compared=b['compared'],team=len(t['team'])-2,
                contracts=t['contracts']['dialogue'],variables=rec,focus=focus['by']['all'],coverage=doc('trace')['coverage']['selected'],
                history=t['archives'],files=files)
def frozen():
    t=read(F/'agent_v116.json')
    assert t['version']==116 and t['artifact']==dict(bytes=899864,sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v116.json')==doc('development')
    b=(F/'agent_v116.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:save('validation',record)
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
