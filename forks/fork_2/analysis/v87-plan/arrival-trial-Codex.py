"""Generate disposable payment-hold trials against frozen or compacted v86."""
ANCHOR="            if self.cart_lines:\n                self.note_exclusions(words)"
ETA=r'when (will|would) (it|the order|my order) arrive\??'
def variant(s,arm):
    if arm=='base':return s
    assert s.count(ANCHOR)==1
    who='direct '
    if arm in ('named','joint','loose','stale'):
        who="(direct or any(answer=={'reply':words,k:v}for k in actors for v in('user','customer','buyer')))"
    term="(active if limit=='hold'else active or self.delivery_term)"
    if arm in ('carry','stale'):term="active or getattr(self,'delivery_term',None)"
    rx=ETA
    if arm in ('wait','joint','loose','stale'):rx+='|please wait'
    if arm=='loose':rx='('+rx+').*'
    branch=("            if topic and asking and not(self.process or events)and(limit=='hold'or getattr(self,'delivery_turn',-1)==turn-1)and full(r'"+rx+"',instruction)and "+who+"and self.request_scope()=='hold':self.delivery_turn,self.delivery_term=turn,"+term+"\n")
    return s.replace(ANCHOR,branch+ANCHOR)
def patch(source):
    return variant(source,'joint')
