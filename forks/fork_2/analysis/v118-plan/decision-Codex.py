"""Verify the frozen v117 control and the evidence for the next scoped experiment."""
from collections import Counter
from pathlib import Path
import sys,runpy,csv,io,lzma,json,ast
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
D=K/'final'
B=K.parent/'v117-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
R=runpy.run_path(str(K.parent/'v112-plan/decision-Codex.py'))
P=runpy.run_path(str(K/'panels-Codex.py'))
T=runpy.run_path(str(K/'trials-Codex.py'))
sha,git,read,F=[I[k]for k in ('sha','git','read','F')]
freeze=T['freeze']
pin='940d252555b1a8d006c096ba86ba24e77bfa61db6336894da53b67ed5abc70a6'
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
    assert b['ok']and b['similarity_ok']and b['compared']>=175 and b['artifact_sha256']==g['sha256']==pin
    assert b['source_bytes']==b['artifact_bytes']==meta['bytes']==899708
    assert team[0].startswith('artifact '+pin)and team[-1]=='worst 0'and len(team)>=195
    assert g==dict(old['independent'],**meta,team=g['team'])and g['current_passed']==49
    assert doc('pricing',D)==doc('pricing',B)
    assert all(v==doc('partial',B)['results']['selected']for v in doc('partial',D)['results'].values())
    assert doc('order',D)==doc('order',B)
    before=raw('baskets',B)
    for k,by in raw('baskets',D).items():assert all(r==before[k]['selected']for r in by.values())
    assert h['reverse']==['reverse '+a+' '+doc(a+'-visits')['digest']for a in ('base','narrow')]
    return dict(compared=b['compared'],team=len(team)-2,independent=g['current_passed'],archives=h['archives'])
def coverage():
    buf=io.StringIO()
    w=csv.writer(buf,delimiter='\t',lineterminator='\n')
    axes='shape detail route capacity mode ending fee_change cap goal'.split()
    effects='steps edits reads models cost'.split()
    w.writerow(['group','case',*axes,'due','v117_errors','trial_errors','v117_charge','trial_charge',
                *[a+'_'+m for m in effects for a in ('v117','trial')],'change'])
    rows=Counter()
    for name in ('main','timing','later'):
        main=name=='main'
        timed=name in ('timing','later')
        t=raw('base-visits')if main else raw(name,D)
        before=t['rows']if main else t['rows']['base']
        after=before|raw('narrow-visits')['rows']if main else t['rows']['selected']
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
    assert [rows['main/'+k]for k in ('same','payment','edit','both','state')]==[3440,152,56,0,40]
    assert sum(rows.values())==3688+488+112
    return buf.getvalue(),rows
def comparisons():
    meta=doc('bindings',D)['programs']
    assert meta['selected']==meta['narrow']and meta['base']==I['META']and meta['narrow']['sha256']==pin
    base=raw('base-visits')
    shops,previous=P['E']['groups']()
    assert base['inputs']=={n:g for n,(_,g)in shops.items()}and all(base['rows'][k]==v for k,v in previous.items())
    score=P['R']['score']
    for name in ('base','compact',*T['variants']):
        t=doc(name+'-visits')
        rows=base['rows']|raw(name+'-visits')['rows']
        assert t['program']==meta[name] and t['digest']==sha(P['pack'](rows))
        assert t['by']==score(shops,base['rows'],rows)
        if name in ('base','narrow'):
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
            if name in ('compact','scope','scoped','words','report','pause','uncertain','narrow','attr'):assert not delta

    assert not raw('compact-visits')['rows']
    assert doc('narrow-visits')['digest']==doc('words-visits')['digest']==doc('safe-visits')['digest']
    assert doc('joint-visits')['by']['all']['new_error']==8
    for name,size in [('procedure',80),('follow',256)]:
        data=raw(name)
        assert len(data['inputs'])==size
        assert data['rows']['selected']==data['rows']['narrow']
        assert data['rows']['base']==data['rows']['compact']
        counts=Counter()
        for k,r in data['rows']['selected'].items():
            old=data['rows']['base'][k]
            assert all(num<=old['faults'][a]for a,num in r['faults'].items())
            x,y=old['visit'],r['visit']
            assert x['contacts']==y['contacts']and x['local_inference']==y['local_inference']
            assert all(y['effort'][f]<=x['effort'][f]for f in ('steps','reads','edits','models','cost'))
            assert y['result']['end']and y['effort']['steps']<=data['inputs'][k]['cap']
            assert y['result']['charge']<=x['result']['charge']
            if not any(old['faults'].values()):assert x['result']==y['result']
            counts.update(correct=int(not any(r['faults'].values())),**r['faults'])
        assert all(doc(name)['by']['selected']['all'][a]==v for a,v in counts.items())
        assert counts['correct']==(56 if size==80 else 76)
    assert doc('procedure')['by']['lookup']['all']['correct']==80
    assert doc('procedure')['by']['proof']['all']['lost']==4
    assert doc('channels',D)['program']==meta['selected']
    assert raw('channels',D)['rows']['selected']=={}
    assert doc('channels',D)['by']['union']['all']['correct']==236
    assert doc('channels',D)['by']['forced']['all']['lost']==32
    assert doc('confirmation',D)['by']['renew']['all']['lost']==56
    pos=raw('confirmation',D)['rows']
    assert len(pos['base'])==128 and all(t['correct']==pos['selected'][k]['correct']for k,t in pos['base'].items())
    late=raw('late',D)
    assert len(late['inputs'])==192
    late_stats=doc('late',D)['by']
    assert late_stats['gap']['all']['lost']==8 and late_stats['literal']['all']['new_charge']==8
    for arm,rows in late['rows'].items():
        assert score({'foil':(None,late['inputs'])},late['rows']['base'],rows)==late_stats[arm]
    for key,ref in late['rows']['base'].items():
        trial=late['rows']['selected'][key]
        assert set(trial['errors'])<=set(ref['errors'])
        x,y=ref['visit'],trial['visit']
        assert x['contacts']==y['contacts']and x['local_inference']==y['local_inference']
        assert all(y['effort'][f]<=x['effort'][f]for f in ('steps','reads','edits','models','cost'))
        assert y['result']['charge']<=x['result']['charge']
    assert doc('duties')['stats']['observe']['all']['charge']==11
    assert doc('duties')['stats']['verb']['all']['new_charge']==22
    assert len(raw('causes')['compound'])==152 and len(raw('causes')['product'])==267
    assert doc('ownership',D)['base']==doc('ownership',D)['selected']
    stats=doc('extraction')['stats']
    assert [(r['exact'],r['literal'],len(r['changed']))for k in ('observe','cut','selected')if(r:=stats[k])]==[(21,144,0),(24,120,21),(24,144,3)]
    assert all(v.endswith('/cancel')for v in stats['selected']['changed'])
    events=raw('trace-pairs',D)
    assert len(events)==922 and all(v[a]['replies']for v in events.values()for a in ('base','selected'))
    assert doc('timing',D)['by']['selected']['correct']==436
    assert doc('later',D)['by']['selected']['correct']==68
    return meta['narrow']
def sources():
    for path in (F/'agent_v117.py',F/'agent_v117.json',F/'dist/gate-v117.json',B/'validation-Codex.json'):
        assert path.read_bytes()==git('show',freeze+':'+str(path))
    assert sha((F/'agent_v117.py').read_bytes())==I['PIN']
    t=doc('bindings',D)
    for name,s in T['sources']():
        assert sha(s.encode())==t['programs'][name]['sha256']
        if name=='compact':
            reference=ast.parse(s)
            stable=s.splitlines()
            permitted={k:set(range(node.lineno-1,node.end_lineno))for k in ('read_items','opening_block','request_scope','note_reply')if(node:=I['method'](reference,k))}
        if name in T['variants']:
            lines=s.splitlines()
            assert len(lines)==len(stable)
            changed={i for i,(before,after)in enumerate(zip(stable,lines))if before!=after}
            assert changed<=set.union(*permitted.values())
            if name=='narrow':assert {k for k,v in permitted.items()if v&changed}=={'read_items','request_scope','note_reply'}
    for r in t['summary'].values():assert r['matched']+r['changed']==19356 and not r['unmatched']
    assert raw('bindings',D)['selected']['new']
    assert runpy.run_path(str(K/'literals-Codex.py'))['build']()==(K/'literal-sites-Codex.tsv').read_text()
    assert runpy.run_path(str(K/'profile-diff-Codex.py'))['compare']()==doc('profile-diff')
    g=doc('graph',D)
    assert g['source']==pin and not g['unresolved']and g['name_slots']==19486 and g['fields']==619
    for name in ('graph','flow','trace'):
        assert sha(lzma.open(D/(name+'-Codex.json.xz')).read())==doc(name,D)['sha256']
    assert len(lzma.open(D/'variables-Codex.tsv.xz').read().splitlines())==19487
    assert len((D/'state-Codex.tsv').read_text().splitlines())==620
    runpy.run_path(str(K/'dependencies-Codex.py'))['main']()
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
    record=dict(control=I['META'],freeze=freeze,arm='narrow',candidate=meta,history=h,variables=v,changes=summary,
                files=files,status='approved for implementation and repeat evaluation only')
    if write:save(K/'decision-Codex.json',record)
    assert doc('decision')==record
    print('Verified',meta,summary,h['compared'],h['team'])
if __name__=='__main__':main()
