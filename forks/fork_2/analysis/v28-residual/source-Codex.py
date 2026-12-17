"""Reconstruct the analysis copies without editing a working or frozen artifact."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import ast,json,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN="47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08"
COMMIT="aabed4ce0a3d29106e601a9bbd2f9fd4124661c8"
read=lambda p:json.loads(p.read_bytes())
module=lambda name:runpy.run_path(str(HERE/(name+"-Codex.py")))
snapshot=lambda t:dict(sha256=sha256(t.encode()).hexdigest(),bytes=len(t.encode()),room=899999-len(t.encode()))
ANCHOR="        if stage == 'order' and self.gate_no and self.gate_no[0] == self.cart_revision()"
ZERO="""        if (stage=='order' and self.mandate=='hold' and not self.msg_limit and len(steps)==1
                and steps==self.order_approval_steps() and not self.total_steps(steps) and not steps[0].get('conditional')
                and self.approval_hold(steps) and not self.checkout_quote_pending and not self.checkout_pending):
            return self.code_gate(stage, steps, [])
"""


def gate(source,bad=False):
    assert source.count(ANCHOR)==1
    extra="        if stage=='order': return True, ''\n" if bad else ZERO
    return source.replace(ANCHOR,extra+ANCHOR)


def original():
    raw=subprocess.check_output(["git","show",COMMIT+":forks/fork_2/agent.py"],cwd=FORK)
    assert raw==subprocess.check_output(["git","show",COMMIT+":forks/fork_2/dist/agent.py"],cwd=FORK)
    assert sha256(raw).hexdigest()==PIN and len(raw)==893601
    frozen=read(HERE.parent/"v28-integration/source-Codex.json")["frozen"]
    assert snapshot((FORK/"agent_v27.py").read_text())==frozen
    return raw.decode()


def shape(s):
    t=ast.parse(s)
    fns={}; prompts=[]
    for cls in [t]+[n for n in t.body if isinstance(n,ast.ClassDef)]:
        for fn in cls.body:
            if isinstance(fn,ast.FunctionDef):
                name=getattr(cls,"name","module")+"."+fn.name
                fns[name]=ast.dump(fn)
                prompts.extend(ast.dump(n) for n in ast.walk(fn) if isinstance(n,ast.JoinedStr))
                fn.body=[]
    return ast.dump(t),prompts,fns


def generate(root):
    root.mkdir(exist_ok=False,parents=True)
    s=original()
    signature,prompts,bodies=shape(s)
    ops=dict(s=module("scope")["change"],p=module("price")["change"],r=module("reply")["change"],g=gate)
    allowed=dict(s={"Request.request_scope"},p={"Request.read_budget","Interview.note_reply"},
                 r={"Interview.note_reply"},g={"CartGate.gate"})
    def apply(seq):
        code=s
        for c in seq:code=ops[c](code)
        return code
    result={}
    for n in range(5):
        for seq in combinations(ops,n):
            name="".join(seq) or "base"
            text=apply(seq)
            assert text==apply(reversed(seq))
            sig,fmt,new=shape(text)
            assert sig==signature and fmt==prompts and new.keys()==bodies.keys()
            changes={k for k in new if new[k]!=bodies[k]}
            assert changes==set().union(*(allowed[c] for c in seq)),(name,changes)
            compile(text,"<trial>","exec")
            assert snapshot(text)["room"]>=0
            (root/(name+".py")).write_text(text)
            result[name]=dict(**snapshot(text),methods=sorted(changes))
    assert len({r["sha256"] for r in result.values()})==16
    return dict(control=COMMIT, frozen=snapshot((FORK/"agent_v27.py").read_text()),
                declarations=len(bodies),formatted_strings=len(prompts),reverse_equal=True,trials=result)


if __name__=="__main__":
    print(json.dumps(generate(Path(sys.argv[1])),indent=2))
