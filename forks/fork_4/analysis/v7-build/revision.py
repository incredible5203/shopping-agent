"""Reconstruct the reviewed v7 changes, always from committed v6 and the locked plan."""
import ast
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent/'v7-plan'
sys.path.insert(0,str(PLAN))
import trials as v
import structure

APPROVAL = 'e138ce21f7aece8f3e78af0cfb874639f8d72abc'
PIN = 'b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9'
ARM = structure.TARGET
FILES = (v.FORK/'agent.py',v.FORK/'dist/agent.py')
LAB = v.TMP.parent/'v7-build'
original = v.trial


@cache
def compact(s):
    """Continue the plan's assignment spacing tier for simple values only."""
    lines=s.splitlines(keepends=True)
    for n in ast.walk(ast.parse(s)):
        if (isinstance(n,ast.Assign) and len(n.targets)==1 and n.lineno==n.end_lineno
            and isinstance(n.value,(ast.Name,ast.Attribute,ast.Constant))):
            i=n.lineno-1
            a,b=n.targets[0].end_col_offset,n.value.col_offset
            line=lines[i].encode()
            if line[a:b]==b' = ':
                lines[i]=(line[:a]+b'='+line[b:]).decode()
    return ''.join(lines)


@cache
def revised(arm=ARM, guards='CEH',layout=True):
    s = original(arm)
    if 'K' not in arm:
        return s
    if 'C' in guards:
        s = v.once(s,'        v,u=float(q[1]),q[2].upper()',
            """        noun=it.name.lower().split()[-1]
        if 'category' in row and str(row['category']).lower() not in (it.name.lower(),it.name.lower()+'s',noun,noun+'s'):return False
        v,u=float(q[1]),q[2].upper()""")
    if 'E' in guards:
        s = v.once(s," or self.buy_tool==self.roles.get('refuse') or self.schemas[self.buy_tool].get('properties')","")
        s = v.once(s,"        if type(self.cart_view['total']) not in (int,float) or self.schemas[self.buy_tool].get('additionalProperties') is not False:return False",
            """        if type(self.cart_view['total']) not in (int,float) or self.brief.get('buy_args') or self.brief.get('refuse_args'):return False
        if self.roles.get('refuse') not in ('decline','refuse','skip_sale','leave_shop','leave_store','exit_store','exit_shop') or len(self.schemas)!=4:return False
        if any(t.get('type')!='function' for t in self.tools):return False
        for k,d in self.schemas.items():
            p=d.get('properties') if k in (self.ask_tool,self.cart_tool) else {}
            if d.get('additionalProperties') is not False or d!=dict(type='object',properties=p,required=list(p),additionalProperties=False):return False""")
    if 'P' in guards or 'H' in guards:
        s = v.once(s,'        self._once=True\n        return True','        self._once=self.limited_order=True\n        return True')
        s = v.once(s,"        if self.finished or self.broke or self.left() < 1:\n            return self.blocked('closed')",
            """        if self.finished or self.broke or self.left() < 1 or getattr(self,'hold_exit',False):
            return self.blocked('closed')""")
        s = v.once(s,'            data = self.env.call(name, args)',
            """            data = self.env.call(name, args)
            if getattr(self,'limited_order',False):
                self.limited_order=False
                if name==buy and data and not data.get('finished') and re.search(r'cancel|void|revers|refund|chargeback|forfeit|withdraw|exit|leav|clos|'+end,_dump(data),re.I):self.hold_exit=True""")
        if 'H' in guards:
            s = v.once(s," and re.search(r'cancel|void|revers|refund|chargeback|forfeit|withdraw|exit|leav|clos|'+end,_dump(data),re.I):self.hold_exit=True",
                r""":
                    self.hold_exit=not self.direct_result(data)
                    action=r'\b(exit|clos|leav|terminat|finish|refus(?:e\b|ing|al)|declin(?:e\b|ing)|end(?:s|ing)?\b|skip|command|action|tool|call|finaliz|quit|acknowledg|abort|abandon|log out)'
                    effect=r'\b(undo|revok|revoc|revers|refund|cancel|void|forfeit|debit|deduct|withdraw|los[es]|chargeback|surcharge|penalt|charg|pay|fee|cost|transfer|releas|confiscat|bill|retain|settle|money|deposit|funds|payout)'
                    forbidden=r"\b(forbidden|prohibited|unauthori[sz]ed|must not|do not|don.t|never|not (?:allowed|permitted|authori[sz]ed)|no (?:more|further|other|additional))\b"
                    linked=False
                    for part in re.split(r'[.!?;\n]',_dump(data.get('observation')).lower().replace('_',' ')):
                        part=re.sub(r'\bno further actions? (?:is |are )?(?:needed|required)\b|\b(?:no|without)(?: (?:a|any|additional|new|further))? (?:charge|payment|refund|debit|fee|cost|penalty)s?\b|\b(?:already|was|has been) (?:voided|cancelled|refunded)\b','',part)
                        current=re.search(action,part)
                        if (linked or current) and re.search(effect+'|'+forbidden,part):self.hold_exit=True
                        linked=current and (not part.startswith('closed',current.start()) or re.search(r'\b(if|when|will|would|must|once)\b',part) or re.search(action,part[current.end():]))""")
            s = v.once(s,"        noun=it.name.lower().split()[-1]","        noun=it.name.lower().rsplit(' ',1)[-1]") if 'C' in guards else s
            if layout:
                s=compact(s)
    return s


if __name__=='__main__':
    LAB.mkdir(parents=True,exist_ok=True)
    for name in sys.argv[1:]:
        assert set(name)<=set('CEPH')
        s=revised(ARM,name)
        compile(s,'agent.py','exec')
        print(name,v.info(s),flush=True)
        (LAB/(name+'.py')).write_bytes(s.encode())
