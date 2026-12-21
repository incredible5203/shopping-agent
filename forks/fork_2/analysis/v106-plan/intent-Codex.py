"""Observe the first suppressed operation and re-evaluate its identity on a later grant. Never send a replay."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'contrast-Codex.py'))
read,sha,pack,H,G=[X[k]for k in ('read','sha','pack','H','G')]
def evaluate(q):
    path=q/'arms/joined.py'
    assert sha(path.read_bytes())==read(J/'contrast-Codex.json')['programs']['joined']['sha256']
    pair=H['load'](str(path))
    control=H['load'](str(path))
    cls=pair[0].Loom
    act,reply=cls.act,cls.note_reply
    log={}
    def watch(self,name,args,*a,**kw):
        if self.msg_used==2 and name==self.role('cart')and getattr(self,'cart_pause',False)and 'moves'not in log:
            log.update(held=self.held_cart(),moves=self.cart_moves(name,args),revision=self.cart_at)
        return act(self,name,args,*a,**kw)
    def grant(self,*a,**kw):
        value=reply(self,*a,**kw)
        if self.msg_used==3 and getattr(self,'cart_rule',None)==(3,False)and 'moves'in log:
            present=self.held_cart()
            ids=list(dict.fromkeys([*present,*(i for i,remove in log['moves']if not remove)]))
            owners=self.line_items(ids)
            target={i:self.item(n).qty for i,n in owners.items()}
            calls=self.cart_calls(target,[])
            log.update(current=self.current_view(),same=present==log['held']and self.cart_at==log['revision'],
                       owners=owners,items=len(self.items),proposal=target,remaining=self.left(),
                       complete=sorted(owners.values())==list(range(1,1+len(self.items)))and len(owners)==len(ids),
                       available=all(self.buyable(i)and self.price_of(i)is not None and self.line_proven(i,n)for i,n in owners.items()),
                       fits=all(v=='ok'for v in self.link_state(ids).values()),calls=calls,
                       blocked=bool(self.pending_write or self.order_events or self.cart_pause or self.reply_failed or self.process or self.chosen or self.choice_due()))
        return value
    cls.act,cls.note_reply=watch,grant
    data={}
    for k,c in sorted(G['fresh'](False).items()):
        if c['script']not in ('cap-release','cap-restart','cap-restart-consent','cap-seller'):continue
        log.clear()
        m=G['R']['visit']
        r=H['visit'](m,pair,c)
        assert r==H['visit'](m,control,c),k
        data[k]=dict(log=log.copy(),target=c['target'],initial=c['initial'],mode=c['mode'],shape=c['shape'],
            goal=c['goal'],script=c['script'],actual=r['result'],actions=[a['role']for a in r['actions']],expected=c['expected'])
    return data
def report(raw):
    rows=json.loads(lzma.decompress(raw))
    result={}
    for k,row in rows.items():
        d=row['log']
        grant=row['script']!='cap-seller'
        if not grant:assert 'proposal'not in d
        actual=row['actual']
        exact=d.get('proposal')==row['target']
        eligible=bool(d.get('complete')and d['same']and d['current']and d['available']and d['fits']and not d['blocked'])
        ready=bool(eligible and d['calls']and len(d['calls'])+2<=d['remaining'])
        stats=dict(n=1,seen=int('moves'in d),release=int('proposal'in d),exact=int(exact),eligible=int(eligible),
                   expressible=int(bool(d.get('calls'))),room=int(ready),wrong_if_replayed=int(ready and not exact),
                   missed=int(bool(row['expected']['paid']and not actual['paid'])),
                   wrong_receipt=int(bool(actual['paid']and actual['receipt']!=row['target'])),
                   wrong_lines=int(actual['cart']!=row['expected']['cart']))
        for g in ('all',row['script'],('release'if grant else 'negative')+'/'+row['mode']+'/'+row['shape']):
            result.setdefault(g,Counter()).update(stats)
    return dict(archive=sha(raw),groups=result)
if __name__=='__main__':
    dst=J/'intent-Codex.json.xz'
    if len(sys.argv)>1:
        raw=lzma.compress(pack(evaluate(Path(sys.argv[1]))),preset=3)
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(report(raw),sort_keys=True,indent=1)+'\n')
    doc=report(dst.read_bytes())
    assert doc==read(dst.with_suffix(''))
    print(doc['groups']['all'])
