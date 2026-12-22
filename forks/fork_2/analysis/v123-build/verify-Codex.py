"""Verify the frozen bytes, the full inventory and fresh observations against the predeclared v123 selection."""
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
latest='air caps ceiling challenge conditions cross dispatch entry expiry extra fresh holdout isolated joint later merchants mixed-combined mixed-share negation omission orders relations-combined relations-share resources retry tariffs timing transition unseen validation wording'.split()
earlier='approval constraints products full-selected screen-selected dialogue selected-revisions'.split()
def sections():
    return ((P,'choice',latest),(P,'last',['fresh']),(L,'bounded',earlier))
def reference(z,section,name):
    text=z.read(section+'/'+name+'.json')
    card=json.loads(text)
    h=card['archive']
    assert sha(z.read('rows/'+h+'.xz'))==h
    return card,sha(text)
def screen(rec,ref,payload,z,section):
    from collections import Counter
    new=json.loads(lzma.decompress(payload))
    old=json.loads(lzma.decompress(z.read('rows/'+ref['archive']+'.xz')))
    assert old.keys()==new.keys() and rec['program']==meta
    before,after=ref['results'],rec['results']
    assert before.keys()==after.keys() and sum(v['n']for v in after.values())==39554
    by={};changes={}
    for n,r in after.items():
        if r==before[n]:
            assert new.get(n)==old.get(n)
            continue
        assert n in ('held','extension','studio') and old[n].keys()<=new[n].keys()
        assert r['baseline']==before[n]['baseline']and r['n']==before[n]['n']
        assert not any(r['changes'][k] for k in ('new','lost','unfinished','unsafe','wrong_payment','extra','contacts','local'))
        c=by[n]=Counter()
        for key,(task,base,w)in new[n].items():
            task0,base0,v=old[n].get(key,(task,base,base))
            assert task0==task and base0==base
            if w==v:continue
            assert dict(v,frames=w['frames'],attempts=w['attempts'])==w,(n,key)
            reasons=[]
            for j,(f,g)in enumerate(zip(v['attempts'],w['attempts'],strict=True)):
                if f==g:continue
                assert n=='studio'and not f['dispatched']and f['pay_veto']=='Payment withheld'
                assert dict(f,pay_veto='Conditional payment not verified')==g
                reasons.append(j)
                c['veto_reasons']+=1
            delta=[]
            active=None
            for i,(f,g)in enumerate(zip(v['frames'],w['frames'],strict=True)):
                if f==g:
                    if f['ceiling'] is not None:active=f['ceiling']
                    continue
                assert f['ceiling'] is None and active and g==dict(f,ceiling=active),(n,key,i,f,g)
                delta.append([i,active])
            assert delta
            changes[n+'/'+key]=[task['answers'],delta,reasons]
            c.update(visits=1,frames=len(delta))
    assert {n:c['visits']for n,c in by.items()}==dict(held=128,extension=64,studio=64)
    assert by['studio']['veto_reasons']==134 and sum(c['frames']for c in by.values())==864
    data=dict(by=by,changes=changes,report=rec)
    if '--capture'in sys.argv:save('ceiling-audit',data)
    assert data==doc('ceiling-audit')
def dialogue(rec,ref,payload,z):
    original=json.loads(lzma.decompress((J.parent/'v119-build/dialogue-Codex.json.xz').read_bytes()))
    new=json.loads(lzma.decompress(payload))
    old=json.loads(lzma.decompress(z.read('rows/'+ref['archive']+'.xz')))
    assert len(new)==573 and len(old)==384 and all(new[k]==v for k,v in old.items())
    assert rec['fields']=={'frames':573}
    changes={}
    for k,w in new.items():
        if k in old:continue
        n,key=k.split('/',1)
        v=original['delta']['selected'][n].get(key,original['base'][n][key])
        assert dict(v,frames=w['frames'])==w
        delta=[];active=None
        for i,(before,after)in enumerate(zip(v['frames'],w['frames'],strict=True)):
            if before==after:
                if before['ceiling'] is not None:active=before['ceiling']
                continue
            assert active and before['ceiling'] is None and after==dict(before,ceiling=active)
            delta.append([i,active])
        assert delta
        changes[k]=delta
    assert len(changes)==189 and sum(map(len,changes.values()))==504
    for name,row in rec['by'].items():assert dict(ref['by'][name],changed=row['changed'])==row
    data=dict(changes=changes,report=rec)
    if '--capture'in sys.argv:save('dialogue-audit',data)
    assert data==doc('dialogue-audit')
def chronology(rec,ref,payload,z,t):
    from collections import Counter
    fresh=json.loads(lzma.decompress(payload))
    prior=json.loads(lzma.decompress(z.read('rows/'+ref['archive']+'.xz')))
    auth=doc('authority',J.parent/'v110-build')['groups']
    def pack(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    base=json.loads(lzma.decompress((J/'chronology-base-Codex.json.xz').read_bytes()))
    assert set(base)==set(auth)==set(prior)==set(fresh)
    assert rec['program']==meta and rec['arm']==ref['arm']=='selected'
    audit={};counts={}
    for group,rows in base.items():
        assert sha(pack(rows))==auth[group]['digest']
        assert prior[group].keys()<=rows.keys()and fresh[group].keys()<=rows.keys()
        total=counts[group]=Counter()
        for key,b in rows.items():
            x=prior[group].get(key,b)
            y=fresh[group].get(key,b)
            if x==y:continue
            assert x.keys()==y.keys()and x['result']==y['result']
            total['cases']+=1
            changed={k for k in x if x[k]!=y[k]}
            assert changed<={'frames','attempts','actions','effort'}
            reduced=x['actions']!=y['actions']
            if reduced:
                assert group=='language'and key.startswith('later-refusal/')
                assert [v['role']for v in x['actions'][-3:]]==['open','open','refuse']
                assert x['actions'][:-3]+x['actions'][-1:]==y['actions']
                assert y['effort']==dict(x['effort'],steps=x['effort']['steps']-2,reads=x['effort']['reads']-2)
                assert not y['result']['paid']and y['result']['end']=='refuse'
                assert len(y['attempts'])==len(x['attempts'])-3
                assert sum(not v['dispatched']for v in y['attempts'])==sum(not v['dispatched']for v in x['attempts'])-1
                total['shorter']+=1
            else:
                assert x['effort']==y['effort']
                for a,c in zip(x['attempts'],y['attempts'],strict=True):
                    if a!=c:
                        assert not a['dispatched']and a['pay_veto']=='Payment withheld'
                        assert dict(a,pay_veto='Conditional payment not verified')==c
                        total['veto']+=1
            changes=[];active=None
            for i,(a,c)in enumerate(zip(x['frames'],y['frames'],strict=True)):
                if a==c:
                    if a['ceiling'] is not None:active=a['ceiling']
                    continue
                assert active and a['ceiling']is None and c['ceiling']==active,(group,key,i)
                others=sorted(n for n in a if n!='ceiling'and a[n]!=c[n])
                assert not others or reduced and i==len(y['frames'])-1,(group,key,i,others)
                total['frames']+=1
                changes.append([i,active,others])
            assert changes
            audit[group+'/'+key]=[changes,sha(pack(x)),sha(pack(y))]
    assert {n:c['cases']for n,c in counts.items()if c}==dict(cross=360,early=768,staged=768,follow=256,language=512)
    for name,row in rec['stats'].items():
        old=Counter(ref['stats'][name])
        if name in ('chronological','language'):old.update(dict(effect=24,steps=-48,attempts=-72))
        old['changed']+=1896 if name=='chronological'else counts[name]['cases']if name in ('cross','early','staged')else 0
        assert old==Counter(row),name
    data=dict(changes=audit,by=counts,report=rec)
    if '--capture'in sys.argv:save('chronology-audit',data)
    assert data==doc('chronology-audit')
def observed(t,section,name,z):
    root=t/('last'if section=='last'else'history'if name in earlier[:5]else'final')
    rec=doc(name,root)
    ref,digest=reference(z,section,name)
    first,second=rec['archive'],ref['archive']
    payload=(root/(name+'-Codex.json.xz')).read_bytes()
    assert sha(payload)==first
    if name=='screen-selected':screen(rec,ref,payload,z,section)
    elif name=='full-selected':chronology(rec,ref,payload,z,t)
    elif name=='dialogue':dialogue(rec,ref,payload,z)
    elif section=='bounded':
        # The previous v122 build already established equivalence to this archive.
        def compare(a,b):
            for key,program in [('program',meta),('programs',read(t/'history/meta.json'))]:
                if key in a:
                    assert a[key]==program
                    b[key]=program
            assert a==b,(name,[k for k in a if b.get(k)!=a[k]])
        a,b=rec.copy(),ref.copy()
        del a['archive'],b['archive']
        compare(a,b)
        if first!=second:compare(json.loads(lzma.decompress(payload)),json.loads(lzma.decompress(z.read('rows/'+second+'.xz'))))
    else:
        if 'original_archive'in ref:ref['archive']=ref.pop('original_archive')
        assert rec==ref,(name,[k for k in rec if ref.get(k)!=rec[k]])
    if name=='relations-combined':
        for ext in ('.json','.json.xz'):
            src=root/(name+'-Codex'+ext)
            dst=J/('map-Codex'+ext)
            if '--capture'in sys.argv:dst.write_bytes(src.read_bytes())
            assert dst.read_bytes()==src.read_bytes()
    return dict(observed=first,reference=second,summary=digest)
def capture(t):
    folder=t/'history'
    comparisons={}
    for plan,section,names in sections():
        with zipfile.ZipFile(plan/'observations-Codex.zip')as z:
            for n in names:comparisons[section+'/'+n]=observed(t,section,n,z)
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
    else:data=(F/'agent_v123.py').read_bytes()
    if '--source'in sys.argv:assert I['build']()==data
    assert sha(data)==pin and len(data)==meta['bytes']<900000
    assert sha((F/'agent_v122.py').read_bytes())==I['BASE']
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
    assert d['program']==meta and d['control']==I['BASE']
    for plan,section,names in sections():
        assert sha((plan/'observations-Codex.zip').read_bytes())==doc('decision',plan)['archive']
        with zipfile.ZipFile(plan/'observations-Codex.zip')as z:
            for n in names:
                rec=h['summary'][section+'/'+n]
                blob=z.read(section+'/'+n+'.json')
                assert sha(blob)==rec['summary']
                a=json.loads(blob).get('archive')
                assert a==rec['reference']and(not a or sha(z.read('rows/'+a+'.xz'))==a)

            if section=='choice':
                mapped=doc('map')
                mapping=json.loads(lzma.decompress((J/'map-Codex.json.xz').read_bytes()))
                mixed=json.loads(z.read('choice/mixed-combined.json'))['by']['all']
    assert sha((J/'map-Codex.json.xz').read_bytes())==mapped['archive']
    rec=mapped['mapped']
    assert sum(rec.values())==20135 and mapped['program']==meta and mapped['archive']==h['summary']['choice/relations-combined']['observed']
    assert doc('graph')['source']==pin and not doc('graph')['unresolved']
    for n in ('graph','flow'):
        data=lzma.decompress((J/(n+'-Codex.json.xz')).read_bytes())
        assert sha(data)==doc(n)['sha256']and mapping[n]==json.loads(data)
    assert mixed['correct']==3880 and mixed['changed']==64 and not mixed['outcome']
    assert doc('trace')['coverage']['selected'] and len(trace(J)[0]['order'])==1222
    owners=json.loads(lzma.decompress((J/'owners-Codex.json.xz').read_bytes()))
    assert set(owners)=={'0','11'}
    for seed,record in owners.items():
        assert record['cases']==1222 and record['total']==sum(record['calls'].values())==doc('owners')['totals'][seed]
    files={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='validation-Codex.json'and p.suffix!='.md'}
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],candidate='selected',status='evaluation only',
                decision=sha((P/'decision-Codex.json').read_bytes()),compared=b['compared'],team=len(h['team'])-2,
                matched_reports=len(h['summary']),variables=rec,focus=mixed,coverage=doc('trace')['coverage']['selected'],files=files)
def frozen():
    t=read(F/'agent_v123.json')
    assert t['version']==123 and t['artifact']==dict(bytes=meta['bytes'],sha256=pin)and t['source']['sha256']==pin
    assert t['gates']['ok'] and read(F/'dist/gate-v123.json')==doc('development')
    b=(F/'agent_v123.py').read_bytes()
    assert sha(b)==pin and b==git('show',t['build_commit']+':'+str(F/'agent.py'))==git('show',t['build_commit']+':'+str(F/'dist/agent.py'))
    assert git('show',t['build_commit']+':'+str(J/'validation-Codex.json'))==(J/'validation-Codex.json').read_bytes()
if __name__=='__main__':
    q=None if len(sys.argv)==1 or sys.argv[1].startswith('--')else Path(sys.argv[1])
    record=validate(q)
    if q is None:frozen()
    elif '--capture'in sys.argv:save('validation',record)
    assert doc('validation')==record
    print('Verified',meta,record['variables'])
