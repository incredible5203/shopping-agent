"""Test stock proof separately from expiry of a grant when an authorized line is removed."""
from pathlib import Path
import ast,sys,json,hashlib
J=Path(__file__).resolve().parent
patterns=dict(SIGN_TAIL=r'(?: with [a-z]+: [\w-]+)?\. (wait for my approval|i must sign off first)\.?',
              SIGN_STEP=r'\. (wait for my (approval|permission)|i must sign off first)(\. |$)',
              NEG_CLAUSE=r"(?i)\b(?:and |but )?(?:(?:is|are|was|does) ?)?(?:not\b|n't)[^,.;]*")
def share(s):
    before=s
    anchor='class Interview:\n'
    assert s.count(anchor)==1
    head=''
    for name,value in patterns.items():
        quote='"' if "'"in value else "'"
        literal='r'+quote+value+quote
        assert s.count(literal)==2 and name not in s
        s=s.replace(literal,name)
        head+=name+'='+literal+'\n'
    result=s.replace(anchor,head+anchor)
    tree=ast.parse(result)
    tree.body=[n for n in tree.body if not (isinstance(n,ast.Assign)and isinstance(n.targets[0],ast.Name)and n.targets[0].id in patterns)]
    class Inline(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.Constant(patterns[n.id])if n.id in patterns else n
    assert ast.dump(Inline().visit(tree))==ast.dump(ast.parse(before))
    return result
def guard(s):
    anchor='        if self.failed_edits and _n(lines)<_n(self.items):'
    assert s.count(anchor)==1
    return s.replace(anchor,"        if self.cancelled_order and not all(self.review_available(i,n)for i,n in lines.items()):return UNPROVEN\n"+anchor)
def expire(s):
    anchor='        if target!=self.cart_lines:self.checkout_permission=None'
    assert s.count(anchor)==1
    return s.replace(anchor,"        if _ga(self,'renewed',-1)==self.msg_used and self.cart_lines.keys()-target.keys():self.renewed=-1\n"+anchor)
def sha(b):return hashlib.sha256(b).hexdigest()
def build(q,out):
    meta=json.loads((q/'meta.json').read_bytes())
    original=(q/'arms/selected.py').read_bytes()
    assert sha(original)==meta['selected']['sha256']==json.loads((J.parent/'v121-plan/decision-Codex.json').read_text())['proposal']['sha256']
    (out/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    split=share(original.decode())
    for arm in [*meta,'shared','planned','stock']:
        b=expire(split).encode() if arm=='selected'else guard(split).encode() if arm=='stock'else split.encode()if arm=='shared'else original if arm=='planned'else(q/f'arms/{arm}.py').read_bytes()
        compile(b,arm,'exec')
        (out/f'arms/{arm}.py').write_bytes(b)
        records[arm]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        print(arm,records[arm],flush=True)
    assert records['selected']['room']>=0
    (out/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
    (out/'choice.json').write_text('"selected"\n')
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
