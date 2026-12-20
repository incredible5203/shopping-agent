"""Temporary research derivatives of the versioned v40 bytes."""
from pathlib import Path
import ast,sys,csv,json,lzma,hashlib,itertools,re,io,contextlib
from functools import lru_cache
from collections import Counter,defaultdict
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
T=HERE.parent/'v40'
J=HERE.parent/'v40-plan'
F=HERE.parents[1]
sys.path.insert(0,str(T))
import build40 as rel
from build40 import sha
BASE=rel.source('agent_v40.py')
assert BASE==rel.source('agent.py')==rel.source('dist/agent.py')
assert rel.read('../../agent_v40.json')['artifact']==dict(bytes=rel.SIZE,sha256=rel.SHA)
def sub(s,x,y):
    assert s.count(x)==1,x
    return s.replace(x,y)
def space(s):
    i,j=s.index('class CartFit:'),s.index('class Cart(CartGate,')
    return s[:i]+re.sub('^        ','      ',s[i:j],flags=re.M)+s[j:]
def layout():
    s=space(BASE)
    assert ast.dump(ast.parse(s))==ast.dump(ast.parse(BASE))
    from core38 import bytecode
    return bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (BASE,s)))
@lru_cache(None)
def trial(a):
    if a=='B':return BASE
    if a=='Y':
        return sub(trial('Z'),'and not self.order_paused and not self.receipts and not self.gate_ok',
                    'and not self.order_paused and not any(v[1] for v in self.receipts.values()) and not self.gate_ok')
    s=space(BASE)
    # N flips every split reply. D uses the existing first question logic even
    # when a second opportunity is available. O retains both topics. K also
    # checks all residual clauses, available space and the original question.
    if a=='N':
        return sub(s,'                self.follow_up.insert(0,(number,still[:1],False))',
          '                still.reverse()\n                self.follow_up.insert(0,(number,still[:1],False))')
    if a[0] in ('D','O','K'):
        s=sub(s,'''            if (not apart and len(labels)>1 and number==len(self.items)==1 and self.msg_limit==1
             and not self.msg_used and self.msgs_free()==1 and not self.process and not self.field_questions):''',
        '''            pair=(self.asked and not self.late_asked and self.msg_limit==2 and len(labels)==2
              and not self.msg_used and self.msgs_free()==2 and not self.no_contact and not self.before_silent
              and not self.silent_order and not self.order_cancelled and not self.purchase_pending)
            if (not apart and len(labels)>1 and number==len(self.items)==1
             and (pair or self.msg_limit==1 and not self.msg_used and self.msgs_free()==1)
             and not self.process and not self.field_questions):''')
        i=s.index('              if len(pref.findall(q))')
        j=s.index('                q=pref.sub',i)
        allowed=s[s.index('r"(?:(?:i (?:need|want)',i):s.index(',v.strip())',i)]
        allowed=sub(allowed,'(?:one|1) message',r'''"+(r"(?:two|2) messages" if pair else r"(?:one|1) message")+r"''')
        s=s[:i]+'''              def plain(text):
                return all(re.fullmatch(
                  '''+allowed+''',v.strip()) for v in text.split('.') if v.strip())
              if len(pref.findall(q))==1 and plain(pref.sub("",q)):
'''+s[j:]
        if a[0]=='K':
            s=sub(s,'if len(keys)==1 and not re.search(r"[?;]', 'if len(keys)==1 and (not pair or plain(rest)) and not re.search(r"[?;]')
        if a[0]!='D':
            s=sub(s,'and not self.told_about(number,hit[0]):labels=hit','''and not self.told_about(number,hit[0]):
                    if not pair:labels=hit
                    elif hit[0]!=labels[0] and len(self.compose(number,labels,False)[0])==2:labels=labels[::-1]''')
    if a in ('H','J','P','Z'):
        s=sub(s,"            words=self.spoken(answer)\n            sent.append((number,text,words))",r'''            words=self.spoken(answer)
            if (field and number==1 and self.msg_used==1 and self.msg_limit==2
             and (isinstance(answer,str) or isinstance(answer,dict) and len(answer)==1 and next(iter(answer)) in ('value','reply','answer') and isinstance(next(iter(answer.values())),str))
             and re.fullmatch(r"(?:please )?(?:just )?one (?:question|thing|topic) at a time(?:,? please)?[.!]?",words.strip(),re.I)):
                self.split_reply=text,words
            sent.append((number,text,words))''')
        s=sub(s,"        self.reply_kind=''\n","        self.reply_kind=''\n        self.split_reply=None\n")
        s=sub(s,"        if len(labels)>1 and not crowded:",'''        if (not crowded and not new and not any(heard.values()) and not free and len(labels)==2 and len(batch)==1
         and number==len(self.items)==1 and self.msg_limit==2 and self.msg_used==1 and self.msgs_free()==1
         and self.asked and not self.late_asked and not self.process and not self.field_questions and not self.no_contact
         and not self.before_silent and not self.silent_order and not self.order_cancelled and not self.purchase_pending
         and self.split_reply==batch[0][1:]):
            crowded=True
        if len(labels)>1 and not crowded:''')
    if a in ('J','P','Z'):
        s=sub(s,r"(?:please )?(?:just )?one (?:question|thing|topic) at a time(?:,? please)?[.!]?",
            r"(?:please |(?:can|could|would) (?:you|we) )?(?:just )?(?:one (?:question|thing|topic) at a time|split (?:them|those) up(?: for me)?|(?:ask|take)(?: me)? (?:them|those|(?:the|your) questions) (?:separately|in turns?))(?:,? please|,? i['’]d rather answer them separately|,? then the next|[.!] ask me the first one on its own)?[.!?]?")
    if a=='P':
        s=sub(s,"         and self.split_reply==batch[0][1:]):",r'''         and self.split_reply==batch[0][1:] and not self.rushed() and not self.failed_choice
         and not re.search(r"\b(?:not|no|don.t|never|avoid|except|unless|instead|only if|ignore|rather|permission|consent|approv\w*|confirm\w*|correct\w*|i meant|cancel\w*|contact|already|example)\b",self.request,re.I)
         and any(re.fullmatch(r"(?:please )?(?:ask me about (?:my )?"+re.escape(labels[0])+r"(?: before ordering)?|check my "+re.escape(labels[0])+r" preference with me)",v.strip(),re.I) for v in self.request.split('.'))):
'''.rstrip())
    if a=='Z':
        s=sub(s,r"split (?:them|those) up(?: for me)?",r"split (?:them|those) up(?=,? i['’]d rather answer them separately)|split (?:the|your) questions up")
        s=sub(s,r"(?:,? please|,? i",r"(?:,? (?:please|(?:with )?(?:just )?the first (?:one )?(?:now|for now))|,? i")
        s=sub(s,r"[.!] ask me the first one",r"(?:,? please)?[.!] ask me the first one")
        # Reuse the approved item, budget and ending grammar, adjusting the numerical limit.
        start=s.index('r"(?:(?:i (?:need|want)')
        okay=sub(s[start:s.index(',v.strip())',start)],'(?:one|1) message','(?:two|2) messages')
        s=sub(s,"         and self.split_reply==batch[0][1:]):",r"""         and self.split_reply==batch[0][1:] and not self.rushed() and not self.failed_choice
         and not self.finished and not self.order_paused and not self.receipts and not self.gate_ok
         and not self.told_about(number,labels[0]) and _words(labels[0])!=_words(labels[1])
         and re.fullmatch('[a-z]+(?: [a-z]+){0,3}',labels[0],re.I)):
            hit=re.compile(r"(?:^|(?<=\. ))(?:please )?(?:ask me about (?:my )?"+re.escape(labels[0])+r"(?: before ordering)?|check my "+re.escape(labels[0])+r" preference with me)(?=\.|$)",re.I)
            if len(hit.findall(self.request))==1 and all(re.fullmatch(
             """+okay+r""",v.strip()) for v in hit.sub("",self.request).casefold().split('.') if v.strip()):""")
        s=sub(s,"            crowded=True\n        if len(labels)>1 and not crowded:", "                crowded=True\n        if len(labels)>1 and not crowded:")
    if 'V' in a:
        s=sub(s,"        if len(labels)>1 and not crowded:",r'''        if (len(labels)==2 and not new and not crowded and not free and len(batch)==1 and not heard.get('drop')
         and re.fullmatch(r"(?:please )?(?:just )?one (?:question|thing|topic) at a time(?:,? please)?[.!]?",batch[0][2].strip(),re.I)):
            crowded=True
        if len(labels)>1 and not crowded:''')
    if 'W' in a:
        s=sub(s,"        self.settle(number,labels,apart,new,crowded)",r'''        if (len(labels)==2 and crowded and not new and not free and len(batch)==1
         and re.fullmatch(r"(?:one (?:question|thing) at a time[.!] )?(?:please )?ask me (?:the (?:second|last) one|about (?:my )?"+re.escape(labels[1])+r")(?: first| on its own)?[.!]?",batch[0][2].strip(),re.I)):
            labels=labels[::-1]
        self.settle(number,labels,apart,new,crowded)''')
    return s
ARMS=['B','X','N','D','O','K','V','W','KV','KW','KVW','H','J','P','Z','Y']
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
def setup(directory):
    global store,scope,h
    p=rel.planning()
    _,scope,store=p.setup(directory)
    h=scope.h
    store.trial=trial
    return scope,store
def check():
    units=layout()
    results={}
    for arm in ARMS:
        s=trial(arm)
        compile(s,'<agent>','exec',dont_inherit=True)
        results[arm]=dict(bytes=len(s.encode()),sha256=sha(s.encode()))
        assert results[arm]['bytes']+89<900000,(arm,results[arm])
    return dict(units=units,arms=results)
if __name__=='__main__':
    d=check()
    print(d)
    if '--record' in sys.argv:write('sizes.json',d)
    assert read('sizes.json')==d
