"""Direct instance access on real episodes, interleaved by shop. Match every uninstrumented record."""
from collections import Counter,defaultdict
from pathlib import Path
from itertools import zip_longest
import sys,json,runpy,lzma
J=Path(__file__).resolve().parent
B=runpy.run_path(str(J/'between-Codex.py'))
G,T,pack,sha=B['G'],B['T'],B['pack'],B['sha']
graph=runpy.run_path(str(J/'graph-Codex.py'))
read=G['unpack']
names=('base93','scope94','linked94')
def sample():
    delta=read(J/'orders-Codex.json.xz')
    groups=[]
    for n in G['panels']+['between']:
        if n=='between':
            f=read(J/'between-Codex.json.xz')
            m,c,b=dict(B['W'],visit=B['visit']),B['cases'](),f['control']
            rows={a:b|f['delta'].get(a,{})for a in names}
        else:
            m,c,b,p=G['cases'](n)
            rows=dict(base93=b,scope94=p,linked94=p|delta[n]['linked94'])
        keys=set(sorted(c)[::89])
        for option in sorted({v['script']for v in c.values()}):
            keys.add(next(k for k in sorted(c)if c[k]['script']==option))
        if n=='between':
            keys.update(next(k for k in sorted(c)if k.startswith(s+'/'))for s in ('gap/pending','unchanged/pending','wait-after-gap/pending'))
        groups.append([(n,k,m['visit'],c[k],{a:rows[a][k]for a in names})for k in sorted(keys)])
    return [v for items in zip_longest(*groups)for v in items if v]
compact='pay_term cart_pause delivery_turn delivery_term cart_rule mandate msg_used reply_failed cart_seen_at cart_at cart_lines pending_write checkout_quote_start checkout_quote_pending version checkout_blocked'.split()
def snap(x):
    if x is None or isinstance(x,(str,int,float,bool)):return x
    if isinstance(x,(tuple,list,dict)):
        try:return json.loads(pack(x))
        except (ValueError,TypeError):pass
    return type(x).__name__
def trace(q,arm,deck,fields):
    pair=G['pair'](B['W'],q,arm)
    cls=pair[0].Loom
    path=cls.note_reply.__code__.co_filename
    get,put,hold,init=cls.__getattribute__,cls.__setattr__,cls.purchase_hold,cls.__init__
    logs={}
    counts=Counter()
    initial=Counter()
    def log(key,op,f):
        if f.f_code.co_filename==path:
            site=(key,op,f.f_code.co_qualname,f.f_lineno)
            counts[site]+=1
            return site
    def read(self,key):
        if key in fields:log(key,'get',sys._getframe(1))
        return get(self,key)
    def write(self,key,v):
        site=log(key,'set',sys._getframe(1))
        if site and transitions is not None and key in compact:
            old=snap(get(self,'__dict__').get(key,'<absent>'))
            if old!=snap(v):
                f=sys._getframe(1)
                local={k:snap(t)for k,t in f.f_locals.items()if k in ('instruction','active','turn','limit','eligible','prior_eta','direct')}
                transitions.append([*site,old,snap(v),local])
        return put(self,key,v)
    def start(self,*args,**kw):
        init(self,*args,**kw)
        initial.update(get(self,'__dict__').keys())
    def check(self,*args,**kw):
        answer=hold(self,*args,**kw)
        if transitions is not None:
            d=get(self,'__dict__')
            transitions.append(['purchase_hold',snap(answer),{k:snap(d[k])for k in compact if k in d}])
        return answer
    cls.__getattribute__,cls.__setattr__,cls.__init__,cls.purchase_hold=read,write,start,check
    for n,k,visit,c,expected in deck:
        transitions=None
        if n=='between' and ('/'+c['kind']in k)and not any(x.startswith(c['script']+'/'+c['kind']+'/')for x in logs):
            transitions=logs[k]=[]
        row=json.loads(pack(visit(pair,c)))
        assert row==expected[arm],(arm,n,k)
    cls.__getattribute__,cls.__setattr__,cls.__init__,cls.purchase_hold=get,put,init,hold
    for n,k,visit,c,expected in reversed(deck):
        assert json.loads(pack(visit(pair,c)))==expected[arm],(arm,n,k)
    return dict(sites=[[*k,v]for k,v in sorted(counts.items())],initial=initial,transitions=logs)
def report(data):
    fields={k.split('.',1)[1]for k in graph['read']()['fields']if k.startswith('Loom.')}
    out={}
    for arm,obj in data['runs'].items():
        ids=defaultdict(set)
        for k,op,fn,line,count in obj['sites']:ids[op].add(k)
        covered=ids['get']|ids['set']
        out[arm]=dict(get=len(ids['get']),set=len(ids['set']),observed=len(covered),unseen=sorted(fields-covered),
            sites=len(obj['sites']),initial=len(obj['initial']),examples=len(obj['transitions']),extra=sorted(covered-fields),
            events=sum(r[-1]for r in obj['sites']))
    return dict(scenarios=len(data['order']),by_panel=Counter(k.split('/',1)[0]for k in data['order']),coverage=out,sha256=sha(pack(data)))
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    f=q/'trace-Codex.json.xz'
    dst=q/'trace-Codex.json'
    if q!=J:
        deck=sample()
        data=dict(order=[n+'/'+k for n,k,*_ in deck],runs={})
        fields={k.split('.',1)[1]for k in graph['read']()['fields']if k.startswith('Loom.')}|{'cart_rule'}
        for arm in names:
            data['runs'][arm]=trace(q,arm,deck,fields)
            print(arm,len(deck),flush=True)
        f.write_bytes(lzma.compress(pack(data),preset=3))
        dst.write_text(json.dumps(report(data),sort_keys=True,indent=1)+'\n')
    assert report(read(f))==json.loads(dst.read_bytes())
