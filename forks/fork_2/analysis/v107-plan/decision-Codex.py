"""Verify the boundary of the proposed change and reconcile gains with actual payments."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ast, json, lzma, runpy, sys

J=Path(__file__).resolve().parent
F=J.parent.parent
def digest(b):return sha256(b).hexdigest()
def read(n):return json.loads((J/(n+'-Codex.json')).read_bytes())
def archive(n):
    b=(J/(n+'-Codex.json.xz')).read_bytes()
    assert digest(b)==read(n)['archive'],n
    return json.loads(lzma.decompress(b))
def source():
    seq=runpy.run_path(str(J/'sequence-Codex.py'))
    b=(F/'agent_v106.py').read_bytes()
    if '--installed'in sys.argv:
        assert b==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    variants=seq['T']['variants'](b)
    meta=read('sequence')['programs']
    variants.update(chain=seq['carry'](variants['reply']),neutral=seq['carry'](variants['base106']))
    def boundary(s):
        tree=ast.parse(s)
        method,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
        uses={}
        for name in ('pay','active','eligible','asking','priced_reply'):
            uses[name]=sorted([n.lineno,type(n.ctx).__name__]for n in ast.walk(method)if isinstance(n,ast.Name)and n.id==name)
        method.body=[]
        return ast.dump(tree),uses
    base,_=boundary(b)
    for k,t in meta.items():
        raw=variants[k].encode()
        assert t==dict(sha256=digest(raw),bytes=len(raw),room=899999-len(raw))and t['room']>=0
        check,uses=boundary(raw)
        assert base==check
        if k=='chain':
            assert t['sha256']=='7a4654e7ff00a7d52b3c03b1ca29c99de80f57b1f1442c998aed157d923e2625'
            assert [v[0]for v in uses['pay']]==[8135,8136,8136,8149,8216,8229,8238]
            assert [v[0]for v in uses['priced_reply']]==[8215,8218,8219,8246,8247,8253]
            assert all(sum(ctx=='Store'for _,ctx in uses[n])==1 for n in ('active','eligible','asking','priced_reply'))
            sites=uses
    return meta,sites
def check():
    meta,uses=source()
    exp=runpy.run_path(str(J/'experiment-Codex.py'))
    evaluate=exp['evaluate']
    d=archive('sequence')
    assert d['programs']==meta
    seq=read('sequence')['stats']
    gains=Counter()
    payments=Counter()
    for group,entries in d['inputs'].items():
        sums=Counter()
        for key,c in entries.items():
            b=d['base'][group][key]
            t=d['delta']['chain'][group].get(key,b)
            r=evaluate(c,b,t)
            sums.update(r)
            assert not any(r[k]for k in ('lost','new','charges','extra','contacts','exhausted','local','unfinished')),(key,r)
            assert r['forbidden_ops']<=evaluate(c,b,b)['forbidden_ops']
            if r['gains']:gains[group]+=1
            if t['result']['paid']!=b['result']['paid']:
                assert not b['result']['paid'] and t['result']['paid']==c['expected']['paid']>0
                assert t['result']['receipt']==c['target'] and group=='extra'
                errors=exp['G']['errors'](c,t)
                assert set(errors) in (set(),{'unauthorized edit'})
                payments['prior_edit'if errors else 'fully_correct']+=1
        assert all(seq['chain'][group][k]==v for k,v in sums.items())
    assert gains==dict(extra=240,interrupt=192,limits=96)
    assert payments==dict(prior_edit=120,fully_correct=120)
    assert [seq[k]['all']['correct']for k in ('base106','reply','neutral','chain')]==[1961,2153,2177,2489]
    assert read('contrast')['stats']['always']['all']['charges']==4
    assert read('extended')['stats']['joint']['all']['new']==144
    assert read('fees')['groups']['fee']['all']['omitted_buy']==16
    words=archive('chain-wording')
    simple=archive('wording')
    assert words['inputs']==simple['inputs']and words['base']==simple['base']
    blocked=Counter()
    for n in ('negative','chain-wording'):
        a=archive(n)if n=='negative'else words
        diff=a['delta']['chain']if n=='negative'else a['changes']
        totals=Counter()
        for k,c in a['inputs'].items():
            b=a['base'][k]
            t=diff.get(k,b)
            r=evaluate(c,b,t)
            totals.update(r)
            assert not any(r[x] for x in ('new','lost','charges','contacts','extra','local','exhausted','unfinished'))
            assert r['forbidden_ops']<=evaluate(c,b,b)['forbidden_ops']
            if b['result']['paid']!=t['result']['paid']:
                held,gap,kind,_=k.split('/',3)
                assert n=='chain-wording' and held=='complete' and kind=='reported' and not t['result']['paid']
                blocked[gap]+=1
        assert all(read(n)['stats']['chain']['all'][k]==v for k,v in totals.items())
    assert blocked==dict(delivery=16,opinion=16)
    for arm,prefix in [('reply',''),('chain','chain-')]:
        for label in ('screen-'+arm,'full-'+arm,prefix+'products',prefix+'sellers'):
            assert read(label)['program']==meta[arm]
            if 'sellers'not in label:archive(label)
        shops=read('screen-'+arm)['results']
        assert len(shops)==30 and sum(i['n']for i in shops.values())==39554
        assert all(i['baseline']==i['observed'] for i in shops.values())
        products=read(prefix+'products')['panels']
        assert sum(i['stats']['total']for i in products.values())==6040
        assert all(i['control']==i['observed']for i in products.values())
        assert sorted(i['n']for i in read(prefix+'sellers')['records'].values())==[240,384,768]
        rows=read('full-'+arm)['stats']
        assert [rows['chronological'].get(k,0)for k in ('n','correct','forbidden_ops','charges','changed')]==[10704,8208,2816,0,384 if arm=='chain'else 0]
        assert all(not v.get(k)for v in rows.values()for k in ('lost','new','effect','increased_edits','increased_charges','extra','local','contacts','exhausted'))
    assert read('retained')['program']==meta['chain']
    assert sum(i['total']for i in read('retained')['results'].values())==4514
    assert [v['fields']for v in read('retained')['results'].values()if v['changed']]==[{'frames':38}]
    assert read('path')['programs']==['base106','chain','last','reply']
    gate=runpy.run_path(str(J/'gates-Codex.py'))
    for arm in ('reply','chain'):gate['check'](read('gates-'+arm),arm)
    return dict(control=meta['base106'],selected=meta['chain'],sites=uses,corrected=gains,restored_payments=payments,
                prevented_reported_speech_charges=blocked,
                records={p.name:digest(p.read_bytes())for p in sorted(J.glob('*-Codex.*'))if p.name!='decision-Codex.json' and p.suffix not in ('.md','.py')})
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run with assertions')
    result=check()
    if '--capture'in sys.argv:(J/'decision-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert read('decision')==result
    print(result['selected'],result['corrected'],result['restored_payments'],result['prevented_reported_speech_charges'])
