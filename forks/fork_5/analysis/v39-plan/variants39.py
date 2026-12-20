"""Disposable source transformations. No generation or writeback of a miner."""
from pathlib import Path
import ast, hashlib, sys, json, csv, re
from functools import lru_cache

OUT=Path(__file__).resolve().parent
F=OUT.parents[1]
A=F/'agent_v38.py'
BASE=A.read_text()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(BASE.encode())=='529b4b2b1bde68e8a822f525475ec12f1f45cbcaf70f41898facc6245b883cb6'
assert all((F/p).read_text()==BASE for p in ['agent.py','dist/agent.py'])
def write(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def sub(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def layout(code):
    # Only shorten method bodies after the historical mixed-offer instrumentation.
    start=code.index('    def bind_field(')
    stop=code.index('class CartLines:',start)
    return code[:start]+re.sub('^        ','      ',code[start:stop],flags=re.M)+code[stop:]
def trial(arm):
    s=BASE
    if 'S' in arm: # grounded shared pair, including unfamiliar values
        k='        a,b=field[\'enum\']\n'
        s=sub(s,k,k+r'''        if (all(isinstance(x,str) and re.fullmatch('[a-z]{2,18}',x) for x in (a,b)) and a!=b
         and fn.get('name')==name):
            for y,n in ((a,b),(b,a)):
                if (y not in ('no','refuse','pass','none','skip','cancel','decline','withdraw','abstain')
                 and n not in ('yes','order','commit','checkout','buy','pay','purchase','place')
                 and brief.get('buy_args')=={k:y} and brief.get('refuse_args')=={k:n}
                 and re.fullmatch(r'(?:finish|end|close) the (?:task|session): '+y+' (?:orders the (?:basket|cart)|places the order), '+n+' ends without an order[.]?',str(fn.get('description')).lower())
                 and field.get('description','').lower() in ('',y+' or '+n+'.')):
                    self.recheck_due=True
                    return k,y,n
''')
    if 'D' in arm: # separate pair, require positive descriptions and name agreement
        s=sub(s,"        original=order,decline,suffix\n        changed=False\n","""        original=order,decline,suffix
        order+='|(?:finish|end) the (?:task|session) by ordering the (?:basket|cart)'
        decline+='|(?:finish|end) the (?:task|session) without an order'
        changed=False
""")
    if 'L' in arm:
        s=sub(s,'    def message_width(self,number:int)->int:\n','    def message_width(self,number:int)->int:\n        if self.msgs_free()==1 and not self.lists_proved:return 1\n')
    if 'P' in arm or 'T' in arm:
        k='            fitted,text=self.compose(number,labels,apart)\n'
        s=sub(s,k,r"""            if (not apart and len(labels)>1 and number==len(self.items)==1 and self.msg_limit==1
             and not self.msg_used and self.msgs_free()==1 and not self.process and not self.field_questions):
                q=self.request.casefold().replace("’","'")
                if (len(re.findall(r"\bask me\b",q))==1 and not re.search(
                 r"\b(?:don't|never|not|skip|avoid|already|instead|except|unless|both|either|approve|confirm|permission|consent|no need|but|rather|without|only if|no longer|as well|also ask)\b",q)):
                    keys=re.findall(r"\b(?:what|which) ([a-z]+(?: [a-z]+){0,3}) i (?:want|prefer|need)\b|\bask me (?:about |for )(?:my |the )?([a-z]+(?: [a-z]+){0,3}?)(?=[.,?!]| before\b|$)",q)
                    if len(keys)==1 and (keys[0][1] or re.search(r"\b(?:what|which) [^.!?;]{1,90}\bask me\b",q)) and not re.search(r"\b(?:and|or)\b",keys[0][0] or keys[0][1]):
                        hit=[x for x in labels if _words(x)==(keys[0][0] or keys[0][1])]
                        if len(hit)==1 and not self.told_about(number,hit[0]):labels=hit
"""+k)
        if 'T' in arm:
            s=sub(s,'rather|without|only if','rather|without asking|only if')
    if 'Q' in arm or 'A' in arm:
        k='                    ok=asking and self.affirmative(words) and self.quote_matches(text,total)\n'
        question='(?:basket |order |cart )?' if 'Q' in arm else ''
        answer='(?:go ahead|proceed|please place the order|i approve this order)'
        if 'A' in arm:answer+='(?: (?:at|for) (?:that|this) (?:total|amount))?'
        s=sub(s,k,k+r'''                    if not ok and stage=='order' and not self.order_cancelled:
                        match=re.fullmatch(r'The '''+question+r'''total is ([1-9][0-9]{0,11}) (US cents|USD|EUR|GBP)[.] Do you approve (?:this|the) order[?]',text)
                        if match and not self.approval_barred() and re.fullmatch('''+repr(answer+'[.!]?')+r''',words.strip().lower()):
                            bag,prices,amount,unit,issues=self.order_view()
                            ok=bool(bag and not issues and unit==match[2] and amount==int(match[1]) and self.quote_matches(text,True))
''')
    return layout(s) if arm!='B' else s
if __name__=='__main__':
    sys.path.insert(0,str(OUT.parent/'v38-plan'))
    from core38 import bytecode
    assert ast.dump(ast.parse(BASE))==ast.dump(ast.parse(layout(BASE)))
    print('units',bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (BASE,layout(BASE)))))
    for arm in ['B','X','S','D','L','Q','A','QA','SD','SDL','SDLQA','P','T']:
        src=trial(arm)
        compile(src,'<agent>','exec')
        print(arm,len(src.encode()),sha(src.encode()))
