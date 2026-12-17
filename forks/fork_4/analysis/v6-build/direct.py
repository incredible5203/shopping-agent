"""Constrain the new refusal path to unambiguous single-order requests and interfaces."""
import ast
from hashlib import sha256
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import authority as auth
exp=auth.exp

CHECK=r'''    def direct_order(self,item):
        if self.msg_used!=1 or len(self.process)!=1 or self.process[0]['when']!='order':return False
        if not re.fullmatch(r'(?:please )?(?:buy|order|purchase) (?:exactly )?(?:one|1|a|an) '+re.escape(item.name)+r'(?:s|\(s\))?(?:,? no partial orders)?[.!] '+ORDER_PERMISSION+r'(?: you may send (?:one|1) message[.!]?)?',self.request.strip(),re.I):return False
        for t in self.tools:
            f=t['function']
            name=f['name']
            if set(t)-{'type','function'} or set(f)-{'name','description','parameters'} or f.get('description') not in (None,'',name):return False
            schema=self.schemas[name]
            if set(schema)-{'type','properties','required','additionalProperties'}:return False
            for key,prop in schema.get('properties',{}).items():
                if not isinstance(prop,dict) or set(prop)-{'type','maxLength','description'}:return False
                if prop.get('description') and (name!=self.buy_tool or key not in (self.brief.get('refuse_args') or {})):return False
        return True

'''


def restrict(src):
    gate,=[s for s in src.splitlines() if s.startswith('        if plain and self.msg_used==self.msg_limit')]
    pattern=gate.partition('re.fullmatch(')[2].partition(",self.process[0]['step']")[0]
    assert pattern.startswith('r"') and pattern.endswith('"')
    src=exp.once(src,gate,gate.replace(pattern,'ORDER_PERMISSION'))
    point='class CartGate'
    src=exp.once(src,point,'ORDER_PERMISSION='+pattern+'\n\n'+point)
    src=exp.once(src,'    def unit_question(',CHECK+'    def unit_question(')
    src=exp.once(src,' and self.quote_matches(text,True):\n                self.explicit_stop',
                    ' and self.quote_matches(text,True) and self.direct_order(item):\n                self.explicit_stop')
    src=exp.once(src,"(self.cancelled or hasattr(self,'cancel_at')) and getattr(self,'explicit_stop'", "self.cancelled and getattr(self,'explicit_stop'")
    buy="(self.brief.get('buy_args') or {}).get(key)"
    src=exp.once(src,buy+" in ('buy','pay','order','checkout')",
        "(pay:="+buy+") in ('buy','pay','order','checkout') and re.fullmatch(fr'(use )?{pay} to (pay|buy|order), {value} to (decline|end without an order)[.]?',str(spec.get('description')),re.I)")
    return src


def tidy(src):
    lines=src.encode().splitlines(keepends=True)
    edits={}
    for n in ast.walk(ast.parse(src)):
        if not isinstance(n,ast.BoolOp):
            continue
        for v in n.values:
            if not (isinstance(v,ast.Compare) or isinstance(n.op,ast.Or) and isinstance(v,ast.BoolOp) and isinstance(v.op,ast.And)):
                continue
            if v.lineno!=v.end_lineno:
                continue
            y=v.lineno-1
            a,b=v.col_offset-1,v.end_col_offset
            if lines[y][a:a+1]==b'(' and lines[y][b:b+1]==b')':
                edits.setdefault(y,set()).update((a,b))
    for i,cols in edits.items():
        lines[i]=bytes(b for j,b in enumerate(lines[i]) if j not in cols)
    return b''.join(lines).decode()


def literal(src):
    src=exp.once(src,"fr'(use )?{pay}","fr'([Uu]se )?{pay}")
    return exp.once(src,"str(spec.get('description')),re.I)","str(spec.get('description')))")


def trial():
    return literal(restrict(auth.quoted(tidy(exp.trial('Fs')))))


def require_currency(src):
    old="""            title=self.rows.get(sku,{}).get('title')
            if n==1 and isinstance(title,str) and title.lower()==item.name.lower() and self.unit_question"""
    new="""            row=self.rows.get(sku,{})
            if n==1 and len({str(x) for x in (self.money,row.get('currency')) if x})==1 and str(row.get('title') or '').lower()==item.name.lower() and self.unit_question"""
    src=exp.once(src,old,new)
    # Exact singleton equality with the extracted string already entails a textual answer.
    src=exp.once(src,'if answer is not None and obs in (dict(reply=words),','if obs in (dict(reply=words),')
    src=exp.once(src,"len(self.process)!=1 or self.process[0]['when']!='order':return False",
                 "[p['when'] for p in self.process]!=['order']:return False")
    assert src.count('explicit_stop')==2
    return src.replace('explicit_stop','stop_key')


if __name__=='__main__':
    data=require_currency(trial()).encode()
    compile(data,'agent.py','exec')
    print(len(data),sha256(data).hexdigest())
    assert len(data)<900000
    (Path(sys.argv[1])/'currency.py').write_bytes(data)
