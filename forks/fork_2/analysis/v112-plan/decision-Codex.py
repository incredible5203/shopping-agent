"""Pin disposable arms and reconcile observed gains, costs, lost controls and historical coverage."""
from pathlib import Path
import json,lzma,sys,runpy,hashlib
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=K.parent/'v111-build'
F=B.parents[1]
I=runpy.run_path(str(B/'implement-Codex.py'))
T=runpy.run_path(str(K/'trials-Codex.py'))
G=runpy.run_path(str(K.parent/'v94-dependencies/graph-Codex.py'))
sha,git,read=I['sha'],I['git'],I['read']
def doc(name,d=K):return read(d/(name+'-Codex.json'))
def raw(name,d=K):
    b=(d/(name+'-Codex.json.xz')).read_bytes()
    assert sha(b)==doc(name,d)['archive']
    return json.loads(lzma.decompress(b))
def historical(q,arm):
    meta=read(q/'meta.json')[arm]
    result={}
    for name in ('screen-'+arm,'combined','approval','constraints','products','full-'+arm,'dialogue'):
        t=doc(name,q);x=raw(name,q)
        n=name.replace('-'+arm,'-joint')
        c=doc(n,B)
        if 'programs'in t:
            assert t['programs'][arm]==meta and t['stats'][arm]==c['stats']['joint']
            typ='delta'if 'delta'in x else 'rows'
            y=raw(n,B)
            assert x[typ][arm]==y[typ]['joint']
            if 'base'in x:assert x['base']==y['base'] and x['inputs']==y['inputs']
        else:
            assert t['program']==meta and c==dict(t,program=c['program'],**({'arm':'joint'}if 'arm'in t else {}))
        result[name]=t['archive']
    t=doc('contracts',q)
    c=doc('contracts',B)
    assert t['program']==t['retained']['program']==t['sellers']['program']==meta
    for name in ('dialogue','scaled','scale-actors','scale-scope','wide'):assert t[name]==c[name]
    assert t['retained']['results']==c['retained']['results']
    seller=runpy.run_path(str(K.parent/'v107-plan/sellers-Codex.py'))
    for key,row in t['sellers']['records'].items():
        target=seller['D']['unpack'](K.parent/'v104-plan'/(key+'-Codex.json.xz'))
        obs={k:v if k=='cases' else {arm:v['renew']} for k,v in target.items()}
        assert len(obs['cases'])==row['n'] and sha(seller['pack'](obs))==row['digest']
    b,g,team=read(q/'builder.json'),read(q/'gates.json'),(q/'team.txt').read_text().splitlines()
    assert b['ok'] and b['similarity_ok']and b['compared']>=169 and b['artifact_sha256']==g['sha256']==meta['sha256']
    assert meta['bytes']==b['artifact_bytes']==b['source_bytes']==g['bytes']<900000
    assert team[0].startswith('artifact '+meta['sha256']) and team[-1]=='worst 0'and len(team)>=189
    prior=doc('independent',B)
    assert g==dict(prior,**meta,team=g['team']) and g['current_passed']==49 and g['transport_equal']
    return dict(arm=arm,program=meta,archives=result,contracts=t,builder=b,independent=g,team=team)
def permission(q):
    result={}
    meta=doc('authority')['programs']
    # Each opening-only hypothesis edits existing lines without moving a scope.
    for arm in ('base','selected'):
        source=(q/f'arms/{arm}.py').read_bytes()
        control=G['bytecode'](source)
        for suffix in ('-only','-pause','-read'):
            name=arm+suffix
            data=(q/f'arms/{name}.py').read_bytes()
            assert sha(data)==meta[name]['sha256']
            new=G['bytecode'](data)
            assert new.keys()==control.keys()
            changed={k:dict(before=control[k],after=new[k])for k,v in new.items()if v!=control[k]}
            assert {k.split('@')[0] for k in changed}<={'Runtime.act','Loom.buy_holds'}
            result[name]=dict(program=meta[name],scopes=changed)
            if arm=='selected':
                key='screen-'+name
                assert not raw(key,q)
                t=doc(key,q)
                assert t['program']==meta[name] and t['results']==doc('screen-joint',B)['results']
                result[name]['screen']=t['archive']
    return result
def coverage():
    rows=raw('entry')['rows']
    head='panel case before after old_paid paid old_edited edited old_calls calls old_models models old_active active'.split()
    lines=['\t'.join(head)]
    for group,by in rows['selected'].items():
        for key,r in sorted(by.items()):
            old=rows['base'][group][key]
            b,t=old['outcome'],r['outcome']
            pair=[group,key,b['correct'],t['correct'],b['paid'],t['paid'],b['edits'],t['edits'],len(b['calls']),len(t['calls']),len(b['models']),len(t['models'])]
            pair.extend(json.dumps(next((e['active']for e in v['trace']if e['tool']=='cart_set'),None))for v in (old,r))
            lines.append('\t'.join(map(str,pair)))
    assert len(lines)==253
    return '\n'.join(lines)+'\n'
def capture(q):
    (K/'coverage-Codex.tsv').write_text(coverage())
    d=dict(selected=historical(q/'final','selected'),paired=historical(q/'next','paired'))
    x=permission(q/'final/permission')
    b=lzma.compress(json.dumps(x,sort_keys=True,separators=(',',':')).encode(),preset=3)
    (K/'permission-Codex.json.xz').write_bytes(b)
    (K/'permission-Codex.json').write_text(json.dumps(dict(archive=sha(b),changes={k:sorted(v['scopes'])for k,v in x.items()}),indent=1,sort_keys=True)+'\n')
    (K/'history-Codex.json').write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
def verify():
    pin='8b964108c9839c8b85ce9c528c7604bb42cbb522'
    for name in ('agent_v111.py','agent_v111.json','dist/gate-v111.json','agent.py','dist/agent.py'):
        rawfile=git('show',pin+':'+str(F/name))
        if name.endswith('.py'):assert sha(rawfile)==T['PIN']
        if name not in ('agent.py','dist/agent.py'):assert rawfile==(F/name).read_bytes()
    for path,digest in doc('validation',B)['files'].items():assert sha((B/path).read_bytes())==digest
    meta=doc('evidence')['programs']
    for name,s in T['build']().items():
        b=s.encode()
        assert meta[name]==dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        compile(s,'scratch','exec')
    assert doc('graph')['source']==meta['selected']['sha256']
    assert sha(lzma.open(K/'graph-Codex.json.xz').read())==doc('graph')['sha256']
    assert doc('bindings')['programs']==meta==raw('entry')['programs']
    assert all(not r['unmatched']and r['matched']+r['changed']+r.get('removed',0)==19168 for r in doc('bindings')['summary'].values())
    assert len(raw('bindings'))==11
    a=raw('causes')
    assert len(a['product'])==324 and len(a['compound'])==152
    assert sum('unauthorized payment'in v['errors'] for v in a['product'].values())==40
    assert sum('unauthorized payment'in v['visit']['errors']for v in a['compound'].values())==11
    assert (K/'coverage-Codex.tsv').read_text()==coverage()
    rows=raw('entry')['rows']
    assert rows['base']==rows['compact']==rows['fresh']==rows['cache'] and rows['selected']==rows['metric']==rows['paired']
    for g,n in [('main',96),('adverse',28),('fresh',128)]:
        cases=rows['selected'][g]
        assert len(cases)==n and all(r['outcome']['correct']for r in cases.values())
        for key,row in cases.items():
            b=rows['base'][g][key]['outcome']
            assert b['wrong_edit']==row['outcome']['wrong_edit']
    evidence=raw('evidence')
    for key,n in [('measure',2352),('records',760)]:
        assert len(evidence['selected'][key])==n and all(r[-1]==r[-2]for r in evidence['selected'][key])
    for key in ('multi','stress'):
        for a,b in zip(evidence['base'][key],evidence['selected'][key],strict=True):
            assert a[:3]==b[:3] and (a[2]!=a[3] or b[2]==b[3])
    assert sum(r[2]and not r[3]for r in evidence['block']['multi'])==2
    assert all(v['correct']for rs in evidence['selected']['refresh'].values()for v in rs)
    assert all(not v['selected']['wrong']for v in doc('cost').values())
    pref=doc('prefilled')
    empty=doc('authority')['results']
    for arm in ('base','selected'):
        for label in ('Do not edit my cart.','Leave my cart alone.'):
            assert empty[arm]['entry']['Buy a vial. '+label]['edits']==1
            r=empty[arm+'-read']['entry']['Buy a vial. '+label]
            assert not r['edits']and not r['paid']
            for plan in ('blind','read first','read only'):
                r=pref[arm+'-read'][label+'/'+plan]
                assert not r['edits']and r['paid']
            assert not pref[arm+'-only'][label+'/read first']['paid']
            assert not pref[arm+'-pause'][label+'/blind']['paid']
    assert len(raw('permission'))==6
    for arm,row in doc('history').items():
        assert row['program']==meta[arm] and row['independent']['sha256']==meta[arm]['sha256']==row['builder']['artifact_sha256']
        assert row['builder']['ok'] and row['independent']['current_passed']==49
    files={p.name:sha(p.read_bytes())for p in K.iterdir()if p.is_file()and p.suffix!='.md' and p.name!='decision-Codex.json'}
    return dict(control=meta['base'],freeze=pin,selected='selected',candidate=meta['selected'],separate='selected-read',files=files)
if __name__=='__main__':
    if len(sys.argv)>1:capture(Path(sys.argv[1]))
    report=verify()
    if len(sys.argv)>1:(K/'decision-Codex.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    assert doc('decision')==report
    print('Verified',report['candidate'],len(report['files']))
