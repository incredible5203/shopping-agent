"""Compare question routing and exact evidence on the frozen program. No deployment."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
O=HERE.parent/'v45'
I=O.parent/'v45-plan'
F=O.parents[1]
sys.path.insert(0,str(O))
import build45 as rel
from build45 import sha
BASE=rel.source('agent_v45.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v45.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
old=rel.planning()
sub=old.sub
def space():
    i,j=BASE.index('class SearchOpening:'),BASE.index('class Interview:')
    return BASE[:i]+re.sub('^        ','      ',BASE[i:j],flags=re.M)+BASE[j:]
ARMS='B X R E D RE RED C CR CE CD CRE CRED K CK REDK CREDK P CREDP CREDKP W RJ EJ DJ REDJ CJ CRJ CEJ CDJ CREDJ CREDPJ CREDKPJ WJ CREDPJH CREDPJHA CREDPJHAV CREDPJHAVQ'.split()
@lru_cache(None)
def trial(a):
    assert a in ARMS
    if a=='B':return BASE
    s=space()
    if a=='X':return s
    if 'C' in a:
        pt='        pending_topic=heard.get("crowded")==[1]'
        s=sub(s,pt,pt+r'''
        clash=''
        if (len(batch)==1 and number==len(self.items)==1 and isinstance(heard.get('needs'),list) and len(heard['needs'])==1
         and isinstance(r:=heard['needs'][0],dict) and set(r)=={'item','need'} and type(r['item']) is int and r['item']==1
         and isinstance(r['need'],str) and not any(k!='needs' and (k not in ('free','crowded','drop','budget') or v not in (None,[])) for k,v in heard.items())):
            clash=r['need']''')
        s=sub(s,'_words(labels[1]) and (not any(heard.values()) or heard.get',"_words(labels[1]) and (clash or not any(heard.values()) or heard.get")
        s=sub(s,'and self.msg_used==self.msg_limit==2 and not any(heard.values()))','and self.msg_used==self.msg_limit==2 and (clash or not any(heard.values())))')
        pt='                 and v in values and len({x.lower() for x in values})>=2'
        s=sub(s,pt,'''                 and (not clash or not item.told and not item.musts and not getattr(self,'closed_questions',False)
                  and any(clash==field+': '+x and re.fullmatch(part,x) and x.lower()!=v.lower()
                   and sum(y.lower()==x.lower() for y in values)==1 for x in values))
'''+pt)
        pt="        free=bool(_items(heard.get('free')))"
        s=sub(s,pt,"        if clash:paired=False\n"+pt)
    if 'K' in a:
        pt="      if text and re.search(r'\\b(?:cancel (?:it|this|the|my)"
        s=sub(s,pt,r'''      if text and not (stage=='order' and not asking and re.fullmatch(r"(?:please )?(?:do not|don['’]t) cancel (?:my|this|the) (?:purchase|order)[.!]?",' '.join(words.split()),re.I)) and re.search(r'\b(?:cancel (?:it|this|the|my)''')
    if 'P' in a:
        pt="            phrase=' '.join(said.split())"
        s=sub(s,pt,pt+r'''
            phrase=re.sub(r"^i (?:am unsure|don't know|do not know) about (?:my |the )?[a-z]+(?: [a-z]+){0,3}[.] (?=(?:never|do not) (?:pay|buy|order) without )","",phrase,flags=re.I)
            if re.fullmatch(r"(?:please )?check with me before charging (?:the|my) card[.!]?",phrase,re.I):
                phrase='Ask me before paying.'
''')
    if any(v in a for v in 'RED') or 'W' in a:
        pt='        if len(labels)>1 and not crowded:'
        flags=[]
        if 'R' in a:flags.append("self.split_reply==batch[0][1:] and not re.search(r'\\b(?:first|second|last)\\b',cue,re.I)")
        if 'E' in a:flags.append(r'''re.fullmatch(r"(?:please )?(?:(?:could|would|can) (?:you|we) )?(?:(?:ask|take)(?: me)? (?:those|them|the questions) separately|split (?:them|those) up|(?:ask me a single|one) question per (?:turn|message))(?: for me)?(?:,? please)?[.!?]?",cue,re.I)''')
        if 'D' in a:flags.append(r'''re.fullmatch(r"(?:one (?:thing|question) at a time[.] )?(?:please )?ask me about (?:my |the )?"+re.escape(field)+r" first[.!]?",cue,re.I)''')
        if 'K' in a:flags.append(r'''re.fullmatch(r"(?:please )?(?:do not|don['’]t) cancel (?:my|this|the) (?:purchase|order)[.!]?",cue,re.I)''')
        if 'W' in a:flags.append(r'''re.search(r"\b(?:split|first|time|separately|question)\b",cue,re.I)''')
        s=sub(s,pt,'''        if (paired and not new and not any(heard.get(k) for k in ('needs','free','drop','budget')) and not apart
         and not self.failed_choice and not self.order_cancelled and not self.purchase_pending and not self.process
         and not self.field_questions and not self.no_contact and not self.silent_order and not self.before_silent
         and not self.finished and not self.order_paused and not self.gate_ok and not any(v[1] for v in self.receipts.values())
         and not getattr(self,'closed_questions',False) and not getattr(self,'held_topic',False)
         and not any((self.items[0].free,self.items[0].dropped,self.items[0].told,self.items[0].musts))
         and (number,_words(field)) not in self.done_labels and not self.told_about(1,field)):
            cue=' '.join(batch[0][2].split())
            if ('''+'\n             or '.join(flags)+'''):
                labels=[field,labels[1] if field==labels[0] else labels[0]]
                self.sole_answer=field
                crowded=True
'''+pt)
    if 'J' in a:
        pt='        if ((paired or len(labels)==len(batch)==1 and self.sole_answer'
        cond="paired or clash" if 'C' in a else 'paired'
        s=sub(s,pt,"        separate=("+cond+") and len(self.items)==1 and all(\n"+r"""         isinstance(t,str) and re.fullmatch('[a-z]+(?: [a-z]+){0,3}: [a-z0-9]+(?:[ -][a-z0-9]+)?',t)
         and not set(_words(t).split()).intersection(_words(field).split())
         and re.search(r'(?<![\w-])'+re.escape(t.split(': ')[1])+r'(?![\w-])',self.request,re.I)
         and any((_fact_block(row) or {}).get(t.split(': ')[0])==t.split(': ')[1] for row in self.full.values())
         for t in self.items[0].musts)
"""+pt)
        if 'C' in a:s=sub(s,"not clash or not item.told and not item.musts","not clash or not item.told and separate")
        if any(v in a for v in 'REDW'):s=sub(s,"self.items[0].told,self.items[0].musts))","self.items[0].told)) and separate")
    if 'H' in a:s=sub(s,'not set(_words(t).split()).intersection(_words(field).split())',"not set(_words(t.replace(':',' ')).split()).intersection(_words(field).split())")
    if 'A' in a:s=sub(s,'|split (?:them|those) up|','|')
    if 'V' in a:
        pt='         and (number,_words(field)) not in self.done_labels and not self.told_about(1,field)):'
        s=sub(s,pt,'         and len({val.casefold() for row in self.full.values() if isinstance(val:=(_fact_block(row) or {}).get(field),str) and val.strip()})>=2\n'+pt)
    if 'Q' in a:
        key='        if (paired and not new and not any(heard.get(k)'
        s=sub(s,key,key.replace('paired and','paired and not (pending_topic and field!=labels[0]) and'))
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
