"""Preserve the earlier challenge digest and explain every changed observation."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy28 import v,ARM,PIN
sys.path.insert(0,str(v.HERE.parent/'v15-build'))
import challenge as z
def run():
    keys=list(z.cases())
    ref=v.c.read(v.HERE.parent/'v16-plan/out/challenge.json')['arms']['PAVE']
    assert z.digest([keys,z.NOTICES,z.PRODUCT,z.DUTY,z.QUESTION])==v.c.read(v.HERE.parent/'v15-build/out/challenge.json')['lock']
    result={}
    for code in ('base','V','P','X','Y',ARM):
        a=z.load(v.write(code))
        a.time=z.Clock()
        rows=[z.Market(a,k).run() for k in keys]
        if code=='base':
            base=rows
            assert z.digest(rows)==ref['digest']
        delta={'/'.join(map(str,k)):dict(before=b,after=r) for k,b,r in zip(keys,base,rows,strict=True) if b!=r}
        result[code]=dict(sha256=a.source_digest,digest=z.digest(rows),changes=delta,n=len(rows))
    return result
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
