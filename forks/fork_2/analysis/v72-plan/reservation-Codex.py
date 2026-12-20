"""Check the exact proposed reservation predicates against independent eligibility tables."""
from pathlib import Path
from types import SimpleNamespace
from itertools import product
from hashlib import sha256
from collections import Counter
import ast,re,sys,json

def main(file):
    assert sha256(file.read_bytes()).hexdigest()=="028fd8658e53e8b7ee273281db3626a3780da80f5a29fadd4e35a826ca97c2a8"
    source=ast.parse(file.read_text())
    checks={}
    for node in ast.walk(source):
        if not isinstance(node,ast.If):continue
        for line in node.body:
            if not isinstance(line,ast.Assign):continue
            if ast.unparse(line.targets[0])=="self.personal_stop":checks["read"]=compile(ast.Expression(node.test),"<reply>","eval")
            if ast.unparse(line.targets[0])=="hold" and ast.unparse(line.value)=="'Payment refused'" and "personal_stop" in ast.unparse(node.test):
                checks["end"]=compile(ast.Expression(node.test),"<checkout>","eval")
    assert set(checks)=={"read","end"}
    choices=(False,True)
    result=Counter()
    ep=SimpleNamespace(msg_limit=2,env=SimpleNamespace())
    texts=("i will pay myself","please do not pay yet","yes, but do not pay yet","don't pay yet",
           'write "i will pay myself" on my tag',"i will pay myself. actually, please pay now","pay now","i approve")
    for direct,approval,used,count,condition,i in product(choices,choices,(1,2),range(3),choices,range(len(texts))):
        ep.msg_used,ep.process=used,[dict(conditional=condition)]*count
        expected=direct and approval and used==2 and count==1 and not condition and i<4
        actual=eval(checks["read"],dict(self=ep,re=re,direct=direct,approval=approval,instruction=texts[i]))
        assert bool(actual)==expected
        result.update(read=1,reservations=int(expected))
    ep.msg_used=2
    for reason,scope,marker,same,*pending in product(("Payment withheld","Conditional payment not verified","Price limit","Shopping cancelled",""),
                 ("hold","stop",""),(None,(1,"a"),(2,"a")),choices,*([choices]*4)):
        ep.mandate,ep.personal_stop=scope,marker
        ep.pending_write,ep.checkout_pending,ep.checkout_quote_pending,ep.env.kept=pending
        calls=[]
        def context():
            calls.append(1)
            return "a" if same else "b"
        ep.approval_context=context
        actual=eval(checks["end"],dict(self=ep,hold=reason))
        expected=reason in ("Payment withheld","Conditional payment not verified") and scope=="hold" and marker==(2,"a") and same and not any(pending)
        assert bool(actual)==expected
        assert not any(pending) or not calls
        result.update(end=1,recognized=int(expected))
    return result
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
