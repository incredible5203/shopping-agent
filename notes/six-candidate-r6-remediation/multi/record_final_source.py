"""Bind the completed read-only source gate to immutable input/output hashes."""
from pathlib import Path
import hashlib,json,re,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[3];H=Path(__file__).resolve().parent

def identity(path):
 raw=path.read_bytes();return {'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
def main():
 before=json.loads((H/'final-before.json').read_text())
 after={name:identity(R/name) for name in before}
 assert before==after,'The source gate inputs changed during execution'
 xml=ET.parse(H/'final-family-source.xml').getroot()
 suites=list(xml.iter('testsuite'))
 total=sum(int(s.get('tests',0)) for s in suites)
 failures=sum(int(s.get('failures',0)) for s in suites)
 errors=sum(int(s.get('errors',0)) for s in suites)
 skipped=sum(int(s.get('skipped',0)) for s in suites)
 assert failures==errors==skipped==0
 text=(H/'final-family-source.out').read_text()
 match=re.search(r'(\d+) passed(?:, (\d+) deselected)?',text)
 assert match and int(match[1])==total
 cases=list(xml.iter('testcase'))
 new=sum(c.get('classname','').endswith('test_multi_r6_remediation') for c in cases)
 paths=set((R/'tests').glob('test_multi*.py'))|{R/'tests/test_specialist_candidate_parity.py',R/'notes/review-evidence/wesley-probes/round7-5447b8e/multi/h7.py',R/'notes/review-evidence/wesley-probes/round12-6a2e845/heldout12.py'}
 inventory={str(p.relative_to(R)):identity(p) for p in sorted(paths)}
 (H/'final-after.json').write_text(json.dumps(after,indent=2)+'\n')
 (H/'final-input-inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
 result={'base':'cdfa78b','mode':'source','environment':{'ORO_PARITY_ARTIFACTS':'0','PYTHONPATH':'/tmp/oro-private-test-deps','PYTHONDONTWRITEBYTECODE':'1'},'command':"python3 -m pytest -q tests/test_multi*.py tests/test_specialist_candidate_parity.py -k 'not single_precision' --tb=short --junitxml=notes/six-candidate-r6-remediation/multi/final-family-source.xml -o junit_family=legacy",'tests':total,'passed':total,'failures':failures,'errors':errors,'skipped':skipped,'deselected':int(match[2] or 0),'new_r6_tests':new,'historical_tests':total-new,'inputs_unchanged_during_gate':True,'inputs':after,'outputs':{name:identity(H/name) for name in ['final-family-source.out','final-family-source.xml','source-validation.json','final-input-inventory.json']}}
 (H/'final-source-result.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
