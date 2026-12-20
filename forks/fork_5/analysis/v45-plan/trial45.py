"""Alternative responses to a new approval condition, cancellation or stop. No deployment."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
C=HERE.parent/'v44'
X=C.parent/'v44-plan'
F=C.parents[1]
sys.path.insert(0,str(C))
import build44 as rel
from build44 import sha
BASE=rel.source('agent_v44.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v44.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
old=rel.planning()
sub=old.sub
def space():
    i,j=BASE.index('class SearchStore:'),BASE.index('class SearchOpening:')
    return BASE[:i]+re.sub('^        ','      ',BASE[i:j],flags=re.M)+BASE[j:]

ARMS='B X H A AG AS AGS C T AC AGSC AGSCT AGSCR AGSCRT W AGV AGSCRTV AN AGSCRTVN'.split()
@lru_cache(None)
def trial(a):
    assert a in ARMS
    if a=='B':return BASE
    s=space()
    if a=='X':return s
    added=r'''            phrase=' '.join(said.split())
'''
    extra=''
    if 'A' in a or a in ('H','W'):
        extra+='|permission|consent|approval|approve|before'
        signature='    def explicit_duties(self):'
        s=sub(s,signature,'    def explicit_duties(self,update=None):')
        point="      forbidden='(?:please )?(?:no contact|"
        more=r'''      if update is not None:
          return bool(re.fullmatch(required+'[.!]?',update,re.I))
'''
        if 'R' in a:
            more=sub(more,"required+'[.!]?'",r"""'(?:'+required+'|(?:please )?(?:(?:get|obtain|request) '+grant+' before (?:paying|ordering|checkout|buying)|i (?:need|have) to approve (?:the|this) (?:purchase|order|cart) before you '+action+'|ask me before (?:paying|ordering|checkout|buying)))[.!]?'""")
        if a=='W':
            more=more.replace('re.fullmatch','re.search')
        s=sub(s,point,more+point)
        added+=r'''            condition=self.explicit_duties(phrase)
            if condition:
'''
        if a=='H':added+='                self.held_topic=True\n'
        else:
            added+=r'''                if not self.approval_due():
                    self.process.append(dict(when='order',step='Obtain my explicit approval before paying.',messages=1,reply=True))
                self.keep_messages()
'''
            if 'G' in a:
                added+='                self.approval_turn=self.step\n'
                s=sub(s,'      self.held_topic=False','      self.held_topic=False\n      self.approval_turn=None')
                s=sub(s,"[i.qty for i in self.items],self.needs_now()])","[i.qty for i in self.items],self.needs_now()]+([self.approval_turn] if getattr(self,'approval_turn',None) is not None else []))")
                at='                  ok=asking and self.affirmative(words) and self.quote_matches(text,total)'
                s=sub(s,at,at+r'''
                  if getattr(self,'approval_turn',None) is not None:
                      unit=self.order_view()[3]
                      ok=ok and self.step>self.approval_turn and self.quote_matches(text,True) and bool(
                       re.fullmatch('[A-Z]{3}',unit or '') and re.fullmatch(
                       r'The total is [0-9]+(?:[.][0-9]+)? '+unit+r'[.] Do you approve this order[?]',text)
                       and not any(k in ('stale','partial','reservation status') and v for k,v in self.result_fields(seen)) and re.fullmatch(
                       r"(?:yes[,!]? )?i (?:approve|authorize|authorise) (?:the|this) (?:order|purchase|basket|cart)[.!]?",' '.join(words.split()),re.I))''')
                at="            return 'order duties unresolved'"
                s=sub(s,at,at+'''
        if getattr(self,'approval_turn',None) is not None and not any(
         key==('order',self.order_signature(view)) and any(self.approval_step(d) and d['step'] in lines for d in self.duties('order'))
         for key,lines in self.receipts.values()):
            return 'approval not confirmed'
'''.rstrip())
    if 'V' in a:
        assert 'G' in a
        s=sub(s,'([self.approval_turn] if getattr', '([self.approval_turn,[[i,self.rows.get(i)] for i in sorted(bag)]] if getattr')
        s=sub(s,"for key,lines in self.receipts.values()):","for n,(key,lines) in self.receipts.items() if 1<=n<=len(self.done_steps) and self.done_steps[n-1]==self.step):")
        s=sub(s,"and not any(k in ('stale','partial','reservation status') and v for k,v in self.result_fields(seen)) and re.fullmatch(",
         "and float(text.split()[3])==self.order_view()[2] and not any(k in ('stale','partial','reservation status') and v for k,v in self.result_fields(seen)) and re.fullmatch(")
    if 'N' in a:
        extra='|before|without|after'
        added=sub(added,'condition=self.explicit_duties(phrase)',r'condition=re.search(r"\b(?:before|without|after)\b",phrase,re.I) and self.explicit_duties(phrase)')
    if 'C' in a or a=='W':
        extra+='|cancel|forget'
        cancel=r'''            if re.fullmatch(r"(?:please )?(?:cancel (?:this|the|my) (?:order|purchase)|forget (?:this|the|my) (?:order|purchase))(?:,? please)?[.!]?",phrase,re.I):
                self.order_cancelled=True
                self.closed_questions=True
'''
        if a=='W':cancel=cancel.replace('re.fullmatch','re.search')
        added+=cancel
    if 'T' in a or a=='W':
        extra+='|question'
        q=r'''            if re.fullmatch(r"(?:that is the last question i want to hear|the [a-z]+(?: [a-z]+){0,3} is important[.] no more questions)[.!]?",phrase,re.I):
                phrase='No more questions.'
'''
        if a=='W':q=q.replace('re.fullmatch','re.search')
        added+=q
    s=sub(s,'|messages|messaging)\\b",str(seen)','|messages|messaging'+extra+')\\b",str(seen)')
    s=sub(s,'            stop=re.fullmatch(',added+'            stop=re.fullmatch(')
    s=sub(s,"please)?[.!]?\",' '.join(said.split()),re.I)","please)?[.!]?\",phrase,re.I)")
    s=sub(s,'r"\\b(?:questions|ask)\\b",said,re.I','r"\\b(?:questions|ask)\\b",phrase,re.I')
    if 'S' in a:
        i=s.index('                if len(self.items)==1:',s.index('            if stop:',s.index('    def note_seen(')))
        j=s.index('        if isinstance(seen,dict) and name in',i)
        s=s[:i]+'            if stop or condition and self.msg_used+2>=self.msg_limit:\n'+s[i:j]+s[j:]
    return s
def check():

    from core38 import bytecode
    layout=trial('X')
    assert ast.dump(ast.parse(BASE))==ast.dump(ast.parse(layout))
    n=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (BASE,layout)))
    results={}
    for arm in ARMS:
        s=trial(arm)
        compile(s,'<agent>','exec',dont_inherit=True)
        results[arm]=dict(bytes=len(s.encode()),sha256=sha(s.encode()))
        assert results[arm]['bytes']+89<900000,(arm,results[arm])
    return dict(units=n,arms=results)
def setup(directory):
    turns,reader,store=old.setup(directory)
    store.trial=trial
    return turns,reader,store

def read(name):return json.loads((HERE/name).read_bytes())
def rows(name):
    with (HERE/name).open() as f:return list(csv.DictReader(f))
def packed(name):return json.loads(lzma.decompress((HERE/name).read_bytes()))
def write(name,d):
    f=HERE/name
    if name.endswith('.xz'):f.write_bytes(lzma.compress(json.dumps(d,sort_keys=True).encode()))
    elif name.endswith('.json'):f.write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
    else:f.write_text(d)
def table(rs):
    f=io.StringIO()
    out=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n')
    out.writeheader()
    out.writerows(rs)
    return f.getvalue()
if __name__=='__main__':
    d=check()
    print(d)
    if '--record' in sys.argv:write('sizes.json',d)
    assert read('sizes.json')==d
