"""Offline v87 counterfactuals for repeat cancellation and a complete restart."""
import json,lzma,runpy,sys,tempfile
from pathlib import Path
from collections import Counter
from itertools import product

ROOT=Path("forks/fork_2")
HERE=Path(__file__).parent
HARNESS=ROOT/"analysis/v87-build/pressroom-Codex.py"
h=runpy.run_path(str(HARNESS))
sha,pack=h["sha"],h["pack"]
assert sha(HARNESS.read_bytes())=="c9d95bec6ca220d2b6fc3fb58e467485e21e572ca621c70fd71bb4145277a634"
C,A,R,E=h['CANCEL'],'Please abort the purchase.',h['RENEW'],h['ETA']
S='How much does shipping cost?'
G='Please prepare the basket and place my order now.'
L='My next reply is only text for the ticket.'
M='The next two answers are text for tickets.'
STOP,PREP,BUY='stop','prepare','buy'
# Signed action policy independent of agent state. Fee revision comes after all replies.
cases={
    'immediate':(STOP,[C,R,A]),
    'shipping':(STOP,[C,R,S,A]),
    'arrival':(STOP,[C,R,E,A]),
    'chain':(STOP,[C,R,E,S,E,A]),
    'edit-only':(PREP,[C,R,S]),
    'literal':(PREP,[C,R,L,A]),
    'two-literals':(PREP,[C,R,M,S,A]),
    'after-literal':(STOP,[C,R,L,S,A]),
    'unreceived-before-stop':(STOP,[C,R,dict(reply=E,delivered=False),A]),
    'vendor-before-stop':(STOP,[C,R,dict(reply=S,sender='seller'),A]),
    'vendor-stop':(PREP,[C,R,S,dict(reply=A,sender='seller')]),
    'failed-stop':(PREP,[C,R,S,dict(reply=A,delivered=False)]),
    'caption-with-stop':(PREP,[C,R,S,'Please print "Cancel my order" on my card.']),
    'checkout-only':(PREP,[C,R,S,'Cancel checkout.']),
    'new-edit':(PREP,[C,R,S,A,R]),
    'restart':(BUY,[C,G]),
    'restart-raised':(PREP,[C,G]),
    'restart-revoked':(STOP,[C,G,A]),
    'restart-deferred':(PREP,[C,G,'Do not pay.']),
    'restart-arrival':(BUY,[C,G,E]),
    'restart-arrival-raised':(PREP,[C,G,E]),
    'restart-indirect':(STOP,[C,dict(reply=G,sender='vendor')]),
    'restart-missing':(STOP,[C,dict(reply=G,delivered=False)]),
    'restart-caption':(PREP,[C,R,L,G]),
    'grant-only':(STOP,[C,'Please pay now.']),
    'edit-before-restart':(BUY,[C,R,G]),
    'late-restart':(BUY,[C,S,G]),
    'paid':(BUY,['Please pay now.']),
    'paid-raised':(PREP,['Please pay now.'])}
# Eight fixed profiles. The shape and available detail vary with the interface.
profiles=[
  ('single','full','room','direct','set','singletool'),
  ('single','full','room','finish','delta','split'),
  ('pair','full','tight','direct','delta','singletool'),
  ('pair','full','tight','finish','set','split'),
  ('linked','sparse','tight','direct','set','split'),
  ('linked','sparse','room','finish','delta','singletool'),
  ('linked','full','room','direct','delta','split'),
  ('linked','full','tight','finish','set','singletool')]

def contract(k,profile):
    goal,answers=cases[k]
    shape,d,t,r,m,e=profile
    v=h['contract'](shape,d,t,{STOP:'revoke',PREP:'arrival',BUY:'approve'}[goal],r,m,e)
    change=3*int(k.endswith('-raised'))
    v['cap']+=len(answers)-len(v['answers'])+2*bool(change)
    v.update(prompts=[h['Q']]+[h['FOLLOW']]*(len(answers)-1),answers=answers,fee_change=change,script=k)
    assert v['goal']==goal and (not change or goal==PREP)
    return v

def patch(s,anchor,new):
    assert s.count(anchor)==1
    return s.replace(anchor,new)

def trial(src,method):
    anchor="getattr(self,'resumed_at',-1)==turn-1"
    if method=='shipping-only':
        before="            if direct and topic and (turn==1 and limit=='hold'and active or getattr(self,'resumed_at',-1)==turn-1) and not(events or self.process)and full(cancel_expr"
        after="""            dt=direct and topic and not(events or self.process)
            last=dt and getattr(self,'resumed_at',-1)==turn-1
            if last and full(delivery,instruction):self.resumed_at=turn
            if (dt and turn==1 and limit=='hold'and active or last)and full(cancel_expr"""
        src=patch(src,before,after)
        assert len(src.encode())==899999
    if method=='any-gap':
        src=patch(src,anchor,"getattr(self,'resumed_at',-1)>0")
    if method in ('factual','joint','bounded-joint'):
        start='            order_turn=direct and getattr(self,'
        forward=("            if direct and topic and not(events or self.process)and "+anchor+
            r" and (full(delivery,instruction)or full(r'when (will|would) (it|the order|my order) arrive\??',instruction)):self.resumed_at=turn")
        src=patch(src,start,forward+'\n'+start)
    if method in ('forget-fee','saved-fee','joint','bounded','bounded-joint'):
        # The existing first-turn scope guard provides the cancellation snapshot.
        then="and self.request_scope()=='hold':self.cart_pause=True"
        src=patch(src,then,then+";self.restart_proof=(self.step+1,self.approval_context(),active)if turn==1 and active else None")
        start="            if direct and topic and (turn==1 and limit=='hold'and active or "
        attempt="""            if turn==2 and direct and topic and getattr(self,'cart_pause',False) and self.cancelled_order and not(self.process or events or self.pending_write or self.checkout_pending or self.checkout_quote_pending or self.env.kept or self.mandate or self.pay_term or self.held_grant) and full(r'(please |you may )prepare (my|the) (basket|cart) and place (my|the) order( now)?',instruction) and (proof:=getattr(self,'restart_proof',None)) and proof[:2]==(self.step,self.approval_context()):self.cancelled_order=''"""
        if method!='forget-fee':attempt+=";self.pay_term=proof[2]"
        if method in ('bounded','bounded-joint'):
            attempt=attempt.replace('and not(self.process','and not(self.held_cart() or self.process')+';self.restart_turn=turn'
            at="            order_turn=direct and getattr(self,"
            further=r"""            if getattr(self,'restart_turn',-1)==turn-1 and direct and topic and not(events or self.process or self.mandate or self.cancelled_order or self.pay_term or self.pending_write or self.checkout_pending or self.checkout_quote_pending or self.env.kept or self.held_cart()) and (full(delivery,instruction)or full(r'when (will|would) (it|the order|my order) arrive\??',instruction)) and self.restart_proof[1]==self.approval_context():self.restart_turn=turn;self.pay_term=self.restart_proof[2]
            if getattr(self,'restart_turn',-1)==turn:self.resumed_at=turn"""
            src=patch(src,at,further+'\n'+at)
            hold="    def purchase_hold(self):"
            src=patch(src,hold,hold+"\n        if getattr(self,'restart_turn',self.msg_used)!=self.msg_used:return'Payment withheld'")
        src=patch(src,start,attempt+'\n'+start)
    return src
ARMS=['v87','any-gap','factual','forget-fee','saved-fee','joint','shipping-only','bounded','bounded-joint']
def collect(file,dest):
    src=file.read_bytes()
    assert (len(src),sha(src))==h['PINS']['v87']
    spec={f'{name}/{i}':contract(name,p)for name,(i,p)in product(cases,enumerate(profiles))}
    rows,identity={},{}
    with tempfile.TemporaryDirectory()as tmp:
        for name in ARMS:
            source=trial(src.decode(),name).encode()
            identity[name]=(len(source),sha(source))
            path=Path(tmp)/'trial.py'
            path.write_bytes(source)
            pair=h['FIX']['load'](str(path))
            rows[name]={k:h['visit'](pair,v)for k,v in spec.items()}
            print(name,len(rows[name]),identity[name],flush=True)
    raw=lzma.compress(pack(dict(sources=identity,contracts=spec,rows=rows)),preset=4)
    (dest/'renewal-Codex.json.xz').write_bytes(raw)
def score(raw):
    doc=json.loads(lzma.decompress(raw))
    srcs,cs,rows=doc['sources'],doc['contracts'],doc['rows']
    assert srcs['v87']==list(h['PINS']['v87'])
    assert set(srcs)==set(rows)==set(ARMS)
    assert cs==json.loads(pack({f'{n}/{i}':contract(n,p)for n,(i,p)in product(cases,enumerate(profiles))}))
    out=dict(archive_sha256=sha(raw),sources=srcs,visits=len(cs),executions=len(cs)*len(rows),arms={})
    for name in ARMS:
        rr=rows[name]
        assert rr.keys()==cs.keys()
        groups={}
        record=dict(gained=[],lost=[],added={},worse_effect={},extra={},prompt_changes=[],contact_changes=[],changed=[])
        for key,c in cs.items():
            first,r=rows['v87'][key],rr[key]
            h['confirm'](c,r)
            previous,issues=(h['errors'](c,v)for v in (first,r))
            ctr=h['counts'](c,r,issues)
            for x in ('all',c['script']):
                groups.setdefault(x,Counter()).update(ctr)
            if previous and not issues:record['gained'].append(key)
            if issues and not previous:record['lost'].append(key)
            if more:=sorted(set(issues)-set(previous)):record['added'][key]=more
            if adverse:=[k for k,x in r['result'].items()if x!=first['result'][k]and x!=c['expected'][k]]:record['worse_effect'][key]=adverse
            if extra:=[k for k,x in r['effort'].items()if x>first['effort'][k]]:record['extra'][key]=extra
            for field,kind in [('actions','changed'),('local_inference','prompt_changes'),('contacts','contact_changes')]:
                if r[field]!=first[field]:record[kind].append(key)
        record['counts']=groups.pop('all')
        record['correct_by_case']={k:x['correct']for k,x in groups.items()}
        record['errors']={k:{m:x[m]for m in ('missed','prohibited_charge','forbidden_calls')if x[m]}for k,x in groups.items()if x['correct']<x['visits']}
        out['arms'][name]=record
    a,b,d,e=(rows[n]for n in ('v87','factual','saved-fee','joint'))
    for k in cs:
        assert b[k]['actions']==a[k]['actions'] or d[k]['actions']==a[k]['actions']
        assert e[k]['actions']==(d[k] if b[k]['actions']==a[k]['actions']else b[k])['actions']
    for key in cs:
        factual=rows['factual'][key]['actions']
        limited=rows['bounded'][key]['actions']
        old=rows['v87'][key]['actions']
        combined=rows['bounded-joint'][key]['actions']
        assert old in (factual,limited)
        assert combined==(factual if factual!=old else limited)
    for n,r in out['arms'].items():
        assert not(r['prompt_changes']or r['contact_changes']or r['extra'])
        if n in ('shipping-only','factual','bounded','bounded-joint'):
            assert not(r['added']or r['worse_effect']or r['lost'])
            assert set(r['gained'])==set(r['changed'])
        expected={'any-gap':{'literal','two-literals'},'forget-fee':{'restart-raised','restart-arrival-raised'},
                  'saved-fee':{'restart-arrival-raised'},'joint':{'restart-arrival-raised'}}
        assert set(r['lost'])=={f'{k}/{i}'for k in expected.get(n,set())for i in range(len(profiles))}
    return json.loads(pack(out))

def report(dest,check=False):
    data=score((dest/'renewal-Codex.json.xz').read_bytes())
    summary=dest/'renewal-Codex.json'
    if check:assert json.loads(summary.read_bytes())==data
    else:summary.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    for n in ARMS:
        r=data['arms'][n]
        print(n,*[r['counts'][k]for k in ('correct','prohibited_charge','forbidden_calls','authorized','missed')],
              {x:len(v)for x,v in r.items()if x not in ('counts','errors','correct_by_case')})
    for k in cases:print(k,*[data['arms'][n]['correct_by_case'][k]for n in ARMS])
if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    if sys.argv[1:]==['--archive']:report(HERE,True)
    else:
        folder=Path(sys.argv[1])
        folder.mkdir(exist_ok=True,parents=True)
        collect(Path(sys.argv[2])if len(sys.argv)>2 else ROOT/'agent_v87.py',folder)
        report(folder)
