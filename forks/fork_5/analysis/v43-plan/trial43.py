"""Disposable, single-source alternatives. Never write an agent to a release path."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
M=HERE.parent/'v42'
E=M.parent/'v42-plan'
F=M.parents[1]
sys.path.insert(0,str(M))
import build42 as rel
from build42 import sha
BASE=rel.source('agent_v42.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v42.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
old=rel.planning()
sub=old.sub
def space():
    i,j=BASE.index('class Chains:'),BASE.index('class CartGate:')
    return BASE[:i]+re.sub('^        ','      ',BASE[i:j],flags=re.M)+BASE[j:]
ARMS=['B','X','A','D','K','P','Q','R','V','RV','QR','QV','QRV','T','TR','TV','TRV','PRV','N','J','RVJ','TJ','TRVJ']
@lru_cache(None)
def trial(a):
    assert a in ARMS
    if a=='B':return BASE
    s=space()
    if a=='X':return s
    if a[0] in ('A','D','K','P','Q','T','N'):
        s=sub(s,'        self.sole_answer=None','        self.sole_answer=None\n        self.pair_reply=None')
        start=s.index('             and (isinstance(answer,str) or isinstance(answer,dict) and len(answer)==1',s.index('    def send(self,questions:'))
        carrier=s[start:s.index('\n',start)]
        s=sub(s,'            sent.append((number,text,words))',
            '''            if (self.msg_used==1 and number==1 and field and self.msg_limit==2 and len(words)<=160
'''+carrier+'''):
                self.pair_reply=number,text,words
            sent.append((number,text,words))''')
        i=s.index('            hit=re.compile(r"(?:^|(?<=\\. ))',s.index('    def hear_answer('))
        j=s.index('                self.sole_answer=labels[0]',i)
        scope=s[i:j].replace('labels[0]','topic')
        scope=''.join('    '+x for x in scope.splitlines(keepends=True))
        eligible='not any(heard.values())'
        if a[0] in ('K','Q','T','N'):
            eligible="""(not any(heard.values()) or heard.get('crowded')==[1]
             and not any(v for k,v in heard.items() if k!='crowded'))"""
        choices='labels[:1]' if a=='A' else 'labels'
        prefix=r'''        field=labels[0] if labels else ''
        paired=False
        if (len(labels)==2 and len(batch)==1 and self.pair_reply==batch[0] and self.msg_limit==2 and self.msg_used==1
         and self.asked and not self.late_asked and not self.rushed() and self.msgs_free()==1
         and number==len(self.items)==1 and _words(labels[0])!=_words(labels[1]) and '''+eligible+'''):
            for topic in '''+choices+r''':
                if not re.fullmatch('[a-z]+(?: [a-z]+){0,3}',topic,re.I):
                    continue
'''+scope+'''                    field=topic
                    paired=True
        if ((paired or len(labels)==len(batch)==1 and self.sole_answer==(labels[0],batch[0][1],batch[0][2])
         and self.msg_used==self.msg_limit==2 and not any(heard.values()))
         and not apart and number==len(self.items)==1 and not self.failed_choice'''
        i=s.index('        if (len(labels)==len(batch)==1 and self.sole_answer==')
        j=s.index(' and not self.order_cancelled',i)
        s=s[:i]+prefix+s[j:]
        s=sub(s,'not self.told_about(1,labels[0])):\n            field=labels[0]\n            item=self.items[0]',
             'not self.told_about(1,field)):\n            item=self.items[0]')
        if a[0] in ('P','Q','T','N'):
            s=sub(s,'        self.settle(number,labels,apart,new,crowded)',
                    '        self.settle(number,labels,apart,[] if paired and new else new,crowded)')
    if a.startswith('T'):
        s=sub(s,'        paired=False','        paired=False\n        pending_topic=heard.get("crowded")==[1]')
        s=sub(s,'[] if paired and new else new,crowded)',
           '[] if paired and new else new,crowded or (paired and bool(new) and pending_topic and field!=labels[0]))')
    if 'R' in a:
        s=sub(s,r'(?:i need "+part+r" for (?:the|my) "+key+r"|(?:my|the) "+key+r" (?:has to|must) be "+part+r"|for (?:the|my) "+key+r",? i need "+part+r")(?:,? please)?[.!]?",words,re.I)',
            r'''(?:i (?:need|require|must have) "+part+r" for (?:the|my) "+key+r"|(?:my|the) "+key+r" (?:has to|must|needs to) be "+part+r"|for (?:the|my) "+key+r",? i (?:need|require|must have) "+part+r"|(?:i need|i require|i'll be needing) (?:the |my )?"+key+r" (?:to be|to come out as|set to) "+part+r"|(?:please )?(?:set|keep) (?:the |my )?"+key+r" (?:to|at) "+part+r")(?:,? please)?[.!]?",words,re.I)''')
    if 'V' in a:
        s=sub(s,'part=r"([a-z]{3,24}(?:[ -][a-z]{3,24})?)"',
            r'''part=r"([a-z]{3,24}(?:[ -][a-z]{3,24})?|[a-z]{2,8}[0-9]{1,5}|[0-9]{2,5}[a-z]{1,3})"''')
    if 'J' in a:
        s=sub(s,'            key=re.escape(field)\n            words=batch[0][2].strip()',
              r'''            key=re.escape(field)
            if re.fullmatch(r"[a-z]+(?:[ -][a-z]+){0,4}",item.name,re.I):
                key+=r"(?: of (?:the|my) "+re.escape(item.name)+r"s?)?"
            words=batch[0][2].strip()''')
        i=s.index('            hit=re.fullmatch(r"(?:i ',s.index('    def hear_answer('))
        j=s.index('            if hit:',i)
        line=s[i:j]
        end=r''')(?:,? please)?[.!]?",words,re.I)'''
        s=sub(s,line,sub(line,end,r'''|(?:i am|i'm) (?:firm|strict|particular|adamant|stubborn) about (?:the |my )?"+key+r",? and (?:it is|it's) "+part+r" or (?:nothing|no deal|i'm not interested))(?:,? please|, (?:no (?:substitutes|alternatives|exceptions|compromises|two ways about it)|nothing else))?[.!]?",words,re.I)'''))

    if a=='N':
        start=s.index('            part=r"([a-z]{3,24}',s.index('    def hear_answer('))
        stop=s.index("        free=bool(_items(heard.get('free')))",start)
        s=s[:start]+r'''            found=[v for v in values if re.search(r'\b'+re.escape(v)+r'\b',words,re.I)]
            if len(found)==1:
                heard={'needs':[{'item':1,'need':field+': '+found[0]}]}
'''+s[stop:]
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
