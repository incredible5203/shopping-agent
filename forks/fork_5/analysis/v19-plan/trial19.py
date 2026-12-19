"""Independent, reversible edits for the frozen v18 diagnosis."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core19 import *
import probes19,owners19,confirm19

HEAD=r'''    def answer_fit(self,ident,prop,value,raw,question):
        if (not re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                or not re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)):
            return None
        reading = value.strip().casefold()
        bad = STATED_LOOSE | {'cancel','stop','unknown','unavailable','none','refused','denied','failed','error',
                              'invalid','no','yes','okay','either','nothing','preference','matter','restriction',
                              'choice','only','please','not','without','avoid','and','or','except','prefer'}
        opts = [v for k,v in (_fact_block(self.full.get(ident) or {}) or {}).items() if _words(k) == _words(prop)]
        actual = opts[0].strip().casefold() if len(opts) == 1 and isinstance(opts[0],str) else ''
'''
NEG=r'''        omit = re.fullmatch(r'(?:no|(?:please )?avoid) ([a-z]{2,24})',raw)
        if omit:
            word = omit[1]
            return (word not in bad and reading in (raw,raw.removeprefix('please '),'no '+word,'avoid '+word)
                    and bool(re.fullmatch(r'[a-z]{2,24}',actual)) and actual not in bad and word not in actual
                    and actual not in word and any(isinstance(v,str) and v.strip().casefold() == word
                        for row in self.full.values() for k,v in (_fact_block(row) or {}).items() if _words(k) == _words(prop)))
'''
LOOSE=r'''        omit = re.fullmatch(r'(?:no|(?:please )?avoid) ([a-z]{2,24})',raw)
        if omit:
            return bool(actual and actual != omit[1])
'''
PHRASE=r'''        phrase = re.fullmatch(r'(?:(?:please|only|exactly) ([a-z]+ [a-z]+)|([a-z]+ [a-z]+) please)',raw)
        if phrase:
            wanted = phrase[1] or phrase[2]
            if set(wanted.split()) & bad or re.search(POINTING+'|'+NEGATED+'|'+LIMIT,wanted,re.I):
                return None
            return reading in (raw,wanted,*wanted.split()) and actual == wanted
'''
LABEL=r'''        named = re.fullmatch(r'([a-z][a-z-]+) is ([a-z][a-z-]+)',raw)
        if named and any(_words(k) == named[1] for row in self.full.values() for k in (_fact_block(row) or {})):
            return (_words(prop) == named[1] and named[2] not in bad
                    and reading in (named[2],raw) and actual == named[2])
'''
OR=r'''        pair = re.fullmatch(r'([a-z]{2,24}) or ([a-z]{2,24})',raw)
        if pair and not set(pair.groups()) & bad:
            return reading == raw and actual in pair.groups()
'''
CHECK=r'''                exact = self.answer_fit(ident,prop,value,raw,question) if cap is None else None
                if exact is not None:
                    if not exact:
                        return False
                    continue
'''
def variant(arm):
    code=SOURCE.decode()
    def swap(x,y):
        nonlocal code
        assert code.count(x)==1,x
        code=code.replace(x,y)
    if 'Q' in arm:
        m=r"and re.search(r'\b'+re.escape(field)+r'(?:,\s*|\s+(?:and|or)\s+)'+re.escape(k)+r'\b',text,re.I)"
        swap(m,r"""and any(re.search(r'\b'+re.escape(x)+r'(?:,\s*|\s+(?:and|or)\s+)'+re.escape(y)+r'\b',text,re.I)
                                              for x,y in ((field,k),(k,field)))""")
    if 'P' in arm:
        swap("re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23}[.!]?',short.strip())",
             "re.fullmatch(r'(?:(?:please|only|exactly) )?[a-z][a-z-]{1,23}(?: please)?[.!]?',short.strip(),re.I)")
    decisions=''.join(v for k,v in (('B',LOOSE),('N',NEG),('S',PHRASE),('L',LABEL),('O',OR),('V',OR.replace('reading == raw','reading in (raw,*pair.groups())'))) if k in arm)
    if decisions:
        m='    def stated_fit(self, number: int, taken: Any=()) -> str | None:'
        swap(m,HEAD+decisions+'        return None\n\n'+m)
        if 'D' not in arm:
            m="                brief = re.fullmatch(r'(?:(?:please|only|exactly) ([a-z][a-z-]+)|([a-z][a-z-]+) please)',raw)"
            swap(m,CHECK+m)
        if 'E' in arm:
            m='            if (sep and re.fullmatch(r\'[A-Za-z][A-Za-z -]{0,35}\',prop.strip())'
            start=code.index(m,code.index('    def stated_fit('))
            end=code.index('                    and len(keys)',start)
            old=code[start:end]
            new=old.replace('and (numbered','and ((numbered').rstrip()+""" or extend)
"""
            swap(old,"""            extend = (self.items[0].told[0] not in self.ref_values and self.price_limit(self.items[0].told[0]) is None
                      and self.answer_fit('',prop,value,raw,question) is not None)
"""+new)
            m='                        if len(values) == 1 and isinstance(values[0],str) and values[0].strip().casefold() == raw:'
            swap(m,"""                        if (len(values) == 1 and isinstance(values[0],str)
                                and (values[0].strip().casefold() == raw or extend and self.answer_fit(i,prop,value,raw,question))):""")
    if 'G' in arm or 'T' in arm:
        m='            if not seen and not any(owner == scope and values(i) for i,(owner,_) in self.field_rows.items()):\n                continue\n'
        swap(m,'' if 'T' in arm else m.replace('if not seen','if key not in (\'seller\',\'origin\') and not seen'))
    if 'R' in arm:
        m='        if matched[0].musts:\n            for need in (*matched[0].musts, *matched[0].told):'
        swap(m,"""        if not self.late_match(ident,matched[0]):
            return 'No step used. Check the later condition on this listing before adding it.'
"""+m)
    assert len(code.encode())<900000
    return code

def comparison(arm):
    c=base.plan.compare10
    with patch.object(c.t,'trial',variant),patch.object(c,'FINAL',arm),patch.object(
        c.o,'pin',pin),patch.object(c.o,'SOURCE',SOURCE),patch.object(c.o,'SHA',SHA),patch.object(
        c.o,'read',lambda _:read('../v18/audit.json')):
        return c.compare()
def collect(name,arm):
    code=variant(arm)
    if name=='compare':return comparison(arm)
    if name=='probe':return probes19.run(code)
    if name=='seller':return owners19.run(code)
    if name=='newcases':return dict(additional=hold18.run(code),transitions=hold18.transitions(code))
    if name=='blind':return confirm19.run(code)
    if name=='edge':
        import edge19
        return edge19.run(code)
    if name=='last':
        import last19
        return last19.run(code)
    if name=='fresh19':
        import fresh19
        return fresh19.run(code)
    assert name in lab.RETAINED and name!='proof'
    return lab.run(name,code)
def record(arm,name):
    result=normalize(collect(name,arm))
    write(arm+'-'+name+'.json.xz',result)
    print(arm,name,'done',flush=True)
if __name__=='__main__':
    assert __debug__ and sha(SOURCE)==SHA
    for key in sys.argv[1:]:
        arm,name=key.split('/')
        record(arm,name)
