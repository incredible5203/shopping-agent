"""Previously unseen read histories. In each buyer contract the store controls when its quote becomes usable."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from multiprocessing import get_context
from itertools import zip_longest
import json,lzma,sys,runpy,types,time
J=Path(__file__).resolve().parent
Q=runpy.run_path(str(J/'quantity-Codex.py'))
T,R,D,pack,sha=Q['T'],Q['R']['R'],Q['D'],Q['pack'],Q['sha']
class Seller(R['N']['Nursery']):
    reads=0
    def respond(self,body):
        if body.get('action',{}).get('name')==self.names['cart_view']:self.reads+=1
        return super().respond(body)
    def view(self):
        r=super().view()
        policy=self.c['policy']
        if not self.reads:return r
        threshold={'corrected':2,'corrected_alias':2,'later':3,'restored':2,'positive':2,'ordinary':1}.get(policy,99)
        if self.reads<threshold:
            if policy in ('restored','bad_total'):r['total']=None
            elif policy in ('two_units','ambiguous'):r['shipping_fee']=5
            else:r['delivery_fee']=False
        if policy=='ambiguous' and r['lines']:r['lines'][0]['units']=999
        if policy in ('corrected_alias','two_units'):
            for item in r['lines']:item['quantity ordered']=item.pop('qty')
        return r
visit=types.FunctionType(R['visit'].__code__,dict(R['visit'].__globals__,Tidelog=Seller))
def cases():
    done={}
    for k,c in R['cases']().items():
        if c['policy']!='conflicting' or not c['expected']['uncertain']:continue
        for policy in ('corrected','corrected_alias','later','restored','positive','ordinary','two_units','ambiguous','bad_total'):
            for room in (0,5):
                # If two later views are needed there must be enough budget to get them.
                if policy=='later'and not room:continue
                yes=policy in ('corrected','corrected_alias','later','restored','ordinary')
                fee=37 if policy=='positive'else 0
                expected=deepcopy(c['expected'])
                if yes:expected.update(paid=c['due'],receipt=c['target'],end='buy',checkouts=1)
                done[f"{policy}/{room}/"+k.split('/',1)[1]]=dict(c,policy=policy,script=policy,postage=fee,
                    limit=len(c['answers'])+len(expected['writes'])+3+room,expected=expected,
                    due=c['due']+fee,goal='buy'if yes else'prepare',recheck=True)
    return done
def run(a):
    rows={}
    path=q/f'arms/{a}.py'
    pair=Q['load'](str(path))
    for k,c in sorted(deck.items(),reverse=a=='guarded'):
        rows[k]=D['M']['visit'](visit,pair,c)
    print(a,len(rows),flush=True)
    return a,rows
def score(cs,data):
    results={}
    for a,diff in data.items():
        stats=results[a]={}
        for k,b in data['base96'].items():
            c=cs[k]
            t=diff.get(k,b)
            r=Q['summarize'](c,b,t)
            r['wrong_payment']=int(bool(t['result']['paid']and not c['expected']['paid']))
            r['missed']=int(bool(not t['result']['paid']and c['expected']['paid']))
            for g in ('all',c['policy'],c['shape'],c['route']):stats.setdefault(g,Counter()).update(r)
    return results
if __name__=='__main__':
    q=Path(sys.argv[1])
    deck=cases()
    with get_context('fork').Pool(3)as workers:rows=dict(workers.map(run,(['base96','window'] if '--window' in sys.argv else ['base96','separate','guarded'])))
    data={a:{k:r for k,r in v.items()if a=='base96'or r!=rows['base96'][k]} for a,v in rows.items()}
    stem='recovery-joint' if '--window' in sys.argv else 'recovery'
    dst=q/(stem+'.json.xz')
    dst.write_bytes(lzma.compress(pack(data),preset=3))
    doc=dict(archive=sha(dst.read_bytes()),inputs=sha(pack(deck)),stats=score(deck,data))
    (q/(stem+'.json')).write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
    for a,s in doc['stats'].items():print(a,s['all'],flush=True)
