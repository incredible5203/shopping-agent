"""Reproduce the unsuccessful review and refusal experiments in a separate scratch tree."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
decline = runpy.run_path(str(HERE/'decline_trial.py'))['patch']
decision = runpy.run_path(str(HERE/'entitlement.py'))['patch']
PINS = {
    'original': '1156203b55087ef6495995e627eb9286bef8bfe87a25eb7ad37a5c2cbf00052a',
    'terms': '46db3e7ce8ceff64b264d872f99b2747a79cd5f12bf7ec3bc61da3f65acdf9b3',
    'conditional': 'dd5ba356e3477cb10be4eb4f53f71a93f68a84dbe5334cd543d4dd5a8e9d49dd',
    'decision': 'f0bcb507183c050af581c7b07f83e073d457b46c747dbab393d51087aa1594b3'
}


def invalidate(src):
    marker = '        return [sorted((limits or {}).items(),key=str),parts,changed] if limits or parts or changed else []'
    assert src.count(marker)==1
    return src.replace(marker, """        blocked = sorted(self.depleted) if self.incidents else []
        return [sorted((limits or {}).items(),key=str),parts,changed,blocked] if limits or parts or changed or blocked else []""")


def make(matrix, dest):
    assert not dest.resolve().is_relative_to(HERE.parents[1])
    read = lambda k:(matrix/k/'agent.py').read_text()
    original = invalidate(read('ABCTRF'))
    variants=dict(original=original, without_stock_edit=invalidate(read('ABCTF')), decline=decline(original),
                  terms=decline(original,False,True), conditional=decline(original,False,True,False),
                  decision=decision(original),noF=decision(read('ABCTR')))
    for name,src in variants.items():
        data=src.encode()
        sha=sha256(data).hexdigest()
        assert len(data)<900000 and sha==PINS.get(name,sha)
        compile(src,name,'exec')
        path=dest/name/'agent.py'
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:
            f.write(data)
        print(name,len(data),sha)


if __name__=='__main__':
    assert __debug__
    make(*map(Path,sys.argv[1:]))
