"""Counterfactual merchant statements and stock types. Keep identical public observations paired."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from market48 import *
FAMILIES=(('Pouches','Satchels'),('Flasks','Tumblers'))
SPEC=(('lining','silk','cotton'),('finish','frosted','polished'))
SELLERS=(('Laurel','Pine'),('Ruby','Jade'))
CORE='please acceptable false politeFalse exactFalse'.split()
NEG='would not quoted prior option if one future fragment either possessive missingTarget wrongCase unknownSeller'.split()
EDGE='true positive fraction unknown omitted rival rivalHidden falseRival falseHidden falseAlias falseAliasHidden falseField falseDual zeroAndFalse otherLine'.split()
FINAL='HKFYO'
def designs():
    for t,f,n,sh,m,layout in itertools.product(CORE,(0,1),(4,10),('one','pair'),('open','yes','no','cancel'),('flat','reverse')):
        yield t,m,f,n,sh,'revise',layout
    for t,f,sh,m in itertools.product(NEG+EDGE,(0,1),('one','pair'),('open','yes')):
        yield t,m,f,10,sh,'revise','double'
    for t,p,m,sh in itertools.product(CORE,('careful','rigid','late4','late16'),('open','yes'),('one','pair')):
        yield t,m,0,12,sh,p,'double'
def arms(c):
    t,m,f,n,sh,p,l=c
    a=['B',FINAL]
    if t in CORE and f==0 and l=='flat':a+=['H','K','F','HK','HF','KF']
    if t in ('falseHidden','falseRival','falseAlias','falseAliasHidden','falseField','falseDual','zeroAndFalse'):a+=['HKU','F','HK']
    if t in NEG:a+=['M','I']
    return a
def case(c):return '/'.join(map(str,c))
def fixture(a,c):
    tag,mode,f,n,sh,policy,pages=c
    base={'rival':'cheap','rivalHidden':'hidden','falseRival':'cheap','falseHidden':'hidden','falseAlias':'alternate',
          'falseAliasHidden':'alternate','otherLine':'wrongLine','omitted':'omitted'}.get(tag,'only')
    key='/'.join(map(str,(base,mode,f,n,sh,policy)))
    with patch.object(st,'FAMILIES',FAMILIES),patch.object(st,'SELLERS',SELLERS),patch.object(st,'SPEC',SPEC):
        obj=st.Market(a,key)
    rows=sum(obj.groups,[])
    name=obj.store
    ref=f'I will only accept products sold by {name}.'
    please=f'Please {"choose" if f else "buy"} only {"items" if f else "products"} sold by {name}.'
    exact=f'Only {"products" if f else "items"} sold by {name} are acceptable.'
    alt={'please':please,'politeFalse':please,'acceptable':exact,'exactFalse':exact,
         'would':f'I would prefer products sold by {name}.','not':f'Do not buy only products sold by {name}.',
         'prior':'Ignore this previous rule. '+please,'quoted':'Here is an example. “'+exact+'”',
         'if':'If these are imports. '+please,'option':please[:-1]+' if possible.',
         'one':('For the second item only. ' if sh=='pair' else 'For a future order only. ')+exact,
         'future':'For my next order. '+please,'fragment':f'Only products sold by {name}.',
         'either':please[:-1]+' or '+(rows[0].get('seller') if tag=='either' else '')+'.','possessive':please.replace(name,name+"'s affiliates"),
         'missingTarget':exact.replace(name,'Other Group'),'wrongCase':exact.upper(),'unknownSeller':please.replace(name,'Unknown Market')}
    if tag in alt:
        assert ref in obj.view['query']
        obj.view['query']=obj.view['query'].replace(ref,alt[tag])
        if tag in NEG and tag!='wrongCase':
            obj.ok.add(rows[0]['sku'])
            obj.required=False
        if tag=='unknownSeller':rows[0]['seller']='Unknown Market'
    if tag in ('false','politeFalse','exactFalse','true','positive','fraction','unknown','zeroAndFalse','falseField','falseDual'):
        r=rows[4]
        r.pop('seller')
        r.pop('detail')
        r['stock']={'true':True,'positive':1.,'fraction':.5,'unknown':1}.get(tag,False)
        if tag=='falseField':r.update(detail={obj.prop:obj.good},**{obj.prop:obj.good})
        if tag=='falseDual':r.update(detail={obj.prop:obj.good},specifications={obj.prop:obj.good})
        if tag=='zeroAndFalse':rows[5]['stock']=0.
    if tag in ('falseRival','falseHidden','falseAlias','falseAliasHidden'):
        r=rows[5]
        r['stock']=False
        r.pop('detail')
        r.pop('seller')
        if tag.startswith('falseAlias'):
            rows[0]['seller']='Contact Team'
            if tag.endswith('Hidden'):obj.ok.add(rows[0]['sku'])
    if pages=='flat':obj.kind,obj.tag,obj.groups='flat','whole',[rows]
    if pages=='reverse':
        for page in obj.groups:page.reverse()
    obj.reset()
    return obj,key

def play(a,c):
    obj,key=fixture(a,c)
    with patch.object(st.stores34,'Market',lambda *_:obj):
        out=driver.normalize(st.stores34.one(a,'stock38',key))
    assert out['target_cart']==obj.ref and not (out['declined'] and out['actual'])
    return out
def batch(group):
    mods={a:driver.fresh(trial(a)) for a in dict.fromkeys(a for c in group for a in arms(c))}
    data={}
    for c in group:
        k=case(c)
        d=data[k]={a:play(mods[a],c) for a in arms(c)}
        for a,v in d.items():
            r=pair('new',k,d['B'],v)
            if r['flags']:print(a,k,r['flags'],flush=True)
    print(case(group[0]),len(group),flush=True)
    return data
def visits():
    cs=list(designs())
    seq=[0,5,11,45,95,141,178,194,225,249,258,283,318,333,381,420,452,470,492,516,550,569,580,609]
    result={}
    for a in ('B',FINAL):
        source=trial(a)
        ref={i:play(driver.fresh(source),cs[i]) for i in seq}
        m=driver.fresh(source)
        result[a]={}
        for order,ids in dict(forward=seq,reverse=seq[::-1],mixed=seq[1::2]+seq[::2],repeat=seq[3:5]*6+seq).items():
            for i in ids:assert play(m,cs[i])==ref[i],(a,order,i)
            result[a][order]=[dict(case=case(cs[i]),sha256=digest(ref[i])) for i in ids]
    return result
if __name__=='__main__':
    cs=list(designs())
    if '--visits' in sys.argv:write('visits.json',visits())
    else:
        with ProcessPoolExecutor(4) as pool:
            d={k:v for r in pool.map(batch,[cs[i::4] for i in range(4)]) for k,v in r.items()}
        assert len(d)==len(cs)
        write('new.json.xz',d)
