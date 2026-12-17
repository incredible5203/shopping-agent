"""Disposable alternative to the rejected Runtime method extraction.

Keep each expression live. No new cached keys, pricing defaults, checkout argument
schemas or redirects of mutations. Prove the result by substituting the exact
property bodies at every read and removing only the newly supplied definitions.
"""
import ast
from collections import Counter
import re
from hashlib import sha256
from pathlib import Path
import sys
import json

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import room

VIEWS=[
    ('by_measure',"self.brief.get('pick') in ('most', 'least')"),
    ('cheapest',"self.brief.get('pick') == 'cheapest'"),
    ('per_item',"self.brief.get('budget_scope') == 'each'"),
    ('active_lines',"[i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]"),
    ('open_tool',"self.roles.get('offer') or self.roles.get('open')"),
    ('live_needs',"{need for _, need in self.needs_now()}"),
    ('item_numbers',"list(range(1, len(self.items) + 1))"),
    ('cart_tool',"self.roles.get('cart')"),
    ('ordered_steps',"[p for p in self.process if p.get('when') == 'order']"),
    ('prior_edits',"getattr(self, 'hr_carted_ever', set())"),
]
FIELDS = "(self.schemas.get(tool) or {}).get('properties') or {}"
BUY = "_shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)"
LABEL = "str((self.rows.get(i) or {}).get(cat_key) or '')"
FUNCS = """def _fields(schemas, tool):
    return (schemas.get(tool) or {}).get('properties') or {}

def _checkout_fields(brief, schemas, buy, faults):
    return _shape(dict(brief.get('buy_args') or {}), schemas.get(buy), 'args', faults)

def _aisle(rows, i, cat_key):
    return str((rows.get(i) or {}).get(cat_key) or '')

"""


def factor(src,limit, *, early=False):
    assert 0<limit<=len(VIEWS)
    marker='class Runtime:\n'
    assert src.count(marker)==1
    additions=''
    counts={}
    assert not re.search(r'\b(?:_fields|_checkout_fields|_aisle)\b',src)
    helpers=FUNCS
    fields=list(VIEWS)
    if early:
        # Reconstruct the rejected live goal accessor, including its original namespace.
        fields.insert(2,('goal',"self.brief.get('pick')"))
        helpers=helpers.partition('def _aisle(')[0]
    else:
        counts['_aisle']=src.count(LABEL)
        src=src.replace(LABEL,'_aisle(self.rows, i, cat_key)')
    counts['_fields']=0
    for arg in ('name','tool','named_tool','cart'):
        full=FIELDS.replace('(tool)','('+arg+')')
        counts['_fields']+=src.count(full)
        src=src.replace(full,'_fields(self.schemas, '+arg+')')
    counts['_checkout_fields']=src.count(BUY)
    src=src.replace(BUY,'_checkout_fields(self.brief, self.schemas, buy, faults)')
    for name,expr in fields[:limit]:
        assert 'self.'+name not in src or not re.search(r'\bself\.'+name+r'\b',src),name
        assert 'def '+name+'(' not in src
        # A longer "a or b or c" is one Boolean expression and must remain intact.
        counts[name]=src.count(expr)-src.count(expr+' or ') if name=='open_tool' else src.count(expr)
        assert counts[name]>=4
        if name=='open_tool':
            src=re.sub(re.escape(expr)+r'(?! or )','self.'+name,src)
        else:
            src=src.replace(expr,'self.'+name)
        additions+=f'\n    @property\n    def {name}(self):\n        return {expr}\n'
    return src.replace(marker,helpers+marker+additions),counts


def prove(before,after,counts):
    tree=ast.parse(after)
    owner,=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Runtime']
    props={f.name:f for f in owner.body if isinstance(f,ast.FunctionDef) and f.name in counts}
    funcs={f.name:f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in counts}
    assert props.keys()|funcs.keys()==counts.keys()
    tree.body=[f for f in tree.body if f not in funcs.values()]
    owner.body=[f for f in owner.body if f not in props.values()]
    replacements=Counter()
    class Expand(ast.NodeTransformer):
        def visit_Call(self,n):
            if not isinstance(n.func,ast.Name) or n.func.id not in funcs:
                return self.generic_visit(n)
            f=funcs[n.func.id]
            assert not n.keywords and len(f.body)==1 and isinstance(f.body[0],ast.Return) and not f.decorator_list
            bindings={a.arg:b for a,b in zip(f.args.args,n.args,strict=True)}
            class Bind(ast.NodeTransformer):
                def visit_Name(self,n):
                    return bindings.get(n.id,n)
            replacements[f.name]+=1
            return Bind().visit(ast.parse(ast.unparse(f.body[0].value),mode='eval').body)
        def visit_Attribute(self,n):
            if n.attr not in props:
                return self.generic_visit(n)
            assert isinstance(n.ctx,ast.Load) and isinstance(n.value,ast.Name) and n.value.id=='self'
            f=props[n.attr]
            assert ast.unparse(f.args)=='self' and [ast.unparse(d) for d in f.decorator_list]==['property']
            assert len(f.body)==1 and isinstance(f.body[0],ast.Return)
            replacements[n.attr]+=1
            return f.body[0].value
    expanded=Expand().visit(tree)
    return replacements==counts and ast.dump(expanded)==ast.dump(ast.parse(before))


def measure():
    raw=room.V2.read_bytes()
    assert sha256(raw).hexdigest()==room.PIN
    src=raw.decode()
    data=[]
    for limit in range(1,len(VIEWS)+1):
        changed,counts=factor(src,limit)
        data.append(dict(through=VIEWS[limit-1][0],reads=counts[VIEWS[limit-1][0]],bytes=len(changed.encode()),
                         sha256=sha256(changed.encode()).hexdigest()))
    assert prove(src,changed,counts)
    wrong=changed.replace("return self.brief.get('budget_scope') == 'each'",
                          "return self.brief.get('budget_scope') != 'each'",1)
    assert not prove(src,wrong,counts)
    return dict(control=room.PIN,tiers=data,expanded_all=True,inverted_budget_caught=True)


if __name__=='__main__':
    print(json.dumps(measure(),indent=2))
