import json,sys
sys.path[:0]=['tests','notes/wesley-six-candidate-r4-assessment/mixed']
from test_mixed_r4_remediation import P
from test_mixed_r3_remediation import target
for filename,name in [('agent.py','X0'),('alternate.py','X1')]:
 for text,no_pref in [('LED please. I want a battery.',False),('No preference at all. I want a battery.',True)]:
  print(json.dumps({'file':filename,'text':text,'result':P.hidden(target(filename),name,text,typed=True,no_pref=no_pref)}))
