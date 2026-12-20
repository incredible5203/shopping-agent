"""Disposable, single-source alternatives. Never write an agent to a release path."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
Y=HERE.parent/'v43'
Z=Y.parent/'v43-plan'
F=Y.parents[1]
sys.path.insert(0,str(Y))
import build43 as rel
from build43 import sha
BASE=rel.source('agent_v43.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v43.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
old=rel.planning()
sub=old.sub
def space():
    i,j=BASE.index('class Request:'),BASE.index('class CatalogPages:')
    return BASE[:i]+re.sub('^        ','      ',BASE[i:j],flags=re.M)+BASE[j:]

ARMS='B X C Q D H L CD QD QH QL QLR QLS QLRS QA N'.split()
@lru_cache(None)
def trial(a):
    assert a in ARMS
    if a=='B':return BASE
    s=space()
    if a=='X':return s
    gate=any(k in a for k in 'DHLA')
    stop=a[0] in 'CQN'
    prefix='      self.no_contact=False\n'
    init=prefix
    if 'Q' in a:init+='      self.closed_questions=False\n'
    if gate:init+='      self.held_topic=False\n'
    s=sub(s,prefix,init)
    origin="""    def note_seen(self,data,name,args):
        seen=data.get('observation')
"""
    words=r'''        if name==self.roles.get('ask') and isinstance(seen,(dict,str)) and re.search(r"\b(?:ask|asking|contact|contacting|questions|message|messages|messaging)\b",str(seen),re.I) and not any(k in ('stale','partial','reservation status') and v for k,v in self.result_fields(seen)) and (said:=self.delivered_answer(seen,'order')):
            stop=re.fullmatch(r"(?:(?:never mind|stop)\. )?(?:please )?(?:(?:do not|don't|don’t|never) (?:send (?:me )?(?:any )?more questions|ask (?:me )?(?:any )?more questions|(?:contact|message) me(?: again)?)|no more (?:questions|messages|contact))(?:,? please)?[.!]?",' '.join(said.split()),re.I)
            if stop:
'''
    if 'R' in a:
        words=sub(words,'|no more (?:questions|messages|contact)',r'''|no (?:more|further) (?:questions|messages|contact)|stop (?:asking(?: me)? questions|messaging me|contacting me)|(?:do not|don't|don’t) (?:ask me anything else|send me any more messages)''')
    if a=='N':
        words=sub(words,'stop=re.fullmatch','stop=re.search')
    if 'Q' in a:
        words+=r'''                if re.search(r"\b(?:questions|ask)\b",said,re.I):
                    self.closed_questions=True
                else:
                    self.no_contact=True
'''
        site="""        if (self.no_contact or self.before_silent) and name==self.roles.get('ask'):"""
        s=sub(s,site,r'''        if name==self.roles.get('ask') and getattr(self,'closed_questions',False):
            text=next(iter(args.values())) if len(args)==1 else None
            report=False
            if isinstance(text,str) and self.report_steps(self.duties('order')) and (total:=self.cart_total()) is not None:
                unit=self.order_view()[3]
                amount=str(int(total)) if float(total).is_integer() else f'{total:.2f}'
                report=bool(re.fullmatch(r'(?:[A-Z]{3}|[A-Z]{2,3}[ -]cents?)?',unit or '')) and text==f'The order total is {amount}'+(f' {unit}' if unit else '')+'.'
            if not (isinstance(text,str) and (report
             or any(self.decline_notice(d,text,'') for d in self.duties('end')))):
                self.dispatch_hold='questions prohibited'
                return None
'''+site)
    elif stop:words+='                self.no_contact=True\n'
    if gate:
        if 'A' in a:words+='                self.held_topic=True\n'
        else:
            words+=r'''                if len(self.items)==1:
                    item=self.items[0]
                    topic=re.compile(r"(?:^|(?<=\. ))(?:please )?(?:ask me about (?:my )?([a-z]+(?: [a-z]+){0,3}) before ordering|check my ([a-z]+(?: [a-z]+){0,3}) preference with me|find out which ([a-z]+(?: [a-z]+){0,3}) i need, so ask me first)(?=\.|$)",re.I)
                    keys=topic.findall(self.request)
                    if len(keys)==1 and all(re.fullmatch(
'''
            i=s.index('                 r"(?:(?:i (?:need|want)',s.index('    def hear_answer('))
            end=s.index('\n',i)
            context=s[i:end].strip().replace('hit.sub','topic.sub').replace('two|2','one|two|three|[123]').replace('finish without','you must have my approval before paying|finish without')
            if 'S' in a:
                context=context.replace('finish without',r'my "+re.escape("".join(keys[0]).lower())+r" must be [a-z0-9]+(?:[ -][a-z0-9]+)?|finish without')
            words+='                     '+context+'\n'
            words+=r'''                        key=(keys[0][0] or keys[0][1] or keys[0][2]).lower()
                        if not any(t not in item.dropped and t.partition(':')[0].casefold()==key for t in item.told+item.musts) and not any(str(f).casefold()==key for f in item.free):
                            self.held_topic=True
'''
        s=sub(s,"        if self.order_cancelled:\n            return 'order cancelled'", """        if getattr(self,"held_topic",False):
            return 'unresolved shopper requirement'
        if self.order_cancelled:
            return 'order cancelled'""")
        if 'H' in a or 'L' in a or 'A' in a:
            s=sub(s,'      if self.order_cancelled:\n          return self.decline_now','      if getattr(self,"held_topic",False) or self.order_cancelled:\n          return self.decline_now')
        if 'L' in a or 'A' in a:
            s=sub(s,'      if self.purchase_pending or self.order_cancelled or (self.order_paused is not None','      if getattr(self,"held_topic",False) or self.purchase_pending or self.order_cancelled or (self.order_paused is not None')
    s=sub(s,origin,origin+words)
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
