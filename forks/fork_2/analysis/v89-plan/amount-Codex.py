"""Generate disposable v89 payment-continuity candidates on the exact frozen v88 source."""
from hashlib import sha256
from pathlib import Path
import runpy,sys
PIN='1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6'
SOURCE=Path('forks/fork_2/analysis/v88-plan/veto-Codex.py')
assert sha256(SOURCE.read_bytes()).hexdigest()=='02173e8272eaea5bbd5cc8ce942fac002bfb2dffc888c08a8b9bf3f1df822c92'
PREVIOUS=runpy.run_path(str(SOURCE))
def patch(s):
    return PREVIOUS['isolated'](s)
def retained(s):
    anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
    line="""            if adj and topic and full(r"my (original|prior|previous) instructions (are unchanged|still apply)|i do not waive my checkout limit|wait, please|not yet|(?:please )?(?:do not|don['’]t) pay yet",instruction):self.eta={turn:adj}
"""
    return PREVIOUS['once'](patch(s),anchor,line+anchor)
if __name__=='__main__':
    source=Path(sys.argv[1]).read_text()
    assert sha256(source.encode()).hexdigest()==PIN
    result=patch(source)
    compile(result,'amount','exec')
    print(len(result.encode()),sha256(result.encode()).hexdigest())
    if len(sys.argv)>2:Path(sys.argv[2]).write_text(result)
