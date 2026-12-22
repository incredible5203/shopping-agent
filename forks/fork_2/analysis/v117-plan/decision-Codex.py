"""Verify the frozen v116 control and the evidence for the next scoped experiment."""
from collections import Counter
from pathlib import Path
import sys,runpy,csv,io,lzma,json,ast
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
D=K/'final'
B=K.parent/'v116-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
R=runpy.run_path(str(K.parent/'v112-plan/decision-Codex.py'))
P=runpy.run_path(str(K/'panels-Codex.py'))
T=runpy.run_path(str(K/'trials-Codex.py'))
sha,git,read,F=[I[k]for k in ('sha','git','read','F')]
freeze=T['freeze']
pin='443608483b663620abac522cc8b841aede5de61b841e75874f266094277fe038'
def doc(n,d=K):return R['doc'](n,d)
def raw(n,d=K):return R['raw'](n,d)
def save(p,v):p.write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
def capture(q):
    assert read(q/'meta.json')==doc('bindings',D)['programs']
    for name,p in read(q/'meta.json').items():
        assert sha((q/f'arms/{name}.py').read_bytes())==p['sha256']
    old=doc('history',B)
    for name in (*old['archives'],'combined'):
        for ext in ('.json','.json.xz'):
            path=name+'-Codex'+ext
            (D/path).write_bytes((q/path).read_bytes())
    h=dict(builder=read(q/'builder.json'),team=(q/'team.txt').read_text().splitlines(),independent=read(q/'gates.json'),
           program=read(q/'meta.json')['selected'],contracts=doc('contracts',q),revisions=doc('combined',q),
           archives={k:doc(k,D)['archive']for k in old['archives']},reverse=(q/'reverse.log').read_text().splitlines())
    save(D/'history-Codex.json',h)
def history(meta):
    old=doc('history',B)
    h=doc('history',D)
    assert h['program']==meta
    for name in (*old['archives'],'combined'):
        t,c=doc(name,D),doc(name,B)
        if name!='combined':assert h['archives'][name]==t['archive']
        assert t['archive']==sha((D/(name+'-Codex.json.xz')).read_bytes())
        if 'programs'in t:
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
    assert c['retained']['results']==old['contracts']['retained']['results']
    assert c['sellers']['records']==old['contracts']['sellers']['records']
    b,g,team=h['builder'],h['independent'],h['team']
    assert b['ok']and b['similarity_ok']and b['compared']>=174 and b['artifact_sha256']==g['sha256']==pin
    assert b['source_bytes']==b['artifact_bytes']==meta['bytes']==899984
    assert team[0].startswith('artifact '+pin)and team[-1]=='worst 0'and len(team)>=194
    assert g==dict(old['independent'],**meta,team=g['team'])and g['current_passed']==49
    assert doc('pricing',D)==doc('pricing',B)
    assert all(v==doc('partial',B)['results']['selected']for v in doc('partial',D)['results'].values())
    assert doc('order',D)==doc('order',B)
    before=raw('baskets',B)
    for k,by in raw('baskets',D).items():assert all(r==before[k]['selected']for r in by.values())
    assert h['reverse']==['reverse '+a+' '+doc(a+'-visits')['digest']for a in ('base','bounded')]
    return dict(compared=b['compared'],team=len(team)-2,independent=g['current_passed'],archives=h['archives'])
def coverage():
    buf=io.StringIO()
    w=csv.writer(buf,delimiter='\t',lineterminator='\n')
    axes='shape detail route capacity mode ending fee_change cap goal'.split()
    effects='steps edits reads models cost'.split()
    w.writerow(['group','case',*axes,'due','v116_errors','trial_errors','v116_charge','trial_charge',
                *[a+'_'+m for m in effects for a in ('v116','trial')],'change'])
    rows=Counter()
    for name in ('main','boundary','holdout','isolate','timing','later'):
        main=name=='main'
        timed=name in ('timing','later')
        t=raw('base-visits')if main else raw(name,D)
        before=t['rows']if main else t['rows']['base']
        after=before|raw('bounded-visits')['rows']if main else t['rows']['selected']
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
    assert [rows['main/'+k]for k in ('same','payment','edit','both','state')]==[2088,184,104,8,56]
    assert sum(rows.values())==2440+256+192+256+488+112
    return buf.getvalue(),rows
def comparisons():
    meta=doc('bindings',D)['programs']
    assert meta['selected']==meta['bounded']and meta['base']==I['META']and meta['bounded']['sha256']==pin
    base=raw('base-visits')
    shops,previous=P['E']['groups']()
    assert base['inputs']=={n:g for n,(_,g)in shops.items()}and all(base['rows'][k]==v for k,v in previous.items())
    score=P['R']['score']
    for name in ('base','factor',*T['variants']):
        t=doc(name+'-visits')
        rows=base['rows']|raw(name+'-visits')['rows']
        assert t['program']==meta[name] and t['digest']==sha(P['pack'](rows))
        assert t['by']==score(shops,base['rows'],rows)
        if name in ('base','bounded'):
            separate=doc('separate',D)[name]
            assert set(separate)==set(shops)
            for group,(_,deck)in shops.items():
                sample={group+'/'+k:rows[group+'/'+k]for k in deck}
                assert separate[group]==dict(n=len(deck),digest=sha(P['pack'](sample)))
        if name!='base':
            rev=doc(name+'-revisions')
            assert rev['program']==meta[name]and rev['stats']['n']==3080
            assert not raw(name+'-revisions')and not rev['stats']['changed']
    for name in ('factor','compact','any','revoke','recent'):assert not raw(name+'-visits')['rows']
    assert [doc(a+'-visits')['by']['all']['lost']for a in ('wide','joined','bounded')]==[64,0,0]
    assert doc('joined-visits')['digest']==doc('bounded-visits')['digest']
    assert doc('bindings',K/'decision')['programs']['selected']==meta['joined']
    first,last=raw('boundary'),raw('boundary',D)
    assert first['inputs']==last['inputs']and set(last['rows'])=={'base','selected'}
    assert set(first['rows'])=={'base','selected','wide','coupled'}
    assert all(first['rows'][k]==r for k,r in last['rows'].items())
    assert all(score({'camp':(None,first['inputs'])},first['rows']['base'],r)==doc('boundary')['by'][k] for k,r in first['rows'].items())
    for name,size,correct in [('boundary',256,200),('holdout',192,128),('isolate',256,200)]:
        extra=raw(name,D)
        for arm,rows in extra['rows'].items():
            got=score({'camp':(None,extra['inputs'])},extra['rows']['base'],rows)
            assert got==doc(name,D)['by'][arm]
        v=doc(name,D)['by']['selected']['all']
        assert (v['n'],v['correct'])==(size,correct)
        assert not any(v[k]for k in 'lost new_error extra_read higher_cost extra_step altered_model altered_contacts extra_edit over unfinished'.split())
    v=doc('bounded-visits')['by']['all']
    assert (v['n'],v['correct'],v['charged'],v['edits'],v['miss'])==(2440,2384,0,0,56)
    old=raw('timing')
    for name,size,ok in [('timing',488,436),('later',112,52)]:
        t=raw(name,D)
        assert len(t['inputs'])==size
        assert sum(not v['errors']for v in t['rows']['selected'].values())==ok
        if name=='timing':
            assert old['inputs']==t['inputs']and old['rows']['base']==t['rows']['base']
            assert sum(not v['errors']for v in old['rows']['selected'].values())==448
            new=[k for k,r in old['rows']['selected'].items()if set(r['errors'])-set(t['rows']['base'][k]['errors'])]
            assert len(new)==20 and all('missing preparation'in old['rows']['selected'][k]['errors']for k in new)
    edges=doc('edges')
    assert edges['program']==meta['bounded']and raw('edges')
    assert [edges['stats'][key]['lost']for key in ('control','waived_swap','grant_turn','swap_at','grant_note','copy_left','delivery_turn','cart_pause','resumed_at')]==[0,0,24,144,32,24,160,88,16]
    duties=raw('duties')
    assert {k:r['visit']for k,r in duties['observe'].items()}==raw('constraints',B)['rows']['selected']
    assert [doc('duties')['stats'][key]['all']['charge']for key in ('observe','cap','verb','cap-verb')]==[11,5,33,15]
    for f,folder,count in [('trace-pairs',K,610),('trace-pairs',D,610),('probe-trace',D,112)]:
        events=raw(f,folder)
        assert len(events)==count and all(v[a]['replies']for v in events.values()for a in ('base','selected'))
    assert len(raw('causes')['compound'])==152 and len(raw('causes')['product'])==267
    assert doc('ownership')==doc('ownership',D) and doc('ownership')['base']==doc('ownership')['selected']
    request=doc('requests')
    assert request==doc('requests',D)
    assert len(request['literal'])==144 and all(r['outcome']=='refuted/confirmed'for r in request['literal'])
    assert Counter(r['mode']for r in request['rows'].values()if r['correct'])=={'complete':15,'missing detail':3,'missing quantity':3}
    assert len(request['rows'])==48
    extraction=doc('extraction')['stats']
    assert [(r['exact'],r['literal'],len(r['changed']))for k in ('observe','truncate','suffix','count','together')if(r:=extraction[k])]==[(21,144,0),(24,120,21),(24,144,0),(24,144,0),(27,144,0)]
    return meta['bounded']
def sources():
    for path in (F/'agent_v116.py',F/'agent_v116.json',F/'dist/gate-v116.json',B/'validation-Codex.json'):
        assert path.read_bytes()==git('show',freeze+':'+str(path))
    assert sha((F/'agent_v116.py').read_bytes())==I['PIN']
    t=doc('bindings',D)
    for name,s in T['sources']():
        assert sha(s.encode())==t['programs'][name]['sha256']
        if name=='factor':
            reference=ast.parse(s)
            start=I['method'](reference,'note_reply')
            def split(x):
                lines=x.splitlines(keepends=True)
                return lines[:start.lineno-1],lines[start.end_lineno+len(lines)-length:]
            length=len(s.splitlines())
            fixed=split(s)
        if name in T['variants']:assert split(s)==fixed
    for r in t['summary'].values():assert r['matched']+r['changed']==19314 and not r['unmatched']
    assert raw('bindings',D)['selected']['new']
    assert runpy.run_path(str(K/'literals-Codex.py'))['build']()==(K/'literal-sites-Codex.tsv').read_text()
    assert runpy.run_path(str(K/'profile-diff-Codex.py'))['compare']()==doc('profile-diff')
    g=doc('graph',D)
    assert g['source']==pin and not g['unresolved']and g['name_slots']==19356 and g['fields']==619
    for n in ('graph','flow','trace'):
        assert sha(lzma.open(D/(n+'-Codex.json.xz')).read())==doc(n,D)['sha256']
    assert len(lzma.open(D/'variables-Codex.tsv.xz').read().splitlines())==19357
    assert len((D/'state-Codex.tsv').read_text().splitlines())==620
    return t['summary']['selected']
def main():
    write=len(sys.argv)>1
    if write:capture(Path(sys.argv[1]))
    v=sources()
    meta=comparisons()
    h=history(meta)
    table,summary=coverage()
    if write:(K/'coverage-Codex.tsv').write_text(table)
    assert (K/'coverage-Codex.tsv').read_text()==table
    files={str(p.relative_to(K)):sha(p.read_bytes())for p in sorted(K.rglob('*'))if p.is_file()and p.name!='decision-Codex.json'and p.suffix not in ('.pyc','.md')}
    record=dict(control=I['META'],freeze=freeze,arm='bounded',candidate=meta,history=h,variables=v,changes=summary,
                files=files,status='approved for implementation and repeat evaluation only')
    if write:save(K/'decision-Codex.json',record)
    assert doc('decision')==record
    print('Verified',meta,summary,h['compared'],h['team'])
if __name__=='__main__':main()
