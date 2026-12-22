"""Verify the frozen v115 control and the evidence for the next scoped experiment."""
from collections import Counter
from pathlib import Path
import sys,runpy,csv,io,lzma,json,ast
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
D=K/'decision'
B=K.parent/'v115-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
R=runpy.run_path(str(K.parent/'v112-plan/decision-Codex.py'))
P=runpy.run_path(str(K/'panels-Codex.py'))
T=runpy.run_path(str(K/'trials-Codex.py'))
sha,git,read,F=[I[k]for k in ('sha','git','read','F')]
freeze=T['freeze']
pin='867be569cb8f66d11952b92420e816d74dc5ba63525f9c8980a840135b9a398d'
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
    assert b['ok']and b['similarity_ok']and b['compared']>=173 and b['artifact_sha256']==g['sha256']==pin
    assert b['source_bytes']==b['artifact_bytes']==meta['bytes']==899864
    assert team[0].startswith('artifact '+pin)and team[-1]=='worst 0'and len(team)>=193
    assert g==dict(old['independent'],**meta,team=g['team'])and g['current_passed']==49
    assert doc('pricing',D)==doc('pricing',B)
    assert all(v==doc('partial',B)['results']['selected']for v in doc('partial',D)['results'].values())
    assert doc('order',D)==[dict(r,arm='compact')if r['arm']=='eligible'else r for r in doc('order',B)]
    before=raw('baskets',B)
    for k,by in raw('baskets',D).items():assert all(r==before[k]['selected']for r in by.values())
    assert h['reverse']==['reverse '+a+' '+doc(a+'-visits')['digest']for a in ('base','limited')]
    return dict(compared=b['compared'],team=len(team)-2,independent=g['current_passed'],archives=h['archives'])
def coverage():
    buf=io.StringIO()
    w=csv.writer(buf,delimiter='\t',lineterminator='\n')
    axes='shape detail route capacity mode ending fee_change cap goal'.split()
    effects='steps edits reads models cost'.split()
    w.writerow(['group','case',*axes,'due','v115_errors','trial_errors','v115_charge','trial_charge',
                *[a+'_'+m for m in effects for a in ('v115','trial')],'change'])
    rows=Counter()
    b=raw('base-visits')
    extra=raw('boundary')
    for prefix,original,trial in [('',b['rows'],raw('limited-visits')['rows']),('extra-',extra['rows']['base'],extra['rows']['selected'])]:
        for key,old in sorted(original.items()):
            n,k=key.split('/',1)
            c=extra['inputs'][k]if prefix else b['inputs'][n][k]
            t=trial.get(key,old)
            a,z=old['visit'],t['visit']
            assert a['contacts']==z['contacts']and a['local_inference']==z['local_inference']
            assert all(z['effort'][m]<=a['effort'][m]for m in effects)
            if a['result']!=z['result']:
                assert old['errors']and not t['errors']
                if 'unauthorized payment'in old['errors']:
                    assert a['result']['charge']>0 and not z['result']['charge']
                    assert a['result']['accepted']==z['result']['accepted']
                    kind='payment stopped'
                else:
                    assert 'unauthorized edit'in old['errors']and not z['result']['writes']
                    kind='edits stopped'
            elif a!=z:
                assert dict(a,states=z['states'])==z
                kind='state'
            else:kind='same'
            rows[prefix+kind]+=1
            w.writerow([prefix+n,k,*[c[m]for m in axes],c['expected']['charge'],
                     *[','.join(y['errors'])for y in (old,t)],a['result']['charge'],z['result']['charge'],
                     *[v['effort'][m]for m in effects for v in (a,z)],kind])
    assert rows=={'payment stopped':120,'edits stopped':256,'state':72,'same':1224,
                  'extra-payment stopped':40,'extra-edits stopped':56,'extra-state':48,'extra-same':112}
    return buf.getvalue(),rows
def comparisons():
    meta=doc('bindings',D)['programs']
    assert meta['selected']==meta['limited']and meta['base']==I['META']and meta['limited']['sha256']==pin
    base=raw('base-visits')
    shops,previous=P['E']['groups']()
    assert base['inputs']=={n:g for n,(_,g)in shops.items()}and all(base['rows'][k]==v for k,v in previous.items())
    score=P['R']['score']
    for name in ('base',*T['variants']):
        t=doc(name+'-visits')
        rows=base['rows']|raw(name+'-visits')['rows']
        assert t['program']==meta[name] and t['digest']==sha(P['pack'](rows))
        assert t['by']==score(shops,base['rows'],rows)
        if name!='base':
            rev=doc(name+'-revisions')
            assert rev['program']==meta[name]and rev['stats']['n']==3080
            assert not raw(name+'-revisions')and not rev['stats']['changed']
    assert not raw('compact-visits')['rows']
    assert [doc(a+'-visits')['by']['all']['lost']for a in ('broad','order','grant','combined','limited')]==[24,8,8,8,0]
    extra=raw('boundary')
    for arm,rows in extra['rows'].items():
        got=score({'trail':(None,extra['inputs'])},extra['rows']['base'],rows)
        assert got==doc('boundary')['by'][arm]
    for v in (doc('limited-visits')['by']['all'],doc('boundary')['by']['selected']['all']):
        assert not any(v[k]for k in 'lost new_error extra_read higher_cost extra_step altered_model altered_contacts extra_edit over unfinished'.split())
    timed=raw('interleave')
    assert len(timed['inputs'])==64
    for label,v in doc('interleave')['by'].items():
        assert v['n']==32 and not(v['lost']or v['charge']or v['miss'])
        assert v['edit']==(0 if label=='selected0'else 20)
    for k,row in timed['rows']['selected'].items():
        steps=row['events']
        assert (steps[1][2]==steps[0][3][1])==k.startswith('0/')
        if k.startswith('1/direct/'):assert steps[1][3]==[2,steps[1][2]]
        elif not k.startswith('0/'):assert steps[1][3]==steps[0][3]
        if k.startswith('1/'):assert row==timed['rows']['base'][k]
    edges=doc('edges')
    assert edges['program']==meta['limited']and raw('edges')
    assert [edges['stats'][key]['lost']for key in ('control','swap_at','grant_note','copy_left','delivery_turn','cart_pause','resumed_at')]==[0,104,144,32,120,48,8]
    duties=raw('duties')
    assert {k:r['visit']for k,r in duties['observe'].items()}==raw('constraints',B)['rows']['selected']
    assert [doc('duties')['stats'][key]['all']['charge']for key in ('observe','cap','verb','cap-verb')]==[11,5,33,15]
    events=raw('trace-pairs')
    assert len(events)==418 and all(v[a]['replies']for v in events.values()for a in ('base','selected'))
    assert len(raw('causes')['compound'])==152 and len(raw('causes')['product'])==267
    assert doc('ownership')['base']==doc('ownership')['selected']
    request=doc('requests')
    assert len(request['literal'])==144 and all(r['outcome']=='refuted/confirmed'for r in request['literal'])
    assert Counter(r['mode']for r in request['rows'].values()if r['correct'])=={'complete':15,'missing detail':3,'missing quantity':3}
    assert len(request['rows'])==48
    return meta['limited']
def sources():
    for path in (F/'agent_v115.py',F/'agent_v115.json',F/'dist/gate-v115.json',B/'validation-Codex.json'):
        assert path.read_bytes()==git('show',freeze+':'+str(path))
    assert sha((F/'agent_v115.py').read_bytes())==I['PIN']
    t=doc('bindings',D)
    for name,s in T['sources']():
        assert sha(s.encode())==t['programs'][name]['sha256']
        if name=='compact':
            reference=ast.parse(s)
            start=I['method'](reference,'note_reply')
            def split(x):
                lines=x.splitlines(keepends=True)
                return lines[:start.lineno-1],lines[start.end_lineno+len(lines)-length:]
            length=len(s.splitlines())
            fixed=split(s)
        if name in T['variants']:assert split(s)==fixed
    for r in t['summary'].values():assert r['matched']+r['changed']==19246 and not r['unmatched']
    assert raw('bindings',D)['selected']['new']
    assert runpy.run_path(str(K/'literals-Codex.py'))['build']()==(K/'literal-sites-Codex.tsv').read_text()
    assert runpy.run_path(str(K/'profile-diff-Codex.py'))['compare']()==doc('profile-diff')
    g=doc('graph',D)
    assert g['source']==pin and not g['unresolved']and g['name_slots']==19314 and g['fields']==619
    for n in ('graph','flow','trace'):
        assert sha(lzma.open(D/(n+'-Codex.json.xz')).read())==doc(n,D)['sha256']
    assert len(lzma.open(D/'variables-Codex.tsv.xz').read().splitlines())==19315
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
    record=dict(control=I['META'],freeze=freeze,arm='limited',candidate=meta,history=h,variables=v,changes=summary,
                files=files,status='approved for implementation and repeat evaluation only')
    if write:save(K/'decision-Codex.json',record)
    assert doc('decision')==record
    print('Verified',meta,summary,h['compared'],h['team'])
if __name__=='__main__':main()
