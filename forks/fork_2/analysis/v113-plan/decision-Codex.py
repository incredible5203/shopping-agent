"""Pin frozen v112, compare full histories, and account for rejected alternatives and final effects."""
from pathlib import Path
import runpy,lzma,json,sys,csv,io
from collections import Counter
K=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=K.parent/'v112-plan'
B=K.parent/'v112-build'
D=K/'decision'
I=runpy.run_path(str(B/'implement-Codex.py'))
R=runpy.run_path(str(P/'decision-Codex.py'))
sha,git,read,F=[I[k]for k in ('sha','git','read','F')]
freeze='86f49484a289a997cd8c209ca51b0944ede7b6ee'
pin='eea1d9a86adfc1dc415c4e09c813b9780918f9272fc17c27900f74eef502e0f7'
def doc(n,d=K):return read(d/(n+'-Codex.json'))
def raw(n,d=K):return R['raw'](n,d)
def table():
    a,b=raw('baskets'),raw('baskets',D)
    assert a['rows']['base']==a['rows']['compact']==b['rows']['compact']
    assert len(a['rows']['base'])==190 and len(b['traces']['selected'])==102
    rows={**a['rows'],'loose':a['rows']['selected'],'strict':b['rows']['strict'],'selected':b['rows']['selected']}
    buf=io.StringIO()
    w=csv.writer(buf,delimiter='\t',lineterminator='\n')
    w.writerow(['panel','instruction','initial','adviser','read','budget','arm','changes','views','payments','receipt','actions','requests','ending'])
    for k,before in rows['base'].items():
        panel,text,cart,plan,mode,limit=k.split('/')
        final=rows['selected'][k]
        for name,group in rows.items():
            r=group[k]
            assert len(r['calls'])<=int(limit)
            w.writerow([*k.split('/'),name,r['edits'],len(r['views']),r['pay'],json.dumps(r['receipt'],sort_keys=True),len(r['calls']),len(r['models']),r['end']])
        if panel=='language':continue
        if panel=='core'and text not in ('Do not edit my cart.','Leave my cart alone.'):
            assert final==before
            continue
        assert not final['edits']
        assert not final['pay'] or cart=='right'and final['receipt']=={'p-92b8a4':1}
        if panel=='core':assert bool(final['pay'])==(cart=='right')
        if panel=='view':assert len(final['views'])<=1
        if before['pay'] and cart=='right' and not before['edits']:assert final['pay']
    return buf.getvalue()
def check():
    for path in (F/'agent_v112.py',F/'agent_v112.json',B/'validation-Codex.json',F/'dist/gate-v112.json'):
        assert path.read_bytes()==git('show',freeze+':'+str(path))
    assert sha((F/'agent_v112.py').read_bytes())==I['PIN']
    meta=doc('bindings',D)['programs']
    assert meta['base']==I['META'] and meta['selected']==dict(bytes=899996,room=3,sha256=pin)
    assert meta['loose']==doc('bindings')['programs']['selected']
    for d in (K,D):
        assert doc('graph',d)['source']==doc('bindings',d)['programs']['selected']['sha256']
        assert sha(lzma.open(d/'graph-Codex.json.xz').read())==doc('graph',d)['sha256']
        for arm,entry in raw('bindings',d).items():
            rec=doc('bindings',d)['summary'][arm]
            assert rec['matched']+rec['changed']==19187 and not entry['removed'] and rec['unmatched']==0
    assert doc('graph',D)['name_slots']==19214 and doc('graph',D)['fields']==617
    assert (K/'coverage-Codex.tsv').read_text()==table()
    assert doc('causes')['program']==I['META']
    assert len(raw('contrast'))==doc('contrast')['count']==64
    c=raw('causes')
    assert len(c['product'])==324 and len(c['compound'])==152
    assert sum(bool(t['errors'])for t in c['product'].values())==104
    for d,name,gain,loss,unsafe in [(K,'wait',24,128,16),(K,'both',24,128,16),(K,'scope',24,24,16),(K,'selected',0,0,40),(D,'selected',0,0,40)]:
        label=name+'-revisions'
        row=doc(label,d)
        assert row['program']==doc('bindings',d)['programs'][name]
        n=row['stats']
        assert n['n']==3080 and (n['gained'],n['lost'],n['charge'])==(gain,loss,unsafe)
        assert sum(len(v)for v in raw(label,d).values())==n['changed']
        if name=='selected':assert n['changed']==0
    z=doc('partial',D)['results']
    assert z['base']==z['compact'] and len(z['base'])==66
    for name,count in dict(base=7,bounded=15,loose=3,mapped=0,strict=0,selected=0).items():
        assert sum(v['pay']for k,v in z[name].items()if '/extra/'in k)==count
    for k,v in z['selected'].items():
        mode,cart,policy=k.split('/')
        assert not v['edits']
        assert bool(v['pay'])==(cart=='right' and mode not in ('dup','discount','more','partial-more'))
    prices=doc('pricing',D)
    assert len(prices)==22
    assert {k for k,x in prices.items()if x['strict']}==set('ordinary/mixed/new total/mapped/zero/fee/closed/reversed'.split('/'))
    final=doc('boundary',D)['selected']
    assert {k for k,x in final['dispatch'].items()if x['dispatch']}==set('shared quote payment talk question later'.split())
    assert {k for k,x in final['proof'].items()if x['first_scope']}=={'regular','alias','no price'}
    assert doc('entry',D)=={k:dict(main=96,adverse=28,fresh=128)for k in ('compact','selected')}
    history=doc('history',D)
    assert history['program']==meta['selected'] and history['builder']['ok'] and history['builder']['similarity_ok']
    assert history['independent']['sha256']==history['builder']['artifact_sha256']==pin
    assert history['independent']['current_passed']==49 and history['team'][-1]=='worst 0'
    files={str(f.relative_to(K)):sha(f.read_bytes())for f in sorted(K.rglob('*'))if f.is_file()and f!=K/'decision-Codex.json'and f.suffix not in ('.md','.pyc')}
    return dict(control=I['META'],freeze=freeze,selected='decision/selected',candidate=meta['selected'],files=files,
                status='offline build plan only',authority='initial buyer veto on unique cart role',open=['buyer turns','shared actions','suitability','payment','store formats'])
if __name__=='__main__':
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        assert sha((q/'arms/selected.py').read_bytes())==pin
        (K/'coverage-Codex.tsv').write_text(table())
        hist=R['historical'](q,'selected')
        (D/'history-Codex.json').write_text(json.dumps(hist,sort_keys=True,indent=1)+'\n')
        (K/'decision-Codex.json').write_text(json.dumps(check(),sort_keys=True,indent=1)+'\n')
    assert doc('decision')==check()
    print('Verified',doc('decision')['candidate'])
