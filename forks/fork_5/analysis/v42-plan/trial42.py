"""Build disposable alternatives from the exact v41 control. Never write an agent to the fork."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
L=HERE.parent/'v41'
U=HERE.parent/'v41-plan'
F=HERE.parents[1]
sys.path.insert(0,str(L))
import build41 as rel
from build41 import sha
BASE=rel.source('agent_v41.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v41.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
old=rel.planning()
sub=old.sub
def space():
    s=BASE
    for start,stop in (('class Ending:','class _Pending:'),('class Loom(', 'def agent_main(')):
        i,j=s.index(start),s.index(stop,s.index(start))
        s=s[:i]+re.sub('^        ','      ',s[i:j],flags=re.M)+s[j:]
    return s
ARMS=['B','X','W','N','E','H','G','GW','C']
@lru_cache(None)
def trial(a):
    assert a in ARMS
    if a=='B':return BASE
    s=space()
    if 'W' in a:
        s=sub(s,'one (?:question|thing|topic) at a time',r'(?:ask me )?(?:one|a single) (?:question|thing|topic|subject|query) (?:at a time|per (?:turn|message))')
        s=sub(s,'(?:separately|in turns?)','(?:separately(?: for me)?|in turns?)')
    if a in ('W','X'):return s
    s=sub(s,'        self.split_reply=None','        self.split_reply=None\n        self.sole_answer=None')
    if a!='H':
        s=sub(s,'if (not crowded and not new and not any(heard.values()) and not free and len(labels)==2',
            """if (not new and (not any(heard.values()) or heard.get('crowded')==[1]
         and not any(v for k,v in heard.items() if k!='crowded')) and not free and len(labels)==2""")
    s=sub(s,'                crowded=True\n        if len(labels)>1 and not crowded:',
            '                self.sole_answer=labels[0]\n                crowded=True\n        if len(labels)>1 and not crowded:')
    first=s.index("             and (isinstance(answer,str) or isinstance(answer,dict) and len(answer)==1",s.index('    def send(self,questions:'))
    carrier=s[first:s.index('\n',first)]
    s=sub(s,'                self.split_reply=text,words\n            sent.append((number,text,words))',
        """                self.split_reply=text,words
            if (self.msg_used==2 and number==1 and field and self.sole_answer==field and len(words)<=160
"""+carrier+"""):
                self.sole_answer=field,text,words
            sent.append((number,text,words))""")
    criteria=r"""        if (len(labels)==len(batch)==1 and self.sole_answer==(labels[0],batch[0][1],batch[0][2])
         and not apart and number==len(self.items)==1 and self.msg_used==self.msg_limit==2
         and not any(heard.values()) and not self.failed_choice and not self.order_cancelled and not self.purchase_pending
         and not self.finished and not self.order_paused and not self.process and not self.field_questions
         and not self.no_contact and not self.silent_order and not self.before_silent
         and not self.gate_ok and not any(v[1] for v in self.receipts.values()) and not self.told_about(1,labels[0])):
            field=labels[0]
            item=self.items[0]
            key=re.escape(field)
            words=batch[0][2].strip()
            values={v for row in self.full.values() for k,v in (_fact_block(row) or {}).items() if k==field and isinstance(v,str)}
"""
    if a=='C':
        criteria=sub(criteria,'not any(heard.values())','not any(v for k,v in heard.items() if k!="needs")')
    if a=='N':
        match=r"""            found=[v for v in values if re.search(r'\b'+re.escape(v)+r'\b',words,re.I)]
            if len(found)==1:
                heard={'needs':[{'item':1,'need':field+': '+found[0]}]}
"""
    else:
        match=r"""            part=r"([a-z]{3,24}(?:[ -][a-z]{3,24})?)"
            hit=re.fullmatch(r"(?:i need "+part+r" for (?:the|my) "+key+r"|(?:my|the) "+key+r" (?:has to|must) be "+part+r"|for (?:the|my) "+key+r",? i need "+part+r")(?:,? please)?[.!]?",words,re.I)
            if hit:
                v=next(x for x in hit.groups() if x)
                if (not item.free and not item.dropped and not any(re.search(r'\b'+key+r'\b',str(x),re.I) for x in item.musts)
                 and not re.search(r'\b(?:approve|approval|authorize|authorization|pay|payment|total|price|cost|fee|budget|quantity|number|pack|unit|count|discount|address|postal|account|card|code|pin|id|sku|date|shipping|delivery|seller|merchant|status|stock|order)\b',field,re.I)
                 and v in values and len({x.lower() for x in values})>=2 and sum(x.lower()==v.lower() for x in values)==1
                 and not re.search(r"\b(?:no|or|if|without|less|more|below|over|under|next|first|last|second|third|previous|former|latter|neither|than|cheaper|larger|smaller|bigger|not|any|all|either|both|none|never|nothing|anything|and|but|nor|except|unless|only|maybe|unknown|other|same|different|another|please|yes|cancel|approve|decline|skip|whatever|unsure|instead|indifferent|preference)\b",v,re.I)):
                    heard={'needs':[{'item':1,'need':field+': '+v}]}
"""
        if a=='E':
            start=match.index('                if (not item.free')
            match=match[:start]+'''                if v:
'''+match[match.index("                    heard="):]
    return sub(s,'        heard=self.hear(batch,len(labels))\n','        heard=self.hear(batch,len(labels))\n'+criteria+match)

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
    scope,store=old.setup(directory)
    sys.path.insert(0,str(U))
    import turns41 as turns, reader41 as reader
    store.trial=trial
    turns.scope,turns.store,turns.h=scope,store,scope.h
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
