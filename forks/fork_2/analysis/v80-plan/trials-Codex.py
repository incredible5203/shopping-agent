"""Generate disposable successors. The installed control stays byte-identical to frozen v79."""
from pathlib import Path
from itertools import combinations
from functools import lru_cache
import sys,tokenize,io,runpy,json
J=Path(__file__).parent
A=J.parent
F=A.parent
L=runpy.run_path(str(A/'v77-plan/trials-Codex.py'))
one,H=L['one'],L['H']
base=(F/'agent_v79.py').read_text()
pin='efa71a6e4a74f024d9eed983ea480ab9bba27464f82102ea9ae2f5d6236cc825'
assert H(base)==pin
flags='ftnvp'
variants=[''.join(x)for n in range(1,len(flags)+1)for x in combinations(flags,n)]
arms=['v79','layout']+variants+['always','replace']
@lru_cache(None)
def layout(s):
    # Only a single blank next to a delimiter or after a complete string token.
    stream=list(tokenize.generate_tokens(io.StringIO(s).readline))
    gaps={}
    for l,r in zip(stream,stream[1:]):
        if l.end[0]!=r.start[0]or r.start[1]!=l.end[1]+1:continue
        if not (l.type==tokenize.OP and r.type==tokenize.NAME or l.type==tokenize.NAME and r.type==tokenize.OP
                or l.type in (tokenize.STRING,tokenize.FSTRING_END)and r.type==tokenize.NAME):continue
        n,i=l.end
        assert l.line[i:i+1]==' ' or r.line[i:i+1]==' '
        gaps.setdefault(n,[]).append(i)
    lines=s.splitlines(True)
    for n,positions in gaps.items():
        line=lines[n-1]
        for j in reversed(positions):
            assert line[j]==' '
            line=line[:j]+line[j+1:]
        lines[n-1]=line
    return ''.join(lines)
def proof():
    e=dict(L['proof'].__globals__,base=base,layout=layout)
    import types
    return types.FunctionType(L['proof'].__code__,e)()
def build(arm):
    if arm=='v79':return base
    if arm in ('v73','v78'):return (F/f'agent_{arm}.py').read_text()
    s=layout(base)
    if arm=='layout':return s
    assert arm in arms
    use=arm if arm in variants else flags
    if 'f'in use:
        s=one(s,'|how many days does (shipping|delivery|postage) take)',r'|how many days does (shipping|delivery|postage) take|what is (the )?(shipping|delivery|postage) (fee|cost))')
    if 't'in use:
        s=one(s,'(card|tag|parcel|label|box)',r'(card|tag|parcel|label|box)|the (text|wording) on the (card|tag|sign) should read "[^"]{1,160}"')
    received="direct or answer in({'data':{'reply':words}},{'reply':{'reply':words}})"
    if 'n'in use:
        assert s.count(received)==3
        s=s.replace('('+received+')','(received)')
        s=one(s,'            past=self.shopper_words\n','            past,received=self.shopper_words,'+received+'\n')
    key="if self.reply_failed or direct and topic and(literal or re.fullmatch(delivery,instruction)):self.delivery_turn=self.msg_used"
    guard=key.replace('direct and topic','received and topic')if 'n'in use else key
    if 'v'in use:
        veto=r"i will pay myself|yes,? but do not pay yet|(?:send it to [\w-]+ instead\. )?wait for my (approval|permission)"
        guard=guard.replace('instruction)):',"instruction)or direct and re.fullmatch(r'"+veto+"',instruction)):")
    if arm=='always':guard="if True:self.delivery_turn=self.msg_used"
    s=one(s,key,guard)
    if 'p'in use:
        prior="            elif direct and topic and not self.pay_term and instruction in('go ahead','i approve','please pay now','you may pay now'):self.pay_term=self.delivery_term"
        rule="r'yes,? if the total is (under|less than|at most|up to) ([0-9]{1,9}) us cents'"
        s=one(s,"re.fullmatch("+rule+",instruction)","re.fullmatch(yes_cap,instruction)")
        s=one(s,'            limit=self.mandate\n            literal=','            limit,yes_cap=self.mandate,'+rule+'\n            literal=')
        new="""            elif direct and topic and not self.pay_term and(m:=re.fullmatch(yes_cap,instruction)):
                cap=int(m[2]),m[1]in('under','less than')
                self.pay_term=min(self.delivery_term or cap,cap,key=lambda z:(z[0],not z[1]))"""
        if arm=='replace':new=new[:new.index('=min(')]+'=cap'
        s=one(s,prior,prior+'\n'+new)
    return s
if __name__=='__main__':
    q=Path(sys.argv[1])
    (q/'arms').mkdir(parents=True,exist_ok=True)
    data=dict(control=pin,trials={})
    for arm in ['v73','v78']+arms:
        s=build(arm)
        raw=s.encode()
        print(arm,len(raw),H(s),flush=True)
        assert len(raw)<900000
        if arm in ('v79','layout',flags):compile(raw,'agent.py','exec')
        (q/'arms'/(arm+'.py')).write_bytes(raw)
        data['trials'][arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=H(s))
    (q/'sources.json').write_text(json.dumps(data,sort_keys=True))
    (q/'layout.json').write_text(json.dumps(proof(),sort_keys=True))
