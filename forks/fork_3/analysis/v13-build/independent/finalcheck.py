"""Check fresh effects and replacement behavior using the unchanged public proxy and oracle."""
from pathlib import Path
import argparse
import hashlib
import json
import compare
from final_cases import CASES, NEW_OPTIONS


def collect(path,digest):
    compare.OPTIONS.update(NEW_OPTIONS)
    compare.CASES,compare.EXTRA_CASES,compare.CONTROLS=CASES,(),()
    report=compare.compare(path,digest)
    report['sources'].update({p:hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()
                              for p in ('final_cases.py','finalcheck.py')})
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('agent',type=Path)
    parser.add_argument('sha256')
    args=parser.parse_args()
    report=collect(args.agent,args.sha256)
    Path(__file__).with_name('finalcheck-'+args.sha256+'.json').write_text(json.dumps(report,indent=2)+'\n')
