"""Generate disposable programs from the frozen source, with an independently reversible local binding."""
from pathlib import Path
from itertools import combinations
from functools import lru_cache
from hashlib import sha256
import ast,sys,json
J=Path(__file__).parent
A=J.parent
F=A.parent
H=lambda s:sha256(s.encode()).hexdigest()
pin='7628e9763fd3389ec495c692073c552db9cbc91fee3fa50aa24188f0ff381541'
base=(F/'agent_v80.py').read_text()
assert H(base)==pin
flags='bsqwch'
variants=[''.join(x)for n in range(1,len(flags)+1)for x in combinations(flags,n)]
# The original historical matrix owns the short name c.
variants[variants.index('c')]='quoted_cancel'
arms=['v80','local']+variants+['block','loose']
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
@lru_cache(None)
def local(s):
    start=s.index('    def note_reply(')
    stop=s.index('    def take_heard(',start)
    part=s[start:stop]
    assert part.count('re.fullmatch(')==110
    part=one(part.replace('re.fullmatch(','full('),'        self.msg_used+=1\n','        full=re.fullmatch\n        self.msg_used+=1\n')
    return s[:start]+part+s[stop:]
def proof():
    code=local(base)
    tree=ast.parse(code)
    fn,=[n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
    assert ast.dump(fn.body.pop(0))==ast.dump(ast.parse('full=re.fullmatch').body[0])
    calls=[c for c in ast.walk(fn)if isinstance(c,ast.Call)and getattr(c.func,'id',None)=='full']
    assert len(calls)==110
    for c in calls:c.func=ast.parse('re.fullmatch',mode='eval').body
    assert ast.dump(tree)==ast.dump(ast.parse(base))
    return dict(calls=len(calls),saved=len(base.encode())-len(code.encode()),sha256=H(code))
def build(arm):
    if arm in ('v73','v78','v79','v80'):return (F/f'agent_{arm}.py').read_text()
    s=local(base)
    if arm=='local':return s
    assert arm in arms
    use='c'if arm=='quoted_cancel'else arm if arm in variants else flags
    if 'b'in use or 's'in use:
        begin=s.index('        counts={1:',s.index('    def opening_block('))
        stop=s.index('        if not re.fullmatch(',begin)
        helper=s[begin:stop].replace('        goods=','        return ')
        s=one(s,s[begin:stop],'        goods=Runtime.order_pattern(self)\n')
        key='    def opening_block(self,edit):'
        s=one(s,key,'    def order_pattern(self):\n'+helper+key)
        goods="goods=' and '.join(r'(?:one|an?|1) '+re.escape(i.name.lower())for i in self.items)"
        if 'b'in use:
            old=goods+"\n            if goods and all(i.qty==1 and"
            s=one(s,old,"goods=Runtime.order_pattern(self)\n            if goods and all(type(i.qty)is int and i.qty>0 and")
        if 's'in use:
            old=goods+"\n                if not goods or any(i.qty!=1 or"
            s=one(s,old,"goods=Runtime.order_pattern(self)\n                if not goods or any(type(i.qty)is not int or i.qty<1 or")
        if arm=='loose':
            s=one(s,"str(i.qty)+'|'+counts.get(i.qty,'(?!)')","r'[0-9]+|one|two|three|four|five|an?'")
    if 'q'in use:
        old='the (text|wording) on the (card|tag|sign) should read "[^"]{1,160}"'
        s=one(s,old,'(the (text|wording) on the (card|tag|sign) should read|the message on the plaque should say) "[^"]{1,160}"')
        line=next(l for l in s.splitlines()if "elif q and limit in('stop','hold')and full("in l)
        s=one(s,line,line.replace("and full(","and(literal and self.request_scope()or full(",1)[:-1]+'):')
    if 'w'in use:s=one(s,'what (will|does) (shipping|delivery|postage) cost','what (will|does|would) (shipping|delivery|postage) cost')
    if 'c'in use:
        old=r'if re.search(r"\b(?:cancel|call off|stop|abort) '
        s=one(s,old,old.replace('if re','if not literal and re'))
    if 'h'in use:
        old=r'(?:send it to [\w-]+ instead\. )?wait for my (approval|permission)'
        extra=r'|(?:the|my) (?:recipient|supplier|manager|coworker|partner) (?:said|told me) "(?:i approve|go ahead|please pay now)"|maybe\. (?:let me|i need to) check my budget first'
        s=one(s,old,old.replace('[\\w-]+',r'[\w-]+(?: [\w-]+){0,3}')+extra)
    if arm=='block':
        line=next(l for l in s.splitlines()if 'if self.reply_failed or received and topic and'in l)
        s=one(s,line,'            if True:self.delivery_turn=self.msg_used')
    return s
if __name__=='__main__':
    q=Path(sys.argv[1])
    (q/'arms').mkdir(parents=True,exist_ok=True)
    data=dict(control=pin,trials={})
    for arm in ['v73','v78','v79']+arms:
        s=build(arm)
        raw=s.encode()
        print(arm,len(raw),H(s),flush=True)
        assert len(raw)<900000
        if arm in ('v80','local',flags,'loose','block'):compile(raw,'agent.py','exec')
        (q/'arms'/(arm+'.py')).write_bytes(raw)
        data['trials'][arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=H(s))
    (q/'sources.json').write_text(json.dumps(data,sort_keys=True))
    (q/'local.json').write_text(json.dumps(proof(),sort_keys=True))
