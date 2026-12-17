"""Factor repeated expressions in disposable v2 copies, then prove expansion gives the input AST."""
import ast
from collections import Counter
import re
from hashlib import sha256
from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = '8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846'
V2 = FORK/'agent_v2.py'

# Each template is a pure lookup or a fresh construction. Preserve faults as the caller's own list.
SPECS = [
    ('tool_fields', 'tool', "(self.schemas.get(tool) or {}).get('properties') or {}",
     ['name','tool','named_tool','cart']),
    ('checkout_args', 'buy, faults', "_shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)", [None]),
    ('each_budget', '', "self.brief.get('budget_scope') == 'each'", [None]),
    ('aisle_value', 'i, cat_key', "str((self.rows.get(i) or {}).get(cat_key) or '')", [None]),
    ('pick_goal', '', "self.brief.get('pick')", [None]),
    ('item_numbers', '', 'list(range(1, len(self.items) + 1))', [None]),
    ('row_facts', 'ident', '_fact_block(self.full.get(ident) or {}) or {}', [None]),
    ('live_needs', '', '{need for _, need in self.needs_now()}', [None]),
]


def factor(src, limit):
    assert 0 < limit <= len(SPECS)
    marker = 'class Runtime:\n'
    assert src.count(marker)==1
    helpers = ''
    counts = {}
    for name,args,expr,variants in SPECS[:limit]:
        assert not re.search(r'\b'+name+r'\b',src)
        helpers += f'\n    def {name}(self{", " if args else ""}{args}):\n        return {expr}\n'
        count = 0
        for variant in variants:
            old = expr if variant is None else expr.replace('(tool)', '('+variant+')')
            new = f'self.{name}({variant or args})'
            count += src.count(old)
            src = src.replace(old,new)
        assert count >= 5
        counts[name] = count
    return src.replace(marker,marker+helpers), counts


def prove(before,after,counts):
    tree = ast.parse(after)
    owner, = [c for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='Runtime']
    definitions = {f.name:f for f in owner.body if isinstance(f,ast.FunctionDef) and f.name in counts}
    assert definitions.keys()==counts.keys()
    owner.body = [f for f in owner.body if f not in definitions.values()]
    replacements = Counter()

    class Expand(ast.NodeTransformer):
        def visit_Call(self,n):
            n = self.generic_visit(n)
            if not isinstance(n.func,ast.Attribute) or n.func.attr not in definitions:
                return n
            f = definitions[n.func.attr]
            assert ast.unparse(n.func.value)=='self' and len(f.body)==1 and isinstance(f.body[0],ast.Return)
            assert not n.keywords and all(isinstance(a,ast.Name) for a in n.args)
            bindings = {a.arg:b for a,b in zip(f.args.args[1:],n.args,strict=True)}
            class Bind(ast.NodeTransformer):
                def visit_Name(self,v):
                    return bindings.get(v.id,v)
            replacements[f.name] += 1
            return Bind().visit(ast.parse(ast.unparse(f.body[0].value), mode='eval').body)
    expanded = Expand().visit(tree)
    return replacements==counts and ast.dump(expanded)==ast.dump(ast.parse(before))


def measure():
    raw = V2.read_bytes()
    assert sha256(raw).hexdigest()==PIN
    src = raw.decode()
    data = []
    for limit in range(1,len(SPECS)+1):
        changed,counts = factor(src,limit)
        assert prove(src, changed, counts)
        data.append(dict(through=SPECS[limit-1][0],calls=counts[SPECS[limit-1][0]],bytes=len(changed.encode()),
                         sha256=sha256(changed.encode()).hexdigest()))
    bad = changed.replace("return self.brief.get('budget_scope') == 'each'",
                          "return self.brief.get('budget_scope') != 'each'",1)
    assert not prove(src, bad, counts)
    return dict(control=PIN,tiers=data,expanded_ast_identical=True,inverted_budget_caught=True)


if __name__=='__main__':
    print(json.dumps(measure(),indent=2))
