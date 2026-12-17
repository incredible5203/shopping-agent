"""Expand only the shared permission expression and price-question matcher."""
import ast
import copy
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import v6_steps as steps


def assignment(tree,key):
    match,=[n.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and len(n.targets)==1
            and isinstance(n.targets[0],ast.Name) and n.targets[0].id==key]
    return match


def check():
    before=ast.parse(steps.exp.trial('v5'))
    after=ast.parse(steps.actual(steps.FILES[0]))

    def method(tree,name):
        node,=[f for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='CartGate'
               for f in c.body if isinstance(f,ast.FunctionDef) and f.name==name]
        return node

    original=method(before,'grants')
    current=method(after,'grants')
    helper=method(after,'unit_question')
    assert [a.arg for a in helper.args.args]==['self','question','item']
    ret,=helper.body
    assert isinstance(ret,ast.Return)
    amount=assignment(original,'amt')
    rule=assignment(after,'ORDER_PERMISSION')
    assert isinstance(rule,ast.Constant) and isinstance(amount,ast.Constant)

    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            if n.id=='ORDER_PERMISSION':
                return copy.deepcopy(rule)
            if n.id=='amt' and isinstance(n.ctx,ast.Load):
                return copy.deepcopy(amount)
            return n

        def visit_Call(self,n):
            if isinstance(n.func,ast.Attribute) and n.func.attr=='unit_question':
                assert ast.unparse(n)=='self.unit_question(question, item)'
                return copy.deepcopy(ret.value)
            return self.generic_visit(n)

    expand=Expand()
    assert ast.dump(expand.visit(original))==ast.dump(expand.visit(current))
    return dict(expanded_permission_and_question_match=True,sha256=steps.PIN,reference=steps.exp.layout.PIN)


if __name__=='__main__':
    print(json.dumps(check(),sort_keys=True,indent=2))
