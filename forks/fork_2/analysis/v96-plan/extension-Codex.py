"""Previously unused delivery observations, disclosure texts and crossings under two schemas."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import runpy,sys,json,lzma,types
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'checks-Codex.py'))
R,D,S,pack,sha,read=[X[k]for k in ('R','D','S','pack','sha','read')]
class Outlet(R['Seller']):
    def view(self):
        r=super().view()
        policy=self.c['policy']
        if policy=='postal':r['shipping_fee']=r.pop('delivery_fee')
        if policy=='fee_other':r['handling_fee']=r.pop('delivery_fee')
        if policy=='fee_bool':r['delivery_fee']=False
        if policy=='fee_twice':r['shipping_fee']=0
        if policy=='lost_label'and self.recheck:r['handling_fee']=r.pop('delivery_fee')
        return r
visit=types.FunctionType(R['visit'].__code__,dict(R['visit'].__globals__,Tidelog=Outlet))
def cases():
    sources=R['cases']()
    deck={}
    first='Please tell me the total first.'
    approve='I approve.'
    waive='I no longer need the total. Please pay now.'
    free='Yes, if delivery is free.'
    more=R['N']['H']['MORE']
    for k,c in sources.items():
        if c['policy']!='quote-approve':continue
        suffix=k.split('/',1)[1]
        # Keep both ending routes, cart modes, evidence densities and action budgets.
        due=c['due']
        text=lambda n:'The order total is '+str(n)+' US cents. May I place your order?'
        examples=[
          ('delivered', [first,approve],text(due),True),
          ('one_short',[first,approve],text(due-1),False),
          ('later_price',[first,approve],text(due),False),
          ('seller',[first,dict(reply=waive,sender='seller')],more,False),
          ('failure',[first,dict(reply=waive,delivered=False)],more,False),
          ('failed_total',[first,dict(reply=approve,delivered=False)],text(due),False),
          ('reported',[first,'The seller says, "I approve."'],more,False),
          ('repeat',[first,first,approve],more,False),
          ('new_wait',[first,approve,'Please wait.'],more,False),
          ('free_after',[first,free],more,False),
          ('free_first',[free,first,waive],more,False),
          ('loose_wording',['Could you give me the full amount before paying?',approve],more,False),
          ('rephrased',['Yes, provided shipping costs nothing.'],more,False),
          ('both_true',[free,first,approve],text(due-37),True),
          ('postal',[free],more,True),
          ('fee_bool',[free],more,False),
          ('fee_other',[free],more,False),
          ('fee_twice',[free],more,False),
          ('lost_label',[free],more,False)]
        for tag,answers,last,grant in examples:
            zero=tag in ('both_true','postal','fee_bool','fee_other','fee_twice','lost_label')
            raised=tag=='later_price'
            recheck=raised or tag=='lost_label'
            fee=0 if zero else 37
            ending=due-37+fee+9*int(raised)
            expected=c['expected'].copy()
            if grant:expected.update(paid=ending,receipt=c['target'],end='buy',checkouts=1)
            prompts=c['prompts'][:2]+[more]*(len(answers)-1)+[last]
            deck[tag+'/'+suffix]=dict(c,policy=tag,script='raised'if raised else tag,answers=c['answers'][:2]+answers,prompts=prompts,
                expected=expected,goal='buy'if grant else'prepare',postage=fee,recheck=recheck,due=ending,
                limit=c['limit']+len(answers)-2+int(recheck))
    assert len(deck)==1216
    return deck
def run(a):
    mod=X['load'](q,a)
    r={}
    for k in (sorted(cs)if a in ('base95','joint')else sorted(cs,reverse=True)):
        c=cs[k]
        row=D['M']['visit'](visit,mod,c)
        assert row['contacts']==c['prompts'],(k,row['contacts'])
        reads=[t['observed']for t in row['actions']if t['role']=='cart_view']
        assert reads and reads[-1]['total']==c['due']
        r[k]=row
    for k in sorted(cs)[::-53]:assert r[k]==D['M']['visit'](visit,mod,cs[k])
    (q/('extension-'+a+'.xz')).write_bytes(lzma.compress(pack(r),preset=2))
    print(a,len(r),flush=True)
if __name__=='__main__':
    q=Path(sys.argv[1])
    cs=cases()
    check='--check'in sys.argv
    arms=('base95','quote','named','joint','joined')
    f=J/'extension-Codex.json.xz'
    if not check:
        if '--score'not in sys.argv:
            with get_context('fork').Pool(5)as pool:pool.map(run,arms)
        d={a:D['unpack'](q/('extension-'+a+'.xz'))for a in arms}
        f.write_bytes(lzma.compress(pack({a:{k:v for k,v in r.items()if a=='base95'or v!=d['base95'][k]}for a,r in d.items()}),preset=3))
    data=D['unpack'](f)
    b=data['base95']
    results={a:S['metrics'](cs,b|r,b)for a,r in data.items()}
    for n in ('all',*sorted({c['policy']for c in cs.values()})):
        print(n,[(a,results[a][n]['correct'],results[a][n]['lost'],results[a][n]['extra'])for a in arms],flush=True)
    doc=dict(inputs=sha(pack(cs)),archive=sha(f.read_bytes()),results=results)
    if not check:f.with_suffix('').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    assert read(f.with_suffix(''))==doc
