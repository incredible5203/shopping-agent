import sys, os, json
T='/work/_tensor/oro/private/oro/tests'; sys.path.insert(0,T); os.environ['ORO_PARITY_ARTIFACTS']='0'
from test_multi_r2_remediation import end
c=end.tf6_contract()
s=json.dumps(c); print('tf6 contract chars',len(s),'~tokens',len(s)//3.5)
s2=json.dumps(c,indent=2); print('pretty chars',len(s2),'~tokens',len(s2)//3.5)
sys.path.insert(0,'/work/_tensor/oro/public/oro')
import importlib.util
spec=importlib.util.spec_from_file_location('m0','/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py'); m=importlib.util.module_from_spec(spec); sys.modules['m0']=m; spec.loader.exec_module(m)
print('compile system prompt chars',len(m._COMPILE),'interpret prompt chars',len(m._INTERPRET),'relate',len(m._RELATE))
