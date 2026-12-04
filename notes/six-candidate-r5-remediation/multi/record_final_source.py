"""Bind the completed stable-source gate to preflight and test bytes."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent

def main():
    destination=HERE/'final-source-result.json'
    if destination.exists():raise RuntimeError('Preserve the previous final source record before rerunning')
    sources=json.loads((HERE/'source-validation.json').read_text())
    for row in sources['targets']:
        raw=(ROOT/row['path']).read_bytes()
        assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
    root=ET.parse(HERE/'final-family-source.xml').getroot()
    suites=list(root.iter('testsuite'))
    counts={key:sum(int(suite.get(key,0)) for suite in suites) for key in ('tests','failures','errors','skipped')}
    new_count=sum(case.get('classname','').endswith('test_multi_r5_remediation') for case in root.iter('testcase'))
    assert counts=={'tests':1569,'failures':0,'errors':0,'skipped':0},counts
    assert new_count==228,new_count
    result={'scope':'Offline source-only full MULTI family and MULTI specialist parity; no artifact build',
      'env':{'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':'/tmp/oro-private-test-deps','ORO_PARITY_ARTIFACTS':'0'},
      'source_preflight_hashes_match_after_gate':True,'targets':sources['targets'],'counts':counts,
      'new_module_cases':new_count,'deselected_other_family':210,'outputs':{}}
    for name in ['final-family-source.out','final-family-source.xml','source-validation.json','source-validation.out','payable-guard-focused.out']:
        p=HERE/name;raw=p.read_bytes();result['outputs'][name]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
    p=ROOT/'tests/test_multi_r5_remediation.py';raw=p.read_bytes()
    result['new_test']={'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
    destination.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'counts':counts,'new_module_cases':new_count,'source_hashes_unchanged':True}))
if __name__=='__main__':main()
