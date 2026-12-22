"""Verify the frozen v114 baseline, competing hypotheses, history and v115 choice without installing."""
from collections import Counter
from pathlib import Path
import sys,runpy,csv,io,lzma,json
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
D=K/'decision'
B=K.parent/'v114-build'
V=K.parent/'v114-plan'
I=runpy.run_path(str(B/'implement-Codex.py'))
R=runpy.run_path(str(K.parent/'v112-plan/decision-Codex.py'))
panels=runpy.run_path(str(K/'panels-Codex.py'))
sha,git,read,F=[I[k]for k in ('sha','git','read','F')]
freeze='a7aec0ba56cad89201057f26e8dfa0e46432e1b2'
pin='6e33ce677b328e783128ff6802966fc9556bd0298ca18e69a22a23b1293502da'
def doc(n,d=K):return R['doc'](n,d)
def raw(n,d=K):return R['raw'](n,d)
def save(p,v):p.write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
def capture(q,lab,control):
    for path in (q,lab,control):
        assert sha((path/'arms/selected.py').read_bytes())==read(path/'meta.json')['selected']['sha256']
    assert read(q/'meta.json')==doc('bindings',D)['programs']
    assert read(lab/'meta.json')==doc('bindings')['programs']
    assert read(control/'meta.json')['selected']==I['META']
    for name in ('screen-selected','full-selected','approval','constraints','products','combined','dialogue'):
        t=doc(name,q)
        c=doc(name,control)
        old=doc('history',B)
        assert c['archive']==(old['revisions']['archive']if name=='combined'else doc('products',V)['archive']if name=='products'else old['archives'][name])
        if 'programs'in t:
            x,y=raw(name,q),raw(name,control)
            key='delta'if 'delta'in x else 'rows'
            assert x[key]['selected']==y[key]['selected']
            assert x.get('inputs')==y.get('inputs')and x.get('base')==y.get('base')
            assert t['stats']['selected']==c['stats']['selected']
        else:assert c==dict(t,program=c['program'])
        for ext in ('.json','.json.xz'):
            p=name+'-Codex'+ext
            (D/p).write_bytes((q/p).read_bytes())
    for name in ('screen-selected','dialogue','full-selected'):
        for ext in ('.json','.json.xz'):
            p=name+'-Codex'+ext
            (K/('rejected-'+p)).write_bytes((lab/p).read_bytes())
    h=dict(builder=read(q/'builder.json'),team=(q/'team.txt').read_text().splitlines(),independent=read(q/'gates.json'),
           program=read(q/'meta.json')['selected'],contracts=doc('contracts',q),revisions=doc('combined',q),
           archives={k:doc(k,D)['archive']for k in (*old['archives'],'products')})
    save(D/'history-Codex.json',h)
def history(meta):
    old=doc('history',B)
    h=doc('history',D)
    assert h['program']==meta
    for name,digest in h['archives'].items():
        t=doc(name,D)
        assert t.get('program',t.get('programs',{}).get('selected'))==meta
        assert t['archive']==digest==sha((D/(name+'-Codex.json.xz')).read_bytes())
        if name in ('approval','constraints'):
            assert raw(name,D)['rows']['selected']==raw(name,B)['rows']['selected']
        elif name=='products':assert t==dict(doc(name,V),program=meta)
        elif name=='dialogue':
            assert not any(raw(name,D)['delta']['selected'].values())
            assert t['stats']['selected']['all']['n']==8597
        else:assert digest==old['archives'][name]
    assert sum(r['n']for r in doc('screen-selected',D)['results'].values())==39554
    t=h['revisions']
    assert t==doc('combined',D)and raw('combined',D)['digests']==t['digests']
    assert t['digests']['base']==t['digests']['selected']==old['revisions']['digests']['selected']
    assert [i for k,i in t['orders']if k=='selected']==[0,1,2]
    c=h['contracts']
    assert c['program']==c['retained']['program']==c['sellers']['program']==meta
    for k in ('dialogue','scaled','scale-actors','scale-scope','wide'):assert c[k]==old['contracts'][k]
    assert c['retained']['results']==old['contracts']['retained']['results']
    assert c['sellers']['records']==old['contracts']['sellers']['records']
    b,g,team=h['builder'],h['independent'],h['team']
    assert b['ok']and b['similarity_ok']and b['compared']>=169 and b['artifact_sha256']==g['sha256']==pin
    assert b['source_bytes']==b['artifact_bytes']==meta['bytes']==899953
    assert team[0].startswith('artifact '+pin)and team[-1]=='worst 0'and len(team)>=189
    assert g==dict(old['independent'],**meta,team=g['team'])and g['current_passed']==49
    assert doc('pricing',D)==doc('pricing',V)
    assert all(v==doc('partial',V)['results']['selected']for v in doc('partial',D)['results'].values())
    assert doc('order',D)==[dict(r,arm='eligible')if r['arm']=='compact'else r for r in doc('order',V)]
    before=raw('baskets',V)
    for k,by in raw('baskets',D).items():assert all(r==before[k]['selected']for r in by.values())
    return dict(compared=b['compared'],team=len(team)-2,independent=g['current_passed'],archives=h['archives'])
def coverage():
    buf=io.StringIO()
    w=csv.writer(buf,delimiter='\t',lineterminator='\n')
    w.writerow('store case shape detail route capacity mode ending fee cap goal expected_charge old_errors trial_errors rejected_errors old_charge trial_charge old_steps trial_steps old_edits trial_edits old_attempts trial_attempts old_models trial_models old_cost trial_cost change'.split())
    x=raw('base-panels')
    r=raw('challenge')
    rows=Counter()
    for b,new,rejected,extra in [(x['rows'],raw('letter-panels')['rows'],raw('complete-panels')['rows'],False),
                                (r['rows']['base'],r['rows']['letter'],r['rows']['complete'],True)]:
        for key,old in b.items():
            n,k=key.split('/',1)
            c=r['inputs'][k]if extra else x['inputs'][n][k]
            if extra:n='challenge'
            t=new.get(key,old)
            a,z=old['visit'],t['visit']
            assert not t['errors']or t['errors']==old['errors']
            assert all(a[m]==z[m]for m in ('contacts','local_inference','effort'))
            assert all(a['result'][m]==z['result'][m]for m in ('writes','cart','accepted'))
            assert z['effort']['steps']<=c['cap']and z['result']['end']
            if a['result']!=z['result']:
                assert old['errors']and not t['errors']
                kind='stop'if 'unauthorized payment'in old['errors']else 'restore'
            elif a!=z:
                assert dict(a,states=z['states'])==z
                kind='state'
            else:kind='same'
            rows[kind]+=1
            w.writerow([n,k,*[c[m]for m in 'shape detail route capacity mode ending fee_change cap goal'.split()],c['expected']['charge'],
                     *[','.join(y['errors'])for y in (old,t,rejected.get(key,old))],a['result']['charge'],z['result']['charge'],
                     *[v['effort'][m]for m in ('steps','edits')for v in (a,z)],len(a['attempts']),len(z['attempts']),
                     *[v['effort'][m]for m in ('models','cost')for v in (a,z)],kind])
    assert rows==dict(stop=312,restore=24,state=88,same=768)
    return buf.getvalue(),rows
def comparisons():
    meta=doc('bindings')['programs']
    assert meta['selected']==meta['complete']and meta['letter']==doc('bindings',D)['programs']['selected']
    assert meta['base']==I['META']and meta['letter']['sha256']==pin
    base=raw('base-panels')
    shops=panels['cases']()
    assert base['inputs']=={n:g for n,(_,g)in shops.items()}
    for name in sorted(set(meta)-{'base110','selected'}):
        t=doc(name+'-panels')
        rows=base['rows']|raw(name+'-panels')['rows']
        assert t['program']==meta[name] and t['digest']==sha(panels['pack'](rows))
        assert t['by']==panels['score'](shops,base['rows'],rows)
        if name!='base':
            rev=doc(name+'-revisions')
            assert rev['program']==meta[name]and rev['stats']['n']==3080
            assert sum(map(len,raw(name+'-revisions').values()))==rev['stats']['changed']
    assert not raw('letter-revisions')
    assert doc('restart-revisions')['stats']['correct']==3080 and meta['restart']['room']<0
    assert doc('block-revisions')['stats']['lost']==8
    for n,score in [('base',512),('letter',736),('complete',832)]:assert doc(n+'-panels')['by']['all']['correct']==score
    ext=raw('challenge')
    for name,t in ext['rows'].items():
        deck={'foil':(None,ext['inputs'])}
        a=ext['rows']['base']
        assert panels['score'](deck,a,a|t)['all']==doc('challenge')['stats'][name]
    assert doc('challenge')['stats']['letter']['correct']==264
    bad=raw('rejected-screen-selected')
    lost=Counter(k.split('/')[0]for k,(c,b,t)in bad['field'].items()if b['result']['writes']!=t['result']['writes'])
    assert lost=={'label-as-text':48,'checkout-only':48}
    assert doc('rejected-screen-selected')['results']['field']['changes']['lost']==96
    for name in ('dialogue','full-selected','screen-selected'):
        r=doc('rejected-'+name)
        assert r.get('program',r.get('programs',{}).get('selected'))==meta['complete']
        assert r['archive']==sha((K/('rejected-'+name+'-Codex.json.xz')).read_bytes())
    assert len(raw('rejected-wide'))==doc('rejected-wide')['stats']['lost']==368
    assert doc('rejected-wide')['control']==doc('history',B)['contracts']['wide']['digest']
    assert doc('rejected-wide')['program']==meta['complete']
    edges=doc('edges')
    assert edges['program']==meta['letter']and raw('edges')
    assert [edges['stats'][key]['lost']for key in ('control','waived_swap','swap_at','grant_note','copy_left','delivery_turn')]==[0,96,240,32,48,200]
    duties=raw('duties')
    assert {k:r['visit']for k,r in duties['observe'].items()}==raw('constraints',B)['rows']['selected']
    assert [doc('duties')['stats'][key]['all']['charge']for key in ('observe','cap','verb','cap-verb')]==[11,5,33,15]
    events=raw('trace-pairs')
    assert len(events)==298 and all(v[a]['replies']for v in events.values()for a in ('base','selected'))
    assert len(raw('causes')['compound'])==152 and len(raw('causes')['product'])==267
    assert doc('ownership')['base']==doc('ownership')['selected']
    return meta['letter']
def sources():
    for path in (F/'agent_v114.py',F/'agent_v114.json',F/'dist/gate-v114.json',B/'validation-Codex.json'):
        assert path.read_bytes()==git('show',freeze+':'+str(path))
    assert sha((F/'agent_v114.py').read_bytes())==I['PIN']
    for path in (K,D):
        for r in doc('bindings',path)['summary'].values():assert r['matched']+r['changed']==19243 and not r['unmatched']
        assert raw('bindings',path)['selected']['new']
    g=doc('graph',D)
    assert g['source']==pin and not g['unresolved']and g['name_slots']==19246 and g['fields']==619
    for n in ('graph','flow','trace'):
        assert sha(lzma.open(D/(n+'-Codex.json.xz')).read())==doc(n,D)['sha256']
    assert len(lzma.open(D/'variables-Codex.tsv.xz').read().splitlines())==19247
    assert len((D/'state-Codex.tsv').read_text().splitlines())==620
    return doc('bindings',D)['summary']['selected']
def main():
    write=len(sys.argv)>1
    if write:capture(*map(Path,sys.argv[1:]))
    v=sources()
    meta=comparisons()
    h=history(meta)
    table,summary=coverage()
    if write:(K/'coverage-Codex.tsv').write_text(table)
    assert (K/'coverage-Codex.tsv').read_text()==table
    files={str(p.relative_to(K)):sha(p.read_bytes())for p in sorted(K.rglob('*'))if p.is_file()and p.name!='decision-Codex.json'and p.suffix not in ('.pyc','.md')}
    record=dict(control=I['META'],freeze=freeze,arm='letter',candidate=meta,history=h,variables=v,changes=summary,
                files=files,status='approved for implementation and repeat evaluation only')
    if write:save(K/'decision-Codex.json',record)
    assert doc('decision')==record
    print('Verified',meta,summary,h['compared'],h['team'])
if __name__=='__main__':main()
