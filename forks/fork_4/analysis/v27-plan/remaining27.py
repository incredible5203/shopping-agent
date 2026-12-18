"""Preserve each remaining graded error by capability. Suites are deliberately not pooled."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from split27 import v,SELECT,ARM,TARGET
import probe27
def run():
    report={}
    for path in sorted((v.HERE/'out').glob('*.json')):
        d=v.c.read(path)
        if path.stem.startswith(('scope27','fresh27','post27')) or ARM not in d or 'totals' not in d[ARM]:continue
        name=path.stem
        control=probe27.original(name)
        for k,r in d[ARM]['changes'].items():
            if name=='build-grants':continue
            control[k]=r
        expected=d['base' if name=='build-grants' else ARM]['totals']
        wrong=sorted(k for k,r in control.items() if r.get('wrong'))
        assert len(wrong)==expected.get('wrong',0),(name,len(wrong),expected)
        report[name]=dict(error_ids=wrong,counts=expected)
    return dict(sha256=TARGET,panels=report)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
