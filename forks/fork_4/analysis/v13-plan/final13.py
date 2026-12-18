"""Re-run the cross-checks with the narrow first-delivery extension on the chosen core."""
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import anatomy13 as plan
from anatomy13 import ARM, FINAL, FINAL_PIN, v


def run(op,paid):
    path=v.write(FINAL)
    assert v.c.info(path.read_text())['sha256']==FINAL_PIN
    if op=='intersections':
        import intersections as cross
        with patch.object(cross.p,'v',v):
            return cross.run([ARM,FINAL])
    if op=='interface':
        import interface13 as face
        result={}
        for arm in (ARM+'T',FINAL):
            rows=face.matrix(v.write(arm))
            result[arm]=dict(digest=face.d.digest(list(rows.values())),n=len(rows),
                             **v.c.info(v.variant(arm)))
            if arm==ARM+'T':
                prior=rows
            else:
                assert prior==rows
        return dict(matrix=result,historical=face.recorded(path,paid))
    if op=='cases':
        import authority as test
        checks={}
        for arm in (ARM,FINAL):
            a=test.f.load(v.write(arm))
            checks[arm]=dict(gaps=test.gaps(a),money=test.d.digest(list(test.money(a).values())))
        assert checks[ARM]==checks[FINAL]
        return dict(gaps=test.d.digest(checks[FINAL]['gaps']),money=checks[FINAL]['money'],sha256=FINAL_PIN)
    with patch.multiple(plan,ARM=FINAL,PIN=FINAL_PIN):
        import carried
        return carried.run(op,paid)


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),sort_keys=True,indent=2))
