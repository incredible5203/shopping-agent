"""Preserve the unmodified prefix assertion and report its observed differences."""
import json,sys,runpy,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy28 import v,ARM,PIN

def run(paid):
    api=runpy.run_path(str(v.HERE.parent/'v7-plan/prefixes.py'))
    path=v.write(ARM)
    with tempfile.TemporaryDirectory(dir=v.LAB) as folder,patch.object(api['v'],'write',lambda arm,tmp:path):
        try:
            api['exercise']('TAKLBNR',folder,paid)
        except AssertionError as error:
            assert error.args==(['approval','events_digest'],),error.args
            frame=error.__traceback__
            while frame.tb_next:frame=frame.tb_next
            assert frame.tb_frame.f_code==api['exercise'].__code__
            d=frame.tb_frame.f_locals
        else:
            raise AssertionError('Expected and must audit both historical mismatches')
    ref=d['ref']['integrated']
    result=d['result']
    assert d['identity']['sha256']==PIN and result.keys()==ref.keys()
    return dict(sha256=PIN,strict_pass=False,changed=d['changes'],history=d['traces'],
        original=api['old'].digest(ref),observed=api['old'].digest(result),
        preserved=sorted(k for k in result if result[k]==ref[k]),
        changes={k:dict(before=ref[k],after=result[k]) for k in d['changes']})

if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True))
