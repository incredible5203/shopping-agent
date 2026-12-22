"""Independent arithmetic and cache oracles, plus exposed routing and ambiguity controls."""
from pathlib import Path
from collections import Counter
from fractions import Fraction
from itertools import product
import sys,runpy,json,lzma,hashlib,copy,operator
K=Path(__file__).resolve().parent
N=K.parent/'v111-plan/race61'
M=runpy.run_path(str(N/'measure-Codex.py'))
A=runpy.run_path(str(N/'adapt-Codex.py'))
load,shop,put,read=M['load'],M['shop'],M['put'],lambda p:json.loads(p.read_bytes())
def cold(m,s):
    t=shop(m)
    t.full=copy.deepcopy(s.full)
    t.rows_rev=s.rows_rev
    return sorted(t.record_words('keys')),t.unit_sizes()
def updates(m,alternate):
    deck={}
    for col in ('specs','traits','item_attributes'):
        for variant in ('quantity','units','name','stock','repeat','absent','tie','replace','type'):
            key=col+'/'+variant
            base=dict(id='p-123456789abc',aisle='fixtures',price=79,stock=True)
            first=dict(base,**{col:dict(width='11 mm',finish='matte')})
            last=copy.deepcopy(first)
            if variant=='quantity':last[col]['width']='18 mm'
            if variant=='name':last[col]=dict(depth='11 mm',finish='matte')
            if variant=='units':last[col]['width']='77 Hz'
            if variant=='stock':last['stock']=False
            if variant=='absent':last={**base,'title':'new text'}
            if variant=='tie':last.update(other=dict(depth='18 cm',weight='2 kg'))
            if variant=='replace':last.update(other=dict(depth='18 cm',weight='2 kg',coating='soft'))
            if variant=='type':last[col]['width']=False
            deck[key]=[first,first,first,last,last,last]
    states={key:shop(m)for key in deck}
    for s in states.values():s.id_key='id'
    results={k:[]for k in deck}
    for a,b in (product(range(6),reversed(deck)) if alternate else product(deck,range(6))):
        k,i=(b,a)if alternate else(a,b)
        s=states[k]
        s.absorb(copy.deepcopy(deck[k][i]))
        prior=s.word_cache[1],s.unit_cache[1]
        state=sorted(s.record_words('keys')),s.unit_sizes()
        oracle=cold(m,s)
        hit=[prior[0] is not s.word_cache[1],prior[1] is not s.unit_cache[1]]
        assert hit[0]==hit[1]
        assert s.record_words('keys') is s.word_cache[1] and s.unit_sizes() is s.unit_cache[1]
        results[k].append(dict(step=i+1,rows=s.rows_rev,size=len(s.full),truth=oracle,seen=state,correct=state==oracle,
                               rebuild=hit[0],amount=s.amount_word('11mm'),hz=s.amount_word('77hz'),review=s.review_updates.copy()))
    assert all(r['size']==1 for group in results.values()for r in group)
    return results
def dimensions(m):
    s=shop(m)
    units={'GB':('data',1000),'MB':('data',1),'gb':('data',1000),'mb':('data',1),'mm':('length',1),'cm':('length',10),
           'm':('length',1000),'meter':('length',1000),'meters':('length',1000),'L':('volume',1000),'l':('volume',1000),
           'liter':('volume',1000),'liters':('volume',1000),'ml':('volume',1)}
    checks={'under':operator.lt,'over':operator.gt,'at most':operator.le,'at least':operator.ge}
    s.items=[m.Item('probe','probes',1,[])]
    for u,v,op,offset in product(units,units,checks,(-1,0,1)):
        a,b=units[u],units[v]
        # Render the two sides from the same rational base with a one-millionth shift.
        def decimal(n):
            scaled=n*10**10
            assert scaled.denominator==1
            q,r=divmod(int(scaled),10**10)
            return (str(q)+'.'+str(r).zfill(10)).rstrip('0').rstrip('.')
        x=Fraction(125,2);y=x+Fraction(offset,1000000)
        need=op+' '+decimal(x/a[1])+' '+u
        seen=decimal(y/b[1])+' '+v
        put(s,{'facets':{'measure':seen,'origin':'north'}})
        expected=a[0]==b[0]and checks[op](y,x)
        obs=s.need_stated('i','measure',need,True)
        yield [u,v,op,offset,need,seen,expected,obs]
def multi(m):
    s=shop(m)
    s.items=[m.Item('probe','probes',1,[])]
    for need,seen,want in [('under 10 cm','9 cm, 13 cm',False),('under 10 cm','9-12 cm',False),('under 10 cm','9',False),
            ('under 10 cm','9 cm/s',False),('under 10 cm','9 cm per second',False),('under 10 cm','9 cm (90 mm)',True),
            ('at most 1 L','1 L (1000 ml)',True),('at most 1 L','1.5 L',False),('under 10 cm','10 cm measured',False),
            ('under 10 cm','9 cm measured',True),('at least 2 m','2 m²',False),('under 10 cm','-1 cm',False),
            ('under 0.000000000001 m','0 mm',True),('over 0.000000000001 m','0.0000000011 mm',True),
            ('at least 1 GB','1 Gb',False),('at most 32 GB','32 GB usable',True)]:
        put(s,{'attrs':{'measure':seen,'maker':'north'}})
        yield [need,seen,want,s.need_stated('i','measure',need,True)]
def main(q,out):
    info={}
    data={}
    with lzma.open(M['R']/'products.jsonl.xz','rt') as f:raw=[json.loads(line)['product']for line in f]
    for arm in ('base','compact','scale','parse','metric','cache','paired','fresh','selected','block'):
        m=load(q,arm)
        d=data[arm]={}
        if arm in ('base','cache','paired','fresh','selected'):
            d['refresh']=updates(m,False)
            assert d['refresh']==updates(m,True)
        if arm in ('base','scale','selected','block'):
            d['measure']=list(dimensions(m))
            d['stress']=list(M['stress'](m))
            d['multi']=list(multi(m))
        d['reading']=[M['request_result'](m,c)for c in M['literal_cases']()]
        d['controls']=M['controls'](m)
        if arm in ('base','selected','block'):
            lost,actual=M['products'](m,raw)
            d['records']=[[*k,r]for k,r in actual.items()]
            d['omitted']=lost
            d['shapes']=A['typed'](m)
            d['attribution']=A['heard'](m)
            d['direct']=A['grounded'](m)
            d['blind']=list(M['blind'](m))
        for key in ('reading','controls','records','omitted','shapes','attribution','direct','blind'):
            if key in d:assert d[key]==data['base'][key],(arm,key)
        assert all(v=='refuted/confirmed'for v in d['reading'])
        t=info[arm]=dict(readings=len(d['reading']),controls=len(d['controls']))
        for key in ('measure','records','multi','stress'):
            if key not in d:continue
            checks=d[key]if key!='stress'else [r[:-1]for r in d[key]]
            t[key]=dict(n=len(checks),correct=sum(r[-2]==r[-1]for r in checks),false_proof=sum(r[-1]and not r[-2]for r in checks))
        if 'refresh' in d:
            rows=[r for g in d['refresh'].values()for r in g]
            t['cache']=dict(n=len(rows),current=sum(r['correct']for r in rows),builds=sum(r['rebuild']for r in rows))
        print(arm,t,flush=True)
    b=lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),preset=3)
    (out/'evidence-Codex.json.xz').write_bytes(b)
    (out/'evidence-Codex.json').write_text(json.dumps(dict(programs=read(q/'meta.json'),by=info,archive=hashlib.sha256(b).hexdigest()),indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
