"""Reconstruct the proposed source and check every panel against its control and acceptance criteria."""
from pathlib import Path
import ast,sys,json,lzma,runpy
J=Path(__file__).resolve().parent
A=J.parent
F=A.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read,sha,I=[T[k]for k in ('read','sha','I')]
def doc(n):return read(J/(n+'-Codex.json'))
def archive(n):
    raw=(J/(n+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==doc(n)['archive'],n
    return json.loads(lzma.decompress(raw))
def check():
    raw=(F/'agent_v108.py').read_bytes()
    assert read(F/'agent_v108.json')['artifact']==dict(bytes=len(raw),sha256=sha(raw))
    assert sha(raw)==I['PIN']
    if '--installed'in sys.argv:
        assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    variants=T['variants'](raw)
    programs={}
    for k,s in variants.items():
        b=s.encode()
        programs[k]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        assert len(b)<900000
    chosen=programs['ready']
    assert chosen==dict(bytes=899696,room=303,sha256='e3d500c4f9910afe2add19b2643fdb4cd86cbb11e6538c51afee28f6d858b24d')
    control=ast.parse(raw)
    trial=ast.parse(variants['ready'])
    for n in ('note_reply','reply_holds'):I['method'](trial,n).body=I['method'](control,n).body
    assert ast.dump(control)==ast.dump(trial)
    for n in ('pilot','comparison','first-price','bound','prices','verified','confirm'):
        r=doc(n)
        assert all(programs[k]==v for k,v in r['programs'].items())
        assert r['programs']==archive(n)['programs']
    first,second,prices=[archive(n)for n in ('first-price','bound','prices')]
    assert first['base']==second['base']
    assert not first['delta']['compact']
    assert all(v==prices['base'][k] for k,v in first['base'].items())
    assert doc('first-price')['stats']['money']['distinct']['models']==8
    assert second['delta']['both']==second['delta']['together']
    assert not set(second['delta']['direct'])&set(first['delta']['final'])
    assert second['delta']['direct']|first['delta']['final']==second['delta']['both']
    assert prices['delta']['both']==prices['delta']['suite']
    assert {k:v for k,v in prices['delta']['suite'].items()if k in first['base']}==second['delta']['both']
    unsafe=archive('context')
    challenge=archive('strict')
    actors=archive('actors')
    for n,z in [('context',unsafe),('strict',challenge),('actors',actors)]:
        assert all(programs[k]==v for k,v in z['programs'].items())
        assert len(z['rows']['base108'])==68
    assert unsafe['rows']['base108']==challenge['rows']['base108']
    assert doc('context')['groups']['suite']['all']['new_charge']==24
    assert doc('actors')['groups']['suite']['all']['new_charge']==20
    assert [doc('strict')['groups'][a]['all']['new_charge']for a in ('speaker','single')]==[4,20]
    assert challenge['rows']['buyer']==challenge['rows']['ready']
    for n in ('strict','actors'):
        s=doc(n)['groups']['ready']['all']
        assert s['paid']==s['new_purchase']==8 and not any(s[k]for k in ('new_charge','extra','lost','requests'))
    safe=archive('verified')
    assert safe['base']==prices['base']
    z=safe['delta']
    assert not z['release'].keys()&z['subject'].keys()
    assert z['ready']==z['buyer']==z['subject']|z['release']
    assert z['ready']==prices['delta']['suite']
    for k,t in z['ready'].items():
        b=prices['base'][k]
        assert not t['errors']and not b['bills']
        assert t['valid']==bool(t['bills']) and t['cart']==b['cart']and b['messages']==t['messages']
        assert len(t['models'])<=len(b['models']) and len(t['calls'])<=len(b['calls'])
    pairs=doc('verified')['stats']
    before,after=[pairs[k]['distinct']for k in ('base108','ready')]
    assert (before['correct'],before['valid'],after['correct'],after['n'],after['gain'],after['valid'])==(706,96,788,788,82,178)
    assert not any(after[k]for k in ('new','charge','miss','lost','extra','models','cart','contacts','wrong_reason'))
    dialogues={}
    for name in ('pilot','comparison'):
        d=archive(name)
        s=doc(name)['stats']
        assert d['orders']==doc(name)['orders']
        assert all(not g for g in d['delta']['both'].values())
        assert d['delta']['basket']==d['delta']['suite']
        if name=='pilot':
            assert not any(d['delta']['compact'].values())
            for n,g in d['delta']['basket'].items():
                a,b=[d['delta'][arm][n]for arm in ('wait','prefer')]
                assert not a.keys()&b.keys() and g==a|b
            assert s['pause']['all']['lost_purchase']>0
        else:
            assert all([i for k,i in d['orders']if k==arm]==[0,1,2]for arm in ('base108','suite'))
            prior=json.loads(lzma.decompress((A/'v108-plan/closing-words-Codex.json.xz').read_bytes()))
            for n,g in prior['base'].items():
                assert d['base'][n]==g|prior['delta']['close'][n] and d['inputs'][n]==prior['inputs'][n]
        for n,g in d['delta']['suite'].items():
            for k,t in g.items():
                b=d['base'][n][k]
                assert t['result']['paid']==b['result']['paid'] and t['result']['receipt']==b['result']['receipt']
                assert len(t['actions'])<=len(b['actions'])
        value=s['suite']['all']
        assert value['gains']>0 and not any(value[k]for k in ('charges','lost','lost_purchase','payment_changes','new','contacts','wrong_receipt','added_write','more_edits','extra','exhausted','local','unfinished'))
        dialogues[name]={a:z['all']for a,z in s.items()}
    old=archive('comparison')
    d=archive('confirm')
    assert d['inputs']==old['inputs']and d['base']==old['base']
    assert d['delta']['ready']==old['delta']['basket']
    assert not any(d['delta']['buyer'].values())
    assert [i for k,i in d['orders']if k=='ready']==[0,1,2]
    dialogues['confirm']={a:z['all']for a,z in doc('confirm')['stats'].items()}
    assert dialogues['confirm']['ready']==dialogues['comparison']['basket']
    for n in ('screen','full'):
        name=n+'-ready'
        assert doc(name)['program']==chosen
        assert not any(archive(name).values())
    shops=doc('screen-ready')['results']
    assert sum(v['n']for v in shops.values())==39554
    assert {n for n,v in shops.items()if v['observed']!=v['baseline']}=={'outdoor'}
    assert shops['outdoor']['price_changes']['gain']==32
    assert doc('full-ready')['stats']['chronological']['correct']==8208
    f=archive('fees')['rows']
    assert f['base108']==f['ready'] and doc('fees')['groups']['fee']['all']['omitted_buy']>0
    for name,field in [('legacy','panels'),('retained','results')]:
        v=doc(name+'-ready')
        assert v['program']==chosen
        assert v[field]==read(A/'v108-plan'/(name+'-close-Codex.json'))[field]
    # Seller archives hash the name of the treatment as well as the observations.
    # Rebuild that exact wrapper for each label from the independently pinned control.
    for arm in ('close','suite','ready','complete','scale'):
        base=A/'v108-plan'if arm=='close'else J
        seller=read(base/f'sellers-{arm}-Codex.json')
        assert seller['program']==(I['META']if arm=='close'else programs[arm])
        for key,v in seller['records'].items():
            data=json.loads(lzma.decompress((A/f'v104-plan/{key}-Codex.json.xz').read_bytes()))
            normalized={k:g if k=='cases'else {arm:g['renew']} for k,g in data.items()}
            assert v['n']==len(data['cases'])and v['digest']==sha(json.dumps(normalized,sort_keys=True,separators=(',',':')).encode())
    for name in ('branches','causes','residual','first','ledger','routes','repeat'):archive(name)
    assert doc('repeat')['visits']==1222
    assert doc('graph')['source']==sha(raw)
    assert doc('branches')['count']==124
    assert sha((J/'cases-Codex.json.xz').read_bytes())==doc('ledger')['cases']
    assert all(r['base108']['calls']==r['ready']['calls']for r in doc('branches')['paths'].values())
    assert len((J/'timing-Codex.tsv').read_text().splitlines())==2497
    assert doc('residual')['classes']==dict(correct=34624,edit_only=16)
    runpy.run_path(str(J/'gates-Codex.py'))['check'](doc('gates-ready'),'ready')
    selected=programs['scale']
    assert selected==dict(bytes=899719,room=280,sha256='9c9662fb9664098a4d56ea7021f9850a24c296987307681279cd60b305b2aa2d')
    for n in ('complete','scale'):
        ref=ast.parse(variants['ready'])
        trial=ast.parse(variants[n])
        I['method'](trial,'order_pattern').body=I['method'](ref,'order_pattern').body
        assert ast.dump(ref)==ast.dump(trial)
        label,pricing,qa,context=('final','combined','final-actors','final-scope')if n=='complete'else('scale','scaled','scale-actors','scale-scope')
        trial=archive(label)
        assert trial['programs'][n]==programs[n]and trial['base']==d['base']and trial['inputs']==d['inputs']
        assert trial['delta'][n]==d['delta']['ready']
        assert [i for k,i in trial['orders']if k==n]==[0,1,2]
        dialogues[label]=doc(label)['stats'][n]['all']
        assert dialogues[label]==dialogues['confirm']['ready']
        test=archive(pricing)
        assert test['base']==safe['base'] and test['delta'][n]==safe['delta']['ready']
        assert test['programs'][n]==programs[n]
        for tag,old in [(qa,actors),(context,challenge)]:
            v=archive(tag)
            assert v['programs'][n]==programs[n]
            assert v['rows'][n]==old['rows']['ready']and v['rows']['base108']==old['rows']['base108']
        for k,m in [('screen','results'),('full','stats'),('retained','results')]:
            v=doc(k+'-'+n)
            assert v['program']==programs[n] and v[m]==doc(k+'-ready')[m]
            if k!='retained':assert not any(archive(k+'-'+n).values())
        runpy.run_path(str(J/'gates-Codex.py'))['check'](doc('gates-'+n),n)
    sample=archive('quantity')
    for k,n in [('ready','ready'),('ready-numbers','complete'),('base108','base108'),('base108-numbers','numbers')]:
        assert sample['programs'][k]==programs[n]['sha256']
    products=doc('products')
    assert set(products)=={'complete','words','scale','numbers'}
    for n,v in products.items():
        assert programs[n]==v['program']==v['report']['program']
        assert sha((J/f'products-{n}-Codex.json.xz').read_bytes())==v['report']['archive']
        assert v['report']==dict(products['scale']['report'],program=programs[n])
        r=v['report']['panels']['pairs']['stats']
        assert (r['total'],r['correct'],r['gained'],r['result'],r['changed'])==(4576,4328,240,240,520)
    numeric={}
    for n in ('expanded','wide'):
        t=archive(n)
        assert all(m==programs[k]for k,m in t['programs'].items())
        numeric[n]=r=doc(n)['groups']['all']
        assert not any(r[k]for k in ('lost','new','contacts','more','effort'))
    assert numeric['expanded']['gain']==170 and numeric['expanded']['remaining_charges']==22
    assert numeric['wide']['n']==3312 and numeric['wide']['gain']==782
    assert numeric['wide']['remaining_charges']==numeric['wide']['remaining_edits']==0
    assert sum(x['failed']for x in doc('backlog').values())==744
    records={p.name:sha(p.read_bytes())for p in sorted(J.iterdir())if p.is_file()and p.name!='decision-Codex.json'and p.suffix!='.md'}
    return dict(control=programs['base108'],selected=selected,numeric=numeric,variants=programs,prices=dict(control=before,scale=after),dialogues=dialogues,records=records)
if __name__=='__main__':
    dest=J/'decision-Codex.json'
    result=check()
    if '--capture'in sys.argv:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert result==read(dest)
    print('Verified',result['selected'])
