"""Verify the frozen v118 control and the evidence for the next scoped experiment."""
from collections import Counter
from pathlib import Path
import sys,runpy,csv,io,lzma,json,ast
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
D=K/'final'
B=K.parent/'v118-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
R=runpy.run_path(str(K.parent/'v112-plan/decision-Codex.py'))
P=runpy.run_path(str(K/'panels-Codex.py'))
T=runpy.run_path(str(K/'trials-Codex.py'))
sha,git,read,F=[I[k]for k in ('sha','git','read','F')]
freeze=T['freeze']
pin='0b482f28a37aa5acd7f6376bc27bf75a45fdae06440b840b73baf774f37534ef'
def doc(n,d=K):return R['doc'](n,d)
def raw(n,d=K):return R['raw'](n,d)
def save(p,v):p.write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
def capture(q):
    assert read(q/'meta.json')==doc('bindings',D)['programs']
    for name,p in read(q/'meta.json').items():
        assert sha((q/f'arms/{name}.py').read_bytes())==p['sha256']
    old=doc('history',B)
    for name in (*old['archives'],'combined','base-retained','selected-retained'):
        for ext in ('.json','.json.xz'):
            path=name+'-Codex'+ext
            (D/path).write_bytes((q/path).read_bytes())
    h=dict(builder=read(q/'builder.json'),team=(q/'team.txt').read_text().splitlines(),independent=read(q/'gates.json'),
           program=read(q/'meta.json')['selected'],contracts=doc('contracts',q),revisions=doc('combined',q),
           archives={k:doc(k,D)['archive']for k in old['archives']},reverse=(q/'reverse.log').read_text().splitlines())
    save(D/'history-Codex.json',h)
def wait_frames(x,y,field):
    assert dict(x,**{field:y[field]})==y
    assert len(x[field])==len(y[field])
    changed=0
    for a,b in zip(x[field],y[field]):
        if a==b:continue
        assert a.get('mandate')==''and b==dict(a,mandate='hold'),(a,b)
        changed+=1
    assert changed
    return changed
def screen(t,c):
    assert not raw('screen-selected',B)
    changes=raw('screen-selected',D)
    assert {n:len(v)for n,v in changes.items()}==dict(field=64,studio=64,scope=16)
    assert t['results'].keys()==c['results'].keys()
    count=0
    for n,r in t['results'].items():
        old=c['results'][n]
        if n not in changes:assert r==old
        else:
            assert r['n']==old['n']and r['baseline']==old['observed']
            assert r['changes']['n']==r['changes']['correct']==len(changes[n])
            for case,x,y in changes[n].values():
                assert case['answers']==['Please wait.']
                count+=wait_frames(x,y,'frames')
    assert count==504
    profile=json.loads(lzma.open(D/'profile-changes-Codex.json.xz').read())
    assert set(profile)==set(changes)
    for n,subset in profile.items():
        assert len(subset)==2 and all(changes[n][k]==v for k,v in subset.items())
def quantities(t,c):
    assert t['panels'].keys()==c['panels'].keys()
    x,y=raw('products',B),raw('products',D)
    assert not x['pairs']and dict(x,pairs=y['pairs'])==y
    for n,r in t['panels'].items():
        prev=c['panels'][n]
        if n!='pairs':assert r==prev
        else:
            assert r['stats']==dict(prev['stats'],changed=96)
            assert r['control']==prev['control']==prev['observed']
    rows=raw('states',D)['rows']
    assert len(rows)==96 and rows.keys()==y['pairs'].keys()
    assert sum(wait_frames(v['base'],v['selected'],'states')for v in rows.values())==336
    for k,v in rows.items():
        z=v['selected']
        assert sha(P['pack'](z['states']))==y['pairs'][k]['states']
        assert sha(P['pack'](z['actions']))==y['pairs'][k]['actions']
        assert sha(P['pack'](z['attempts']))==y['pairs'][k]['proposals']
        assert sha(P['pack'](z['local_inference']))==y['pairs'][k]['prompts']
        assert all(z[a]==y['pairs'][k][a]for a in ('contacts','result','effort'))
def retained(t,c):
    r=runpy.run_path(str(K.parent/'v107-plan/retained-Codex.py'))
    controls={}
    for arm,m,summary in [('base',I['META'],c),('selected',t['program'],t)]:
        key=arm+'-retained'
        z=raw(key,D)
        assert doc(key,D)['results']==summary['results']and z['program']==m
        assert r['report']((D/(key+'-Codex.json.xz')).read_bytes())==doc(key,D)
        controls[arm]=z['results']
    x,y=controls['base'],controls['selected']
    assert dict(x,contrast=y['contrast'])==y
    a,b=x['contrast']['delta'],y['contrast']['delta']
    assert a.keys()<=b.keys()
    changes={k:v for k,v in b.items()if a.get(k)!=v}
    assert len(changes)==2
    for k,(case,old,new)in changes.items():
        before=a[k][2]if k in a else old
        wait_frames(before,new,'frames')
def history(meta):
    old=doc('history',B)
    h=doc('history',D)
    assert h['program']==meta
    for name in (*old['archives'],'combined'):
        t,c=doc(name,D),doc(name,B)
        if name!='combined':assert h['archives'][name]==t['archive']
        assert t['archive']==sha((D/(name+'-Codex.json.xz')).read_bytes())
        if name in ('products','screen-selected'):
            assert t['program']==meta
            if name=='products':quantities(t,c)
            else:screen(t,c)
        elif 'programs'in t:
            assert t['programs']['selected']==meta and t['stats']['selected']==c['stats']['selected'],name
            x,y=raw(name,D),raw(name,B)
            key='delta'if 'delta'in x else 'rows'
            assert x[key]['selected']==y[key]['selected'],name
            assert x.get('inputs')==y.get('inputs')and x.get('base')==y.get('base'),name
        else:assert t==dict(c,program=meta),name
    assert sum(r['n']for r in doc('screen-selected',D)['results'].values())==39554
    t=h['revisions']
    assert t==doc('combined',D)and raw('combined',D)['digests']==t['digests']
    assert t['digests']['base']==t['digests']['selected']==old['revisions']['digests']['selected']
    assert doc('dialogue',D)['orders']==[0,1,2]
    assert [i for k,i in t['orders']if k=='selected']==[0,1,2]
    c=h['contracts']
    assert c['program']==c['retained']['program']==c['sellers']['program']==meta
    for k in ('dialogue','scaled','scale-actors','scale-scope','wide'):assert c[k]==old['contracts'][k]
    retained(c['retained'],old['contracts']['retained'])
    assert c['sellers']['records']==old['contracts']['sellers']['records']
    b,g,team=h['builder'],h['independent'],h['team']
    assert b['ok']and b['similarity_ok']and b['compared']>=176 and b['artifact_sha256']==g['sha256']==pin
    assert b['source_bytes']==b['artifact_bytes']==meta['bytes']==899258
    assert team[0].startswith('artifact '+pin)and team[-1]=='worst 0'and len(team)>=196
    assert g==dict(old['independent'],**meta,team=g['team'])and g['current_passed']==49
    assert doc('pricing',D)==doc('pricing',B)
    assert all(v==doc('partial',B)['results']['selected']for v in doc('partial',D)['results'].values())
    assert doc('order',D)==doc('order',B)
    before=raw('baskets',B)
    for k,by in raw('baskets',D).items():assert all(r==before[k]['selected']for r in by.values())
    assert h['reverse']==['reverse '+a+' '+doc(a+'-visits')['digest']for a in ('base','joined')]
    return dict(compared=b['compared'],team=len(team)-2,independent=g['current_passed'],archives=h['archives'])
def coverage():
    buf=io.StringIO()
    w=csv.writer(buf,delimiter='\t',lineterminator='\n')
    axes='shape detail route capacity mode ending fee_change cap goal'.split()
    effects='steps edits reads models cost'.split()
    w.writerow(['group','case',*axes,'due','v118_errors','trial_errors','v118_charge','trial_charge',
                *[a+'_'+m for m in effects for a in ('v118','trial')],'change'])
    rows=Counter()
    for name in ('main','timing','later'):
        main=name=='main'
        timed=name in ('timing','later')
        t=raw('base-visits')if main else raw(name,D)
        before=t['rows']if main else t['rows']['base']
        after=before|raw('joined-visits')['rows']if main else t['rows']['selected']
        assert before.keys()==after.keys()
        for key,old in sorted(before.items()):
            n,k=key.split('/',1)
            c=t['inputs'][n][k]if main else t['inputs'][key if timed else k]
            trial=after[key]
            a,z=old['visit'],trial['visit']
            assert a['contacts']==z['contacts']and a['local_inference']==z['local_inference']
            assert all(z['effort'][m]<=a['effort'][m]for m in effects)
            assert z['result']['end']and z['effort']['steps']<=c['cap']
            assert set(trial['errors'])<=set(old['errors'])
            if timed:
                for r in (old,trial):
                    assert len(r['events'])==len(c['answers'])
                    assert len([b for b in r['visit']['actions'][:r['events'][1][0]]if b['role']=='cart'and not b['refused']])==1
                assert old['events'][0]==trial['events'][0]
                assert a['actions'][:old['events'][1][0]]==z['actions'][:trial['events'][1][0]]
            prev,now=a['result'],z['result']
            if prev!=now:
                assert old['errors']and old['errors']!=trial['errors']
                assert not now['charge']and not now['receipt']
                payment=bool(prev['charge'])
                edit=prev['cart']!=now['cart']
                if edit:
                    assert 'unwanted edit'in old['errors']or 'unauthorized edit'in old['errors']
                    assert len(now['writes'])<len(prev['writes'])
                if payment:assert 'unwanted payment'in old['errors']or 'unauthorized payment'in old['errors']
                assert edit or payment
                kind='both'if edit and payment else 'edit'if edit else 'payment'
            elif a!=z:
                assert dict(a,states=z['states'])==z
                kind='state'
            else:kind='same'
            rows[name+'/'+kind]+=1
            w.writerow([name,key,*[c[m]for m in axes],c['expected']['charge'],
                     *[','.join(y['errors'])for y in (old,trial)],prev['charge'],now['charge'],
                     *[v['effort'][m]for m in effects for v in (a,z)],kind])
    assert [rows['main/'+k]for k in ('same','payment','edit','both','state')]==[3880,0,0,0,0]
    assert sum(rows.values())==3880+488+112
    return buf.getvalue(),rows
def comparisons():
    meta=doc('bindings',D)['programs']
    assert meta['selected']==meta['joined']and meta['base']==I['META']and meta['joined']['sha256']==pin
    base=raw('base-visits')
    shops,previous=P['E']['groups']()
    assert base['inputs']=={n:g for n,(_,g)in shops.items()}and all(base['rows'][k]==v for k,v in previous.items())
    score=P['R']['score']
    for name in ('base','compact',*T['variants']):
        t=doc(name+'-visits')
        rows=base['rows']|raw(name+'-visits')['rows']
        assert t['program']==meta[name] and t['digest']==sha(P['pack'](rows))
        assert t['by']==score(shops,base['rows'],rows)
        if name in ('base','joined'):
            separate=doc('separate',D)[name]
            assert set(separate)==set(shops)
            for group,(_,deck)in shops.items():
                sample={group+'/'+k:rows[group+'/'+k]for k in deck}
                assert separate[group]==dict(n=len(deck),digest=sha(P['pack'](sample)))
        if name!='base':
            rev=doc(name+'-revisions')
            assert rev['program']==meta[name]and rev['stats']['n']==3080
            delta=raw(name+'-revisions')
            assert sum(map(len,delta.values()))==rev['stats']['changed']
            if name in ('compact','joined','limited','keep','cap','attr','terms','cancel'):assert not delta,name
    assert not raw('compact-visits')['rows'] and not raw('joined-visits')['rows']
    perturbations(base,shops)
    losses,summary=runpy.run_path(str(K/'losses-Codex.py'))['build']()
    assert losses==(K/'losses-Codex.tsv').read_text()
    return meta['joined']
def additional(meta):
    C=runpy.run_path(str(K/'conditions-Codex.py'))
    table=io.StringIO()
    w=csv.writer(table,delimiter='\t',lineterminator='\n')
    w.writerow(['group','case','request','replies','may_pay','should_edit','v118_errors','trial_errors',
        'v118_charge','trial_charge','v118_cart','trial_cart','v118_reads','trial_reads','v118_steps','trial_steps','gained','lost'])
    stats={}
    for name,size,correct in [('conditions',464,308),('air',384,176),('ceiling',192,144)]:
        data=raw(name)
        inputs=data['inputs']
        info=doc(name)['by']
        base=data['rows']['base']
        assert len(base)==len(inputs)==size
        if name!='ceiling':
            _,initial,ref=C['air'if name=='air'else'controls']()
            assert initial==inputs
            assert all(base[k]['visit']==v for k,v in ref.items())
            assert not data['rows']['compact']
            assert all(doc(name)['programs'][a]==meta['joined'if a=='lookup'else a]for a in data['rows'])
            traces=raw(name+'-trace')
            for arm,records in traces.items():
                assert len(records)==doc(name+'-trace')['counts'][arm]
                for k,events in records.items():
                    assert events[0]['name']=='read_request'and any(e['name']=='act'for e in events)
                    assert k in inputs
        for arm,delta in data['rows'].items():
            rows=base|delta
            assert rows.keys()==inputs.keys()
            all_=info[arm]['all']
            counts=Counter()
            for k,c in inputs.items():
                r=rows[k]
                v=r['visit']
                e=C['score'](c,v)
                assert e==r['errors']
                comp=data['rows']['joined'][k]if name=='ceiling'and arm not in ('base','joined')else base[k]
                a=comp['visit']
                before=comp['errors']
                counts.update(n=1,correct=int(not e),new=int(bool(set(e)-set(before))),lost=int(not before and bool(e)))
                counts.update(e)
                if arm!='joined':continue
                assert not set(e)-set(before)
                assert a['contacts']==v['contacts']and a['local_inference']==v['local_inference']
                for field in ('reads','edits','steps','cost','requests','models'):
                    assert v['effort'][field]<=a['effort'][field],(name,k,field)
                x,y=a['result'],v['result']
                assert not y['charge']or x['charge']==y['charge']
                if not before:assert x==y,(name,k)
                if x['cart']!=y['cart']:assert 'edit'in before and not y['accepted']
                if x['charge']!=y['charge']:assert 'payment'in before and not y['receipt']
                w.writerow([name,k,c['request'],json.dumps(c['answers']),c['pay'],c['edit'],','.join(before),','.join(e),
                    x['charge'],y['charge'],x['cart'],y['cart'],a['effort']['reads'],v['effort']['reads'],
                    a['effort']['steps'],v['effort']['steps'],int(bool(before)and not e),int(not before and bool(e))])
            assert all(all_.get(k,0)==v for k,v in counts.items()),(name,arm,counts)
        stats[name]=info['joined']['all']
        assert stats[name]['correct']==correct
    assert doc('conditions')['by']['all']['all']['lost']==56
    assert doc('air')['by']['strict']['all']['lost']==44
    assert doc('ceiling')['by']['always']['all']['lost']==4
    assert doc('ceiling')['by']['both']['all']['correct']==180
    assert doc('guard')['rows']['joined']['reduce/set/1/plastic']['sent']
    assert not doc('guard')['rows']['mixed']['reduce/set/1/plastic']['sent']
    return table.getvalue(),stats
def perturbations(base,shops):
    t=doc('interruptions')
    d=raw('interruptions')
    rows={k:base['rows'][k]for k in d['keys']}
    assert set(t['groups'])=={k.rsplit('/',3)[0]for k,r in base['rows'].items()if r['errors']}
    assert set(t['groups'])=={k.rsplit('/',3)[0]for k,r in rows.items()if r['errors']}
    for arm,delta in d['delta'].items():
        assert P['R']['score'](shops,rows,rows|delta)==t['by'][arm]
        program=runpy.run_path(str(K.parent/'v118-plan/trials-Codex.py'))['trial']((F/'agent_v118.py').read_text(),arm.split())
        assert t['programs'][arm]['sha256']==sha(program.encode())
    assert doc('duties')['stats']['observe']['all']['charge']==11
    assert doc('duties')['stats']['verb']['all']['new_charge']==22
    assert len(raw('causes')['compound'])==152 and len(raw('causes')['product'])==267
    assert doc('ownership',D)['base']==doc('ownership',D)['selected']
    stats=doc('extraction')['stats']
    assert all((v['exact'],v['literal'],v['lost'],v['changed'])==(24,144,0,[])for v in stats.values())
    events=raw('trace-pairs',D)
    assert len(events)==len(rows)and set(events)==set(rows)
    assert all(v[a]['replies']for v in events.values()for a in ('base','selected'))
    assert doc('timing',D)['by']['selected']['correct']==436
    assert doc('later',D)['by']['selected']['correct']==68
def sources():
    for path in (F/'agent_v118.py',F/'agent_v118.json',F/'dist/gate-v118.json',B/'validation-Codex.json'):
        assert path.read_bytes()==git('show',freeze+':'+str(path))
    assert sha((F/'agent_v118.py').read_bytes())==I['PIN']
    t=doc('bindings',D)
    allow={'read_items','read_budget','note_reply','act'}
    for name,s in T['sources']():
        assert sha(s.encode())==t['programs'][name]['sha256']
        if name=='compact':
            reference=ast.parse(s)
            stable=s.splitlines(keepends=True)
            permitted={k:I['method'](reference,k)for k in allow}
        if name in T['variants']:
            lines=s.splitlines(keepends=True)
            tree=ast.parse(s)
            changes=set()
            for k,old in sorted(permitted.items(),key=lambda x:-x[1].lineno):
                new=I['method'](tree,k)
                replacement=stable[old.lineno-1:old.end_lineno]
                if lines[new.lineno-1:new.end_lineno]!=replacement:changes.add(k)
                lines[new.lineno-1:new.end_lineno]=replacement
            assert lines==stable and changes
            if name=='joined':assert changes==allow-{'act'}
    for r in t['summary'].values():assert r['matched']+r['changed']==19486 and not r['unmatched']
    assert raw('bindings',D)['selected']['new']
    assert doc('states',D)['changes']==[["mandate","''","'hold'",336]]
    assert json.loads(json.dumps(runpy.run_path(str(K/'origins-Codex.py'))['audit']()))==doc('origins')
    assert runpy.run_path(str(K/'literals-Codex.py'))['build']()==(K/'literal-sites-Codex.tsv').read_text()
    assert runpy.run_path(str(K/'profile-diff-Codex.py'))['compare']()==doc('profile-diff')
    g=doc('graph',D)
    assert g['source']==pin and not g['unresolved']and g['name_slots']==19614 and g['fields']==619
    assert g['sha256']==t['graph']
    for name in ('graph','flow','trace'):
        assert sha(lzma.open(D/(name+'-Codex.json.xz')).read())==doc(name,D)['sha256']
    assert len(lzma.open(D/'variables-Codex.tsv.xz').read().splitlines())==19615
    assert len((D/'state-Codex.tsv').read_text().splitlines())==620
    runpy.run_path(str(K/'dependencies-Codex.py'))['main']()
    return t['summary']['selected']
def main():
    write=len(sys.argv)>1
    if write:capture(Path(sys.argv[1]))
    v=sources()
    meta=comparisons()
    extra,observed=additional(doc('bindings',D)['programs'])
    if write:(K/'properties-Codex.tsv').write_text(extra)
    assert (K/'properties-Codex.tsv').read_text()==extra
    h=history(meta)
    table,summary=coverage()
    if write:(K/'coverage-Codex.tsv').write_text(table)
    assert (K/'coverage-Codex.tsv').read_text()==table
    files={str(p.relative_to(K)):sha(p.read_bytes())for p in sorted(K.rglob('*'))if p.is_file()and p.name!='decision-Codex.json'and p.suffix not in ('.pyc','.md')}
    record=dict(control=I['META'],freeze=freeze,arm='joined',candidate=meta,history=h,variables=v,changes=summary,properties=observed,
                files=files,status='approved for implementation and repeat evaluation only')
    if write:save(K/'decision-Codex.json',record)
    assert doc('decision')==record
    print('Verified',meta,summary,h['compared'],h['team'])
if __name__=='__main__':main()
