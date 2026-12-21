"""Generate disposable payment candidates on v89. The two independent alternatives read known senders."""
from hashlib import sha256
from pathlib import Path
import sys
PIN='a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e'
anchor="            if self.reply_failed or topic and(not known or full(inscription,instruction)"
gate='            if adj and not self.reply_failed and known and topic'
phrase="instruction=='i waive my checkout limit'"
keep="full(r'my (original|prior|previous) instructions (are unchanged|still apply)',instruction)"
halt='self.delivery_turn,self.delivery_term=turn,None'
renew='self.eta={turn:adj}'
def insert(s,text):
    assert s.count(anchor)==1
    return s.replace(anchor,text+'\n'+anchor)
def patch(s):
    return insert(s,gate+' and '+phrase+':'+halt)
def preserve(s):
    return insert(s,gate+' and '+keep+':'+renew)
def paired(s):
    return insert(s,gate+':\n                if '+phrase+':'+halt+'\n                elif '+keep+':'+renew)
def mandate(s):
    return insert(s,gate+" and not self.mandate and "+phrase+":self.mandate='hold'")
def verified(s):
    return insert(s,"            if adj and not self.reply_failed and topic and "+phrase+"and(known or any(answer=={'reply':words,k:v,'status':'ok'}for k in actors for v in('user','customer','buyer'))):"+halt)
def defer(s):
    term="if adj and(self.reply_failed or known):"
    assert s.count(term)==1
    return s.replace(term,"if adj and(self.reply_failed or known or isinstance(body,dict)and body.get('status')in('held','pending')):")
def suspended(s):
    return defer(patch(s))
def outsider(s):
    term="if adj and(self.reply_failed or known):"
    assert s.count(term)==1
    return s.replace(term,"if adj and(self.reply_failed or known or isinstance(body,dict)and any(k in body and str(body[k]).strip().lower()not in('user','customer','buyer')for k in actors)):")
def guarded(s):
    return outsider(patch(s))
def release(s):
    return insert(s,"            if adj and not self.reply_failed and topic and "+phrase+":"+halt)
def repeat(s):
    mark=gate.replace('if adj and','if(adj or not self.delivery_term and not(self.process or events))and')
    return insert(s,mark+' and '+phrase+':'+halt)
def make(s,arm):
    if arm=='base':return s
    return globals()[arm](s)
if __name__=='__main__':
    source=Path(sys.argv[1]).read_text()
    assert sha256(source.encode()).hexdigest()==PIN
    for arm in sys.argv[2:]:
        t=make(source,arm).encode()
        compile(t,arm,'exec')
        print(arm,len(t),sha256(t).hexdigest())
