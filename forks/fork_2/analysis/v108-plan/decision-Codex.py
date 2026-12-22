"""Reconstruct selected source and verify the decision against the archived visits."""
from pathlib import Path
import ast,sys,runpy,lzma,json,hashlib
J=Path(__file__).resolve().parent
F=J.parent.parent
def module(n):return runpy.run_path(str(J/(n+'-Codex.py')))
def read(p):return json.loads(p.read_bytes())
def doc(n):return read(J/(n+'-Codex.json'))
def sha(b):return hashlib.sha256(b).hexdigest()
def unpack(n):
    raw=(J/(n+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==doc(n)['archive'],n
    return json.loads(lzma.decompress(raw))
def meta(s):
    b=s.encode()
    return dict(sha256=sha(b),bytes=len(b),room=899999-len(b))
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    source=(F/'agent_v107.py').read_bytes()
    if '--installed'in sys.argv:
        assert (F/'agent.py').read_bytes()==source==(F/'dist/agent.py').read_bytes()
    assert sha(source)==module('trials')['PIN']==doc('graph')['source']
    assert read(F/'agent_v107.json')['artifact']==dict(bytes=len(source),sha256=sha(source))
    r=module('refusal')
    v=r['R']['variants'](source)
    v.update(close=r['add'](v['guard']),end=r['add'](v['phrase']))
    v.update(module('trials')['variants'](source))
    v.update(module('stop')['build'](source))
    compiled={a:meta(s)for a,s in v.items()}
    for name in ('sample','combined','selected','final','closing-words','price','settle','closing','bound','holdout','audit','close'):
        for a,p in doc(name)['programs'].items():assert compiled[a]==p,(name,a)
    assert compiled['close']==dict(sha256='7ff16dffb056134e03f58d4de6479f19367af1d9d9cf17dc0a677d41c18006a8',bytes=899892,room=107)
    def boundary(s):
        tree=ast.parse(s)
        methods={}
        for f in ast.walk(tree):
            if isinstance(f,ast.FunctionDef)and f.name in ('note_reply','cap_stop','reply_holds'):
                assert f.name not in methods
                methods[f.name]=ast.dump(f)
                f.body=[]
        return ast.dump(tree),methods
    b,c=boundary(source),boundary(v['close'])
    assert b[0]==c[0] and len(b[1])==3 and all(c[1][k]!=x for k,x in b[1].items())
    assert all(p['room']>=0 for p in compiled.values())
    return compiled
def dialogues():
    b=unpack('combined')
    assert b['delta']['preference']==b['delta']['bundle']
    for n,arm in [('combined','bundle'),('selected','both'),('final','guard'),('closing-words','close')]:
        t=b if n=='combined'else unpack(n)
        assert t['inputs']==b['inputs'] and t['base']==b['base']
        assert t['delta'][arm]==b['delta']['preference']
        for a,d in t['delta'].items():
            if a not in (arm,'preference'):assert not any(d.values()),(n,a)
        for a in ('base107',arm):
            assert [i for name,i in t['orders']if name==a]==[0,1,2]
        s=doc(n)['stats'][arm]['all']
        assert (s['n'],s['correct'],s['gains'],s['changed'],s['forbidden_ops'],s['valid'])==(7541,4329,168,320,4245,1290)
        assert not any(s[k]for k in ('lost','new','lost_purchase','payment_changes','wrong_receipt','added_write','contacts','extra','more_edits','charges','unfinished','exhausted'))
    bad=doc('sample')['stats']['pause']['all']
    assert (bad['new'],bad['charges'],bad['lost_purchase'],bad['wrong_receipt'])==(278,8,112,31)
    return {k:x['all']for k,x in doc('closing-words')['stats'].items()if k in ('base107','close')}
def prices():
    checks={}
    f=unpack('closing')
    for n,a in [('price','wide'),('settle','both'),('bound','guard'),('closing','close')]:
        r=unpack(n)
        assert r['base']==f['base']
        if n!='price':assert r['delta'][a]==f['delta']['close']
    assert not any(f['delta']['end'].values())
    for name,n in [('original',8),('extra',24)]:
        delta=f['delta']['close'][name]
        assert len(delta)==n
        for k,r in delta.items():
            b=f['base'][name][k]
            assert b['errors']==['charge']and r['errors']==[]and not r['bills']
            assert r['calls'][:-1]==b['calls'][:-1]and r['calls'][-1][0]=='end_without_buying'
            assert len(r['models'])<=len(b['models'])and not r['no_fit']
        checks[name]=doc('closing')['stats'][name]['close']['all']
    old,a,t=[unpack(n)['results'] for n in ('holdout','audit','close')]
    assert old['base107']==a['base107']==t['base107']==t['end']==a['phrase']
    assert a['guard']==t['guard']
    assert doc('holdout')['by']['all']['models']==2 and doc('audit')['by']['guard']['all']['models']==8
    for k,b in t['base107'].items():
        r=t['close'][k]
        if b==r:continue
        assert b['errors']==['charge']and not r['errors']and not r['bills']
        assert all(r[x]==b[x]for x in ('prompt','answer','messages','cart','valid','amount'))
        assert r['calls'][:-1]==b['calls'][:-1] and r['calls'][-1][0]=='end_without_buying'
        assert len(r['models'])<=len(b['models'])and not r['no_fit']
    v=doc('close')['by']['close']['all']
    assert (v['n'],v['gain'],v['miss'],v['charge'],v['lost'],v['extra'],v['models'])==(48,18,2,0,0,0,0)
    checks['further']=v
    seen={}
    panels=[(b,b|f['delta']['close'][n])for n,b in f['base'].items()]+[(t['base107'],t['close'])]
    for base,new in panels:
        for k,r in base.items():
            key=json.dumps([r[x]for x in ('prompt','answer','amount','valid')],sort_keys=True)
            assert seen.setdefault(key,(r,new[k]))==(r,new[k])
    def counts(rows):
        return dict(n=len(rows),correct=sum(not x['errors']for x in rows),valid=sum(bool(x['bills']) and not x['errors']for x in rows),
                    charge=sum('charge'in x['errors']for x in rows),miss=sum('miss'in x['errors']for x in rows),
                    models=sum(len(x['models'])for x in rows),calls=sum(len(x['calls'])for x in rows))
    for arm,rows in zip(('base107','close'),zip(*seen.values())):
        v=checks['distinct_'+arm]=counts(rows)
        assert v['n']==496 and v['miss']==34 and v['valid']==96 and v['charge']==(48 if arm=='base107'else 0)
    return checks
def decide():
    m=build()
    payments=prices()
    outcomes=dialogues()
    for n in ('branches','objections','causes','ledger','routes','first','repeat'):unpack(n)
    assert doc('ledger')['count']==16 and doc('repeat')['visits']==1222
    assert len((J/'timing-Codex.tsv').read_text().splitlines())==2497
    assert all(x['base107']==x['close'] for x in doc('branches')['paths'].values())
    for name in ('full','screen','retained','legacy','sellers'):
        r=doc(name+'-close')
        assert r['program']==m['close']
        if name in ('screen','full'):assert not any(unpack(name+'-close').values())
    assert doc('full-close')['stats']==doc('full-both')['stats']
    panel=doc('screen-close')['results']
    assert panel==doc('screen-both')['results']==doc('screen-guard')['results']
    assert sum(x['n']for x in panel.values())==39554 and {k for k,x in panel.items()if x['baseline']!=x['observed']}=={'outdoor'}
    assert doc('retained-close')['results']==doc('retained-both')['results']
    assert doc('legacy-close')['panels']==doc('legacy-both')['panels']
    assert sum(g['n']for g in doc('sellers-close')['records'].values())==1392
    for a in ('close','both'):module('gates')['check'](doc('gates-'+a),a)
    records={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name not in ('decision-Codex.json','README.md','review-Codex.md')}
    return dict(control=m['base107'],selected=m['close'],arm='close',sources=m,price=payments,dialogues=outcomes,records=records)
if __name__=='__main__':
    d=decide()
    if '--capture'in sys.argv:(J/'decision-Codex.json').write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
    assert d==doc('decision')
    print('Verified',d['selected'],len(d['records']))
