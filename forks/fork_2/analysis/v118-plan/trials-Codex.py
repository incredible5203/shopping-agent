"""Assemble offline trials from the checked v117 source with reversible literal extraction."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v117-build'
I=runpy.run_path(str(B/'implement-Codex.py'))
F,sha=I['F'],I['sha']
one=runpy.run_path(str(J.parent/'v114-plan/trials-Codex.py'))['one']
freeze='38efd5afb73468a6893d1497b44d9e7042a6e7bf'
shared={'CHEAP':'cheapest','REPLY':'reply','BODY':'content','NO_ARGS':'refuse_args','CENTS':'US CENTS','MSGS':'messages'}
def compact(s):
    f=runpy.run_path(str(J.parent/'v116-plan/trials-Codex.py'))['compact']
    f.__globals__['shared']=shared
    return f(s)
def trial(s,features):
    # A single requested item with one simple attribute must not erase the later action restrictions.
    if 'scope'in features:
        a="elif _f('(buy|order|find( the prices? of)?|browse for|show me) '+goods,s):"
        s=one(s,a,a[:-1]+r"or not revised and _n(self.items)==1 and _f('(buy|order) '+goods+r' with [a-z]+: [\w-]+',s):")
    if 'opening'in features:
        a="if not _f(ORDER_HEAD+goods,head):return False"
        s=one(s,a,r"if not _f(ORDER_HEAD+goods,head)and not(_n(self.items)==1 and _f(ORDER_HEAD+goods+r' with [a-z]+: [\w-]+',head)):return False")
    if 'attr'in features or 'cut'in features:
        a=r"liters?)))\.?',self.request.strip(),_i)"
        t="self.request.strip().split('. ')[0]"if 'cut'in features else r"_u(r'\. (?:wait for my (?:approval|consent|permission)|(?:leave my (?:cart|basket) alone\. )?do not pay)\.?$','',self.request.strip(),flags=_i)"
        s=one(s,a,a.replace('self.request.strip()',t))
    if 'report'in features:
        s=one(s,r'(?:my|our|the|an?) [\w -]+ (?:(?:told|asked|advised|wants?)',
                r'(?:(?:my|our|the|an?) [\w -]+|(?!(?:i|we|you|please) )[a-z-]+) (?:(?:told|asked|advised|wants?)')
        s=one(s,r'(?:\. (?:i do not (?:approve|authorize payment)|only if',
                r'(?:(?:\. |, (?:but )?)(?:i (?:decline|object|disagree)|i do not (?:approve|authorize payment)|only if')
    if 'pause'in features:
        a="(?:thanks|thank you)(?: for checking)?',msg)"
        s=one(s,a,r"(?:many )?(?:thanks|thank you)(?: for checking| a lot)?|can (?:it|the order) arrive on [a-z]+\?',msg)")
    if 'uncertain'in features:
        a="and fm(reported,msg):self.pay_term=lim;self.delivery_turn=tn"
        s=one(s,a,r"and (fm(reported,msg)or fm(r'i (?:am (?:still )?deciding|decline|object|disagree|need (?:a moment|time) to think)|not yet',msg)):self.pay_term=lim;self.delivery_turn=tn")
    if 'default'in features:
        a="and fm(reported,msg):self.pay_term=lim;self.delivery_turn=tn"
        s=one(s,a,"and not pay:self.pay_term=lim;self.delivery_turn=tn")
    if 'stop'in features:
        a="r'(?:please )?(?:cancel|call off|abort) (?:my |the |this )?(?:order|purchase|checkout)'"
        s=one(s,a,a.replace('abort)','abort|stop)'))
    if 'write'in features:
        a="if eligible and self.cancelled_order and fm(cx,msg)and not msg.endswith('checkout')"
        s=one(s,a,"if eligible and self.cancelled_order and (fm(cx,msg)or fm(r'(?:please )?stop (?:my |the |this )?(?:order|purchase)',msg))and not msg.endswith('checkout')")
    if 'gap'in features:
        a="recent=_ga(self,'grant_note',(-1,))[0]==tn-1"
        s=one(s,a,a+r" or _ga(self,'grant_note',(-1,))[0]==tn-2 and tn>2 and pr and fm(er,pr[-1].strip(),_i)")
    if 'literal'in features:
        a="if marked and (_ga(self,'grant_note',None)==(tn-1,self.cart_at)or"
        s=one(s,a,"if (marked or eligible and _ga(self,'grant_note',None))and (_ga(self,'grant_note',None)or")
    return s
variants={'attr':'attr','cut':'cut','scope':'scope','opening':'opening','procedure':'scope opening',
          'goods':'scope opening attr','report':'report','pause':'pause','uncertain':'uncertain','default':'default',
          'stop':'stop','write':'write','gap':'gap','literal':'literal','reply':'report pause uncertain write',
          'joint':'scope opening attr report pause uncertain write','restrict':'scope opening report pause uncertain write',
          'simple':'scope report pause uncertain write','safe':'scope opening attr report pause uncertain',
          'narrow':'scope attr report pause uncertain','words':'report pause uncertain','scoped':'scope attr'}
def sources():
    path=F/'agent_v117.py'
    s=path.read_text()
    assert sha(s.encode())==I['PIN']and path.read_bytes()==I['git']('show',freeze+':'+str(path))
    yield 'base',s
    yield 'base110',(F/'agent_v110.py').read_text()
    c=compact(s)
    yield 'compact',c
    for name,features in variants.items():yield name,trial(c,features.split())
def main(q,choice=None):
    records={}
    (q/'arms').mkdir(exist_ok=True,parents=True)
    programs=dict(sources())
    if choice:programs['selected']=programs[choice]
    for name,s in programs.items():
        b=s.encode()
        compile(s,'agent.py','exec')
        (q/f'arms/{name}.py').write_bytes(b)
        records[name]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        print(name,len(b),flush=True)
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]),*sys.argv[2:])
