"""Generate disposable v88 continuity trials. The selected branch reads the previous turn only."""
import sys
from pathlib import Path
from hashlib import sha256
PIN='c0a0f8989db45b16b2c41e10cc4dc7a1fb60cabb9ba41bc1a2ba1bd4e442b927'
def once(s,part,new):
    assert s.count(part)==1,part
    return s.replace(part,new)
def variant(s,arm):
    if arm=='base':return s
    if arm=='corrected':return corrected(s)
    if arm=='anchored':return anchored(s)
    if arm=='isolated':return isolated(s)
    previous="getattr(self,'delivery_turn',-1)==turn-1"
    before="and(limit=='hold'or "+previous+")and full(r'when (will|would)"
    tail="|please wait',instruction)and (direct or any("
    term="(active if limit=='hold'else active or self.delivery_term)"
    if arm=='stale':return once(s,term,"active or getattr(self,'delivery_term',None)")
    assert arm in ('bridge','onlywait','onlyveto','wide','carry')
    assert 'bridge'not in s
    s=once(s,before,"and((bridge:="+previous+")or limit=='hold')and(full(r'when (will|would)")
    renewed="instruction=='wait'or full(no_charge,instruction)"
    if arm=='onlywait':renewed="instruction=='wait'"
    elif arm=='onlyveto':renewed='full(no_charge,instruction)'
    elif arm=='wide':renewed="instruction.startswith(('wait','do not pay'))"
    s=once(s,tail,"|please wait',instruction)or bridge and("+renewed+"))and (direct or any(")
    if arm!='carry':s=once(s,term,"active or(self.delivery_term if bridge else None)")
    return s
def patch(s):
    return variant(s,'bridge')
def corrected(s):
    assert 'self.eta='not in s and 'self.eta=='not in s
    assert 'adj'not in s[s.index('    def note_reply('):s.index('    def take_heard(')]
    s=once(s,"-1)==turn-1)and full(r'when (will|would)", "-1)==turn-1)and((adj:=getattr(self,'eta',-1)==turn-1)and(instruction=='wait'or full(no_charge,instruction))or full(r'when (will|would)")
    s=once(s,"|please wait',instruction)and (direct or any(","|please wait',instruction))and (direct or any(")
    return once(s,"self.delivery_turn,self.delivery_term=turn,(active if limit=='hold'else active or self.delivery_term)",
          "self.delivery_turn=self.eta=turn;self.delivery_term=active if limit=='hold'and not adj else active or self.delivery_term")
def anchored(s):
    return once(corrected(s),"self.delivery_turn=self.eta=turn;","self.delivery_turn=turn;self.eta=turn if active or adj else -1;")
def isolated(s):
    segment=s[s.index('    def note_reply('):s.index('    def take_heard(')]
    assert 'self.eta'not in s and all(token not in segment for token in ('adj','prior_eta','arrival','moving'))
    s=once(s,'        self.msg_used+=1\n        turn,events,answer,actors=',"        adj=getattr(self,'eta',{}).get(self.msg_used)\n        self.msg_used+=1\n        turn,events,answer,actors=")
    s=once(s,"and(limit=='hold'or getattr(self,'delivery_turn',-1)==turn-1)and full(r'when (will|would)",
             "and((moving:=limit=='hold'or getattr(self,'delivery_turn',-1)==turn-1)or adj)and((arrival:=full(r'when (will|would)")
    s=once(s,"|please wait',instruction)and (direct or any(","|please wait',instruction))or adj and(instruction=='wait'or full(no_charge,instruction)))and (direct or any(")
    s=once(s,":self.delivery_turn,self.delivery_term=turn,(active if limit=='hold'else active or self.delivery_term)",":\n                if active or adj:self.eta={turn:active or adj}\n                if moving and arrival:self.delivery_turn,self.delivery_term=turn,(active if limit=='hold'else active or self.delivery_term)")
    s=once(s,"        if getattr(self,'delivery_turn',-1)==turn-1:\n            if not self.reply_failed:known=", "        if (prior_eta:=getattr(self,'delivery_turn',-1)==turn-1)or adj:\n            if not self.reply_failed:known=")
    s=once(s,",instruction)):self.delivery_turn=turn\n            elif known",",instruction)):\n                if prior_eta:self.delivery_turn=turn\n                if adj and(self.reply_failed or known):self.eta={turn:adj}\n            elif known")
    s=once(s,":self.pay_term=self.delivery_term\n            elif known",":self.pay_term=adj or self.delivery_term\n            elif known")
    return once(s,"self.pay_term=min(self.delivery_term or cap,cap,","self.pay_term=min(adj or self.delivery_term or cap,cap,")
if __name__=='__main__':
    source=Path(sys.argv[1]).read_text()
    assert sha256(source.encode()).hexdigest()==PIN
    for name in ('base','bridge','onlywait','onlyveto','stale','wide','carry','corrected','anchored','isolated'):
        data=variant(source,name).encode()
        compile(data,name,'exec')
        print(name,len(data),sha256(data).hexdigest())
