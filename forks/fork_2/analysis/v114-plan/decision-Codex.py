"""Verify the frozen identity, every controlled change and the complete proposal. No release action."""
from pathlib import Path
from collections import Counter
import csv,io,runpy,json,lzma,sys
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=K.parent/'v113-build'
D=K.parent/'v113-plan/decision'
I=runpy.run_path(str(B/'implement-Codex.py'))
R=runpy.run_path(str(K.parent/'v112-plan/decision-Codex.py'))
pack=runpy.run_path(str(K/'causes-Codex.py'))['pack']
sha,git,read,F=[I[k]for k in ('sha','git','read','F')]
freeze='c4599358a891eb2e001e72b26310d9117e81c107'
pin='218068d8124f95fe1c5d79a0b8bc5c8982dd50353f118f532d207af77f9c49d8'
def doc(n,d=K):return R['doc'](n,d)
def raw(n,d=K):return R['raw'](n,d)
def coverage():
    prev=raw('combined',B)
    change=raw('selected-revisions')
    traces=raw('contrast')
    buf=io.StringIO()
    w=csv.writer(buf,delimiter='\t',lineterminator='\n')
    w.writerow('panel case shape detail route capacity mode ending fee goal old_errors new_errors old_paid new_paid old_steps new_steps old_edits new_edits old_requests new_requests old_attempts new_attempts change'.split())
    diffs=Counter()
    def effect(panel,k,c,b,t,e,f,kind):
        w.writerow([panel,k,*[c.get(name,'')for name in 'shape detail route capacity mode ending fee_change goal'.split()],
            ','.join(e),','.join(f),b['result']['charge'],t['result']['charge'],
            *[r['effort'][name]for name in ('steps','edits','requests')for r in (b,t)],
            *[v['attempts']if isinstance(v['attempts'],int)else len(v['attempts'])for v in (b,t)],kind])
    for n,group in prev['inputs'].items():
        for key,c in group.items():
            b=prev['delta']['selected'][n].get(key,prev['base'][n][key])
            t=change.get(n,{}).get(key,b)
            kind='unchanged'
            if t!=b:
                row=traces[n+'/'+key]
                assert row['base']['profile']==b and row['selected']['profile']==t
                x,y=[row[a]['visit']for a in ('base','selected')]
                assert b['digest']==sha(pack(x)) and t['digest']==sha(pack(y))
                assert x['contacts']==y['contacts'] and x['effort']==y['effort'] and x['local_inference']==y['local_inference']
                assert not t['errors']
                if x['result']!=y['result']:
                    assert b['errors'] and x['actions']!=y['actions']
                    assert all(x['result'][m]==y['result'][m]for m in ('writes','accepted','cart'))
                    kind='stopped payment'if 'unauthorized payment'in b['errors']else 'restored purchase'
                else:
                    assert x['actions']==y['actions'] and x['states']!=y['states']
                    kind='state'
                    if x['attempts']!=y['attempts']:
                        assert len(x['attempts'])==len(y['attempts'])
                        assert all(dict(a,veto=r['veto'])==r for a,r in zip(x['attempts'],y['attempts']))
                        kind='state and refusal wording'
                diffs[kind]+=1
            effect(n,key,c,b,t,b['errors'],t['errors'],kind)
    assert diffs=={'state':208,'state and refusal wording':8,'stopped payment':40,'restored purchase':24}
    extra=raw('engraving')
    for key,c in extra['inputs'].items():
        x,y=[extra['rows'][key][a]for a in ('base','selected')]
        b,t=x['visit'],y['visit']
        assert not y['errors']or x['errors']==y['errors']
        assert b['contacts']==t['contacts'] and b['local_inference']==t['local_inference']
        assert b['result']['writes']==t['result']['writes'] and b['result']['cart']==t['result']['cart']
        assert t['effort']['steps']<=c['cap']
        effect('engraving',key,c,b,t,x['errors'],y['errors'],'gain'if x['errors']!=y['errors']else 'open'if y['errors']else 'retained')
    return buf.getvalue()
def products():
    # The v113 freeze matched v111 on these exact product rows. Rebuild both sides from the common v110 records.
    ref=K.parent/'v111-build'
    old=raw('products',ref)
    assert doc('products',ref)['archive']==doc('history',B)['archives']['products']
    new=raw('products')
    assert doc('products')['program']==doc('bindings')['programs']['selected']
    common=runpy.run_path(str(K/'causes-Codex.py'))['R']['control']()
    pairs=raw('contrast')
    assert old['pairs']==new['pairs']=={} and doc('products')['panels']['pairs']==doc('products',ref)['panels']['pairs']
    assert set(old)==set(new)=={'continuation','lighting','fresh','museum','pairs'}
    changes=Counter()
    for n in ('continuation','lighting','fresh','museum'):
        b=common[n]|old[n]
        t=common[n]|new[n]
        assert b.keys()==t.keys()==common[n].keys()
        assert sha(pack(b))==doc('products',ref)['panels'][n]['observed']
        assert sha(pack(t))==doc('products')['panels'][n]['observed']
        for k,r in b.items():
            row=pairs.get(n+'/'+k)
            if not row:
                assert r==t[k]
                continue
            assert row['base']['visit']==r and row['selected']['visit']==t[k]
            changes[n]+=1
    assert changes==dict(fresh=48,lighting=40,museum=32)
    return changes
def history(q):
    # Revisions and their overlapping product cases have explicit row-by-row comparisons.
    ref=K.parent/'v111-build'
    meta=read(q/'meta.json')['selected']
    assert meta==doc('bindings')['programs']['selected']
    archives={}
    for name in ('screen-selected','approval','constraints','full-selected','dialogue'):
        t=doc(name,q);x=raw(name,q)
        n=name.replace('-selected','-joint')
        c=doc(n,ref)
        if 'programs'in t:
            assert t['programs']['selected']==meta and t['stats']['selected']==c['stats']['joint']
            typ='delta'if 'delta'in x else 'rows'
            y=raw(n,ref)
            assert x[typ]['selected']==y[typ]['joint']
            if 'base'in x:assert x['base']==y['base'] and x['inputs']==y['inputs']
        else:
            assert t['program']==meta and c==dict(t,program=c['program'],**({'arm':'joint'}if 'arm'in t else {}))
        archives[name]=t['archive']
    for name in ('products-Codex.json','products-Codex.json.xz'):
        (K/name).write_bytes((q/name).read_bytes())
    overlap=products()
    contracts=doc('contracts',q)
    c=doc('history',B)['contracts']
    assert contracts['program']==contracts['retained']['program']==contracts['sellers']['program']==meta
    for name in ('dialogue','scaled','scale-actors','scale-scope','wide'):assert contracts[name]==c[name]
    assert contracts['retained']['results']==c['retained']['results']
    assert contracts['sellers']['records']==c['sellers']['records']
    b,g,team=read(q/'builder.json'),read(q/'gates.json'),(q/'team.txt').read_text().splitlines()
    assert b['ok'] and b['similarity_ok']and b['compared']>=169 and b['artifact_sha256']==g['sha256']==meta['sha256']
    assert meta['bytes']==b['artifact_bytes']==b['source_bytes']==g['bytes']<900000
    assert team[0].startswith('artifact '+meta['sha256']) and team[-1]=='worst 0'and len(team)>=189
    prior=doc('history',B)['independent']
    assert g==dict(prior,**meta,team=g['team']) and g['current_passed']==49 and g['transport_equal']
    h=dict(arm='selected',program=meta,archives=archives,contracts=contracts,builder=b,independent=g,team=team,product_overlap=overlap)
    src=raw('combined',B);now=raw('combined',q)
    delta=raw('selected-revisions')
    assert now['inputs']==src['inputs'] and now['base']==src['base']
    assert now['digests']['base']==src['digests']['selected']
    assert now['programs']['selected']==h['program']
    for group,rows in src['base'].items():
        b=rows|src['delta']['selected'][group]
        assert b==rows|now['delta']['base'][group]
        assert b|delta.get(group,{})==rows|now['delta']['selected'][group]
    h['revisions']=doc('combined',q)
    return h
def check():
    for path in (F/'agent_v113.py',F/'agent_v113.json',B/'validation-Codex.json',F/'dist/gate-v113.json'):
        assert path.read_bytes()==git('show',freeze+':'+str(path))
    meta=doc('bindings')['programs']
    assert meta['base']==I['META'] and meta['selected']==dict(bytes=899843,room=156,sha256=pin)
    assert doc('graph')['source']==pin and doc('graph')['name_slots']==19243 and doc('graph')['fields']==620
    for name in ('graph','flow'):
        assert sha(lzma.open(K/(name+'-Codex.json.xz')).read())==doc(name)['sha256']
    trials={}
    assert set(raw('bindings'))==meta.keys()-{'base','base110'}
    for arm,a in raw('bindings').items():
        rec=doc('bindings')['summary'][arm]
        assert rec['matched']+rec['changed']==19214 and not a['removed'] and rec['unmatched']==0
        data=doc(arm+'-revisions')
        assert data['program']==meta[arm]
        d=raw(arm+'-revisions')
        stats=trials[arm]=data['stats']
        assert stats['n']==3080 and sum(map(len,d.values()))==stats['changed']
        if arm in ('compact','factored'):assert not stats['changed']
        if arm not in ('wide','swap'):assert not stats['lost'] and not stats['new_charge']
    assert trials['wide']['lost']==128 and trials['swap']['lost']==24
    assert raw('waiver-report-literal-revisions')==raw('selected-revisions')
    assert meta['waiver-report-literal']['room']==-207
    assert doc('causes')['program']==meta['base']
    histories=raw('causes')
    assert len(histories['product'])==324 and len(histories['compound'])==152
    assert sum(bool(t['errors'])for t in histories['product'].values())==104
    assert len(raw('contrast'))==280
    assert doc('engraving')['transitions']==dict(gain=104,open=104,stable=136)
    assert doc('engraving')['programs']=={k:meta[k]for k in ('base','selected')}
    a=raw('interventions')
    assert len(a['rows'])==208 and doc('interventions')['program']==meta['selected']
    probes=doc('interventions')['stats']
    assert probes['pause']['lost']==probes['pause']['gain']==probes['erase']['new_charge']==40
    assert probes['bridge']['gain']==56 and probes['expire-grant_note']['lost']==16
    assert (K/'coverage-Codex.tsv').read_text()==coverage()
    baskets=raw('baskets',D)['rows']['selected']
    for rows in raw('baskets')['rows'].values():assert rows==baskets and len(rows)==190
    for rows in doc('partial')['results'].values():assert rows==doc('partial',D)['results']['selected']and len(rows)==66
    assert doc('pricing')==doc('pricing',D)and len(doc('pricing'))==22
    assert doc('order')==doc('order',B)
    h=doc('history')
    assert products()==h['product_overlap']
    assert h['program']==meta['selected']and h['builder']['ok']and h['builder']['similarity_ok']
    assert h['independent']['sha256']==h['builder']['artifact_sha256']==pin
    assert h['independent']['current_passed']==49 and h['team'][-1]=='worst 0'
    assert h['revisions']['stats']['selected']['all']['correct']==3040
    assert h['revisions']['digests']['base']==doc('combined',B)['digests']['selected']
    files={str(f.relative_to(K)):sha(f.read_bytes())for f in sorted(K.rglob('*'))if f.is_file()and f!=K/'decision-Codex.json'and f.suffix not in ('.md','.pyc')}
    return dict(control=I['META'],freeze=freeze,candidate=meta['selected'],trials=trials,files=files,
                status='offline implementation plan only',open=['nonadjacent changes','quoted speech','cancel and resume','compound duties','unsuitable writes','store formats'])
if __name__=='__main__':
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        assert sha((q/'arms/selected.py').read_bytes())==pin
        (K/'coverage-Codex.tsv').write_text(coverage())
        (K/'history-Codex.json').write_text(json.dumps(history(q),sort_keys=True,indent=1)+'\n')
        (K/'decision-Codex.json').write_text(json.dumps(check(),sort_keys=True,indent=1)+'\n')
    assert doc('decision')==check()
    print('Verified',doc('decision')['candidate'])
