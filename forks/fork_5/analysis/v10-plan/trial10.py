"""Offline comparisons only. No trial is built or delivered as an agent."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe10 as obs
def trial(flags):
    code=obs.SOURCE.decode()
    def change(a,b):
        nonlocal code
        assert code.count(a)==1,a
        code=code.replace(a,b)
    if set(flags)&set('STU'):
        at='            malformed_count = False'
        change(at,at+'\n            availability = []')
        at='                if type(value) not in (int,float):\n                    if field == self.units_key'
        change(at,"""                if label in ('available quantity','available units','units available') and field != self.units_key:
                    availability.append(value)
                    continue
"""+at)
        if 'T' in flags or 'U' in flags:
            at='            if malformed_count:'
            change(at,"""            if any(type(n) is not int or n < counts[0] for n in availability):
                issues.append('insufficient line stock')
"""+at)
    if 'Q' in flags or 'L' in flags:
        at="        return (obs['category'] == owner and isinstance(obs['title'], str) and bool(obs['title'].strip())"
        change(at,"""        stock = self.stock_key or 'stock'
        if type(row.get(stock)) is int and type(obs.get(stock)) is int and row[stock]>=count:
            fixed.discard(stock)
"""+at)
        if 'L' in flags:
            change('if type(row.get(stock)) is int and type(obs.get(stock)) is int and row[stock]>=count:', 'if True:')
    if set(flags)&set('RFV'):
        at="        faults: list[str] = []\n        args = _shape({}, self.schemas.get(view), 'args', faults)"
        text=r'''        if self.field_terms:
            labels = [t['function'].get('description') for t in self.tools if t['function']['name'] == view]
            if (len(labels)!=1 or not isinstance(labels[0],str) or not labels[0].strip()
                    or any(name==view and role!='cart_view' for role,name in self.roles.items())
                    or self.schemas.get(view)!={'type':'object','properties':{},'required':[],'additionalProperties':False}):
                return ''
            if not re.fullmatch(r'(?:(?:get|view|show|read|list|display|return|inspect) )?(?:(?:the|your|current|shopping) ){0,3}(?:cart|bag|basket|trolley)(?: contents| details)?[.]?',labels[0],re.I):
                return ''
'''
        if 'F' in flags or 'V' in flags:
            text=text.replace('labels[0],re.I):',r"""labels[0],re.I) and not re.fullmatch(r'(?:list|show) (?:the )?(?:items|products) (?:you have )?in (?:your|the) (?:shopping )?(?:cart|bag|basket|trolley)[.]?',labels[0],re.I):""")
        if 'V' in flags:
            at="        if not name or name in self.unassigned_end:"
            text=text.replace('if self.field_terms:', '''if name and name == self.roles.get('cart_view'):
            view = name''').replace("                return ''","                self.dispatch_hold = 'unverified basket reader'\n                return None")
        change(at,text+at)
    if 'D' in flags or 'Y' in flags:
        at='        idle = 0\n        while self.turn_open(loop_cap, spend_cap):'
        change(at,'        blocked, repeats = None, 0\n'+at)
        at='                    self.answer_turn(content, calls)\n                continue'
        change(at,'''                    before = self.step
                    self.answer_turn(content, calls)
                    if (before == self.step and self.dispatch_hold == 'unconfirmed cart'
                            and len(calls)==1 and calls[0]['function']['name']==self.roles.get('buy')):
                        key = (self.step,self.gate_key('order'),calls[0]['function']['arguments'])
                        repeats = repeats+1 if blocked==key else 1
                        blocked = key
                        if repeats >= LIMIT:
                            break
                    else:
                        blocked, repeats = None, 0
                continue'''.replace('LIMIT','2' if 'D' in flags else '6'))

    if set(flags)&set('ABM'):
        at='    def bind_field(self, answer, before):'
        text=r'''        if len(self.items)==1 and self.field_terms and {s for s,p in self.field_terms}=={self.items[0].shelf}:
            scope=self.items[0].shelf
            extra={}
            for clause in re.split(r'[.!?\n]+',self.request):
                m=re.fullmatch(r'(?:it must use|it has to use|use only|i require|i need) ([a-z][a-z-]*) ([a-z][a-z-]*)',clause.strip(),re.I)
                if m:
                    value,key=m[1].casefold(),m[2].casefold()
                    extra[key]=value if extra.get(key,value)==value else False
            brief={}
            for need in self.items[0].musts:
                if isinstance(need,str) and ':' in need:
                    key,value=need.split(':',1)
                    brief[key.strip().casefold()]=value.strip().casefold()
            for prop,value in EXTRA:
                prior=self.field_terms.get((scope,prop),value)
                self.field_terms[scope,prop]=value if prior==value else False

'''
        text=text.replace('EXTRA','brief.items()' if 'M' in flags else ('[(k,v) for k,v in extra.items() if brief.get(k)==v]' if 'B' in flags else 'extra.items()'))
        change(at,text+at)
    if 'U' in flags:
        change(" and field != self.units_key:\n                    availability.append(value)",":\n                    availability.append(value)")
        change("if k != self.price_key and not isinstance(v, (str, bool)) and _count(v) == sent[ident]",
               "if k != self.price_key and _words(k) not in ('available quantity','available units','units available') and not isinstance(v, (str, bool)) and _count(v) == sent[ident]")
        at="            if any(type(n) is not int or n < counts[0] for n in availability):"
        change(at,"""            ceiling = self.rows[ident].get(self.stock_key or 'stock')
            if any(type(n) is not int or n < counts[0] or n!=availability[0]
                    or (type(ceiling) is int and n>ceiling) for n in availability):""")
    if 'G' in flags:
        change("and row[stock]>=count:","""and row[stock]>=count and not re.search(r'\\b(?:stock|units? available|availability|inventory|remaining)\\b',self.request,re.I):""")
    if 'C' in flags or 'I' in flags:
        at='        fields = {}\n        for shelf, prop in self.field_terms:'
        change(at,r'''        if (owner and len(self.items)==1 and self.items[0].shelf==owner and not self.cart_touched
                and not self.receipts and not self.gate_ok and not self.field_questions
                and {s for s,p in self.field_terms}=={owner}):
            for clause in re.split(r'[.!?\n]+',self.request):
                part=re.fullmatch(r'(?:it must use|it has to use|use only|i require|i need) ([a-z][a-z-]*) ([a-z][a-z-]*)',clause.strip(),re.I)
                if part:
                    value,key=part[1].casefold(),part[2].casefold()
                    if any(key in group for group in groups):
                        prior=self.field_terms.get((owner,key),value)
                        self.field_terms[owner,key]=value if prior==value else False
'''+at)
        if 'I' in flags:
            change('it must use|it has to use|use only|i require|i need) ([a-z]', 'it must use|it has to use|use only|i require|i need|choose|please select) ([a-z]')
    if 'N' in flags:
        needle="            if (len(labels)!=1 or not isinstance(labels[0],str) or not labels[0].strip()"
        change(needle,needle+"""
                    or not re.fullmatch(r'(?:(?:get|view|show|read|list|display|return|inspect) )?(?:cart|bag|basket|trolley)(?: contents| details)?',_words(view))""")
    if 'J' in flags:
        at="            for clause in re.split(r'[.!?\\n]+',self.request):\n                part=re.fullmatch("
        i=code.index(at)
        j=code.index('        fields = {}',i)
        original=code[i:j]
        new=r'''            clauses=[clause.strip() for clause in re.split(r'[.!?\n]+',self.request) if clause.strip()]
            syntax=r'(?:it must use|it has to use|use only|i require|i need|choose|please select) ([a-z][a-z-]*) ([a-z][a-z-]*)'
            if clauses and re.fullmatch(syntax,clauses[-1],re.I):
                for clause in clauses:
                    part=re.fullmatch(syntax,clause,re.I)
                    if part:
                        value,key=part[1].casefold(),part[2].casefold()
                        keys={k for group in groups for k in group if isinstance(k,str) and k.casefold()==key}
                        if len(keys)==1:
                            target=(owner,keys.pop())
                            prior=self.field_terms.get(target,value)
                            self.field_terms[target]=value if prior==value else False
'''
        change(original,new)
    return code

FINAL='VNUCJ'
