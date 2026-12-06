"""Check the exact second description quoted in review, absent from its cited output."""
import copy,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed'),'/tmp/oro-private-test-deps']
import h0
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=ROOT/'miners/03_mixed_adaptive/agent.py';before=h(source);records=[]
with tempfile.TemporaryDirectory(prefix='oro-r14-exact-description-') as temporary:
    raw=subprocess.check_output(['git','show','11fa34d:miners/03_mixed_adaptive/agent.py'],cwd=ROOT);p=Path(temporary)/'x0.py';p.write_bytes(raw);h0.hx0.VERSIONS['v16']=str(p)
    for version in ('v16','new'):
        for description in ['Add the given variant to the cart. Each call adds one unit.','Add a single variant to the cart. Each call adds one unit.']:
            world=h0.LimWorld('normal')
            for tool in world.tools:
                if tool['function']['name']=='add_to_cart':tool['function']['description']=description
            world,telemetry,_=h0.quiet_run(world,version,trigger=False,model_field='@title',real_search=False)
            records.append({'version':version,'source_sha256':h(p) if version=='v16' else before,'description':description,'bought':world.orders,'calls':world.calls})
assert before==h(source)
print(json.dumps({'command':[sys.executable,*sys.argv],'helper_sha256':h(__file__),'environment':{key:os.getenv(key) for key in ('ORO_PARITY_ARTIFACTS','PYTHONDONTWRITEBYTECODE','PYTHONPATH')},'source_before':before,'source_after':h(source),'stable':True,'records':records},indent=2))
