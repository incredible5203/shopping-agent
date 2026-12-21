"""Use the existing controls unchanged, routing new captures into this review only."""
from pathlib import Path
from hashlib import sha256
import sys,json
here=Path(__file__).resolve().parent
P=here.parent
pin='cb5cc75c338683b174f90f2c8bf77f1965cb3178d4690e59071d1851da3ee197'
if __name__=='__main__':
    mode=sys.argv.pop(1)
    original=P/(mode+'-Codex.py')
    q=Path(sys.argv[1])
    assert sha256((q/'arms/scoped.py').read_bytes()).hexdigest()==json.loads((q/'meta.json').read_bytes())['scoped']['sha256']==pin
    code=original.read_text()
    if mode in ('full','screen'):
        assert sys.argv[2]=='scoped'
        key="J/f'"+mode+"-{arm}"
        assert code.count(key)==2
        code=code.replace(key,"here/f'"+mode+"-{arm}")
    elif mode in ('compat','sellers','legacy'):
        code=code.replace('inscribed','scoped').replace('d17e6cdc6c4fca43f3dad1e4778c1c0b6d87eaee002b21232088328d41a834ef',pin)
        for stem in ('products','sellers'):
            code=code.replace("J/'"+stem+"-Codex.json'","here/'"+stem+"-Codex.json'")
    else:raise ValueError(mode)
    __file__=str(original)
    exec(compile(code,str(original),'exec'),globals())
