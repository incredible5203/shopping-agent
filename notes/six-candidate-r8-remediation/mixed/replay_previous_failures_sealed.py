"""Re-run every unchanged node which failed the intermediate unit gate."""
from pathlib import Path
import collections,hashlib,json,os,subprocess,sys,time,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
xml=OUT/'source-final-v3.xml';cases=[case for case in ET.parse(xml).getroot().iter('testcase') if case.find('failure') is not None or case.find('error') is not None]
nodes=[case.get('classname').replace('.','/')+'.py::'+case.get('name') for case in cases]
assert len(nodes)==126
paths=[ROOT/'implementations/mixed_adaptive'/name for name in ('agent.py','alternate.py')]+[ROOT/path for path in sorted({node.split('::')[0] for node in nodes})]+[xml,Path(__file__)]
def bind(path):
 data=path.read_bytes();return {'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
before=[bind(path) for path in paths];cmd=[sys.executable,'-m','pytest','-q','-p','no:cacheprovider',*nodes,'--junitxml='+str(OUT/'previous-failures-sealed.xml')]
env={**os.environ,'ORO_PARITY_ARTIFACTS':'0','PYTHONPATH':'/tmp/oro-private-test-deps','PYTHONDONTWRITEBYTECODE':'1'}
with (OUT/'previous-failures-sealed.invocation.json').open('x') as out:json.dump({'command':cmd,'inputs':before,'environment':{key:env[key] for key in ('ORO_PARITY_ARTIFACTS','PYTHONPATH','PYTHONDONTWRITEBYTECODE')}},out,indent=2);out.write('\n')
started=time.monotonic()
with (OUT/'previous-failures-sealed.out').open('x') as stdout,(OUT/'previous-failures-sealed.err').open('x') as stderr:result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=stdout,stderr=stderr)
after=[bind(path) for path in paths];suites=ET.parse(OUT/'previous-failures-sealed.xml').getroot();counts={key:sum(int(suite.get(key,'0')) for suite in suites.iter('testsuite')) for key in ('tests','failures','errors','skipped')}
groups=collections.Counter(case.get('classname')+'::'+case.get('name').split('[')[0] for case in cases)
record={'exit_code':result.returncode,'inputs_stable':before==after,'duration_seconds':round(time.monotonic()-started,3),'before':before,'after':after,'counts':counts,'old_failure_groups':dict(groups),'outputs':[bind(OUT/('previous-failures-sealed'+suffix)) for suffix in ('.xml','.out','.err')]}
with (OUT/'previous-failures-sealed.result.json').open('x') as out:json.dump(record,out,indent=2);out.write('\n')
print(json.dumps({'exit_code':result.returncode,'inputs_stable':before==after,'counts':counts}))
raise SystemExit(result.returncode or (0 if before==after else 2))
