"""Count original v96 wrong results only after verifying full equality to the study rows by panel."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,hashlib
J=Path(__file__).resolve().parent
P=J.parent/'v96-plan'
H=J.parent/'v96-build'
read=lambda f:json.loads(f.read_bytes())
def review():
    physical=read(H/'physical-Codex.json')
    info=read(P/'overlap-Codex.json')
    decision=read(P/'decision-Codex.json')
    archive=(P/'overlap-Codex.json.xz').read_bytes()
    assert info['archive']==hashlib.sha256(archive).hexdigest()
    assert info['trial']==read(J.parent.parent/'agent_v96.json')['artifact']['sha256']
    old=json.loads(lzma.decompress(archive))
    classes={}
    by_panel={}
    for n,obj in sorted(old.items()):
        r=physical['panels'][n]
        plan=decision['results'][n]
        assert r['inputs']==plan['inputs']and r['observed']==plan['target']and not plan['changes']
        counts=by_panel[n]=Counter()
        for k,t in obj['cases'].items():
            if t['trial']=='correct':continue
            assert t['trial']==t['group']
            counts[t['trial']]+=1
            cases=classes.setdefault(t['trial'],Counter())
            cases[n+'/'+t['script']]+=1
        assert sum(counts.values())==r['visits']-r['outcomes']['correct']
    total={k:sum(c.values())for k,c in classes.items()}
    assert total==dict(payment_only=908,payment_other_write=8,edit_only=96,edit_payment=368,tracking=32,miss=144,retry=8)
    assert sum(total.values())==1564
    return dict(frozen=info['trial'],totals=total,panels=by_panel,histories=classes)
if __name__=='__main__':
    dst=J/'residual-Codex.json'
    data=review()
    if '--check'not in sys.argv:dst.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    assert read(dst)==data
    print(data['totals'])
