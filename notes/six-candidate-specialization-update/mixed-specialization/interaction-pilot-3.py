import copy,json,sys,tempfile,subprocess,re
from pathlib import Path
sys.path.insert(0,'/work/_tensor/oro/private/oro/tests')
import pytest
import test_mixed_specialization_policy as p

class InteractingWorld(p.QuestionWorld):
 def __init__(self,noise='a_noise',need='z_need',second='zz_need',hidden='varying',questions=3):
  super().__init__(noise,need,hidden=hidden,questions=questions);self.second=second
  self.rows={key:p.record(id=key,title=color+' item '+key,price=price,in_stock=5,currency='credits',attributes={'color':color,noise:flat,need:first,second:last}) for key,color,price,flat,first,last in [('a','red',20,'same','left','low'),('c','blue',10,'other','left','low'),('b','red',25,'same','right','low'),('d','red',35,'same','right','high'),('e','red',22,'same','left','high')]}
 def respond(self,envelope):
  action=envelope['action'];message=action['args'].get('message','')
  field=next((field for field in (self.noise,self.need,self.second) if re.search(r'(?<!\w)'+re.escape(field.replace('_',' '))+r'(?!\w)',message)),None)
  if action['name']=='AskShopper' and field and not message.startswith(('May I buy','Buy ')):
   self.calls.append(copy.deepcopy(action));step=len(self.calls)
   desired={self.need:'right',self.second:'high'} if self.hidden=='varying' else {self.noise:'other',self.need:'right'}
   value=desired.get(field,'No preference.')
   self.property_replies.append((field,value,step));self.responses.append({'observation':value if value=='No preference.' else 'I need '+value+'.','finished':False})
   return self.responses[-1]
  return super().respond(envelope)
 def hidden_score(self):return int(self.bought==['d']) if self.hidden=='varying' else int(self.finished and not self.bought)

result=[]
with tempfile.TemporaryDirectory() as folder:
 path=Path(folder)/'control.py';path.write_bytes(subprocess.check_output(['git','show',p.COMMON+':implementations/mixed_adaptive/agent.py'],cwd=p.BASE))
 modules={'common':p.load(path,'interaction_common'),'target':p.load(p.target('agent.py'),'interaction_target')}
 for fields in [('a_noise','y_first','z_second'),('z_noise','a_first','b_second')]:
  for hidden in ['varying','constant']:
   for questions in [3,5]:
    for label,module in modules.items():
     w=InteractingWorld(*fields,hidden=hidden,questions=questions);events=[];patch=pytest.MonkeyPatch();patch.setattr(module,'ProxyClient',lambda **kwargs:p.ScriptedProxy(w))
     try:module.run_episode(w.episode(),telemetry=events)
     finally:patch.undo()
     result.append({'fields':fields,'hidden':hidden,'questions':questions,'version':label,'score':w.hidden_score(),'finished':w.finished,'bought':w.bought,'answers':w.property_replies,'actions':w.calls,'runtime_questions':[e for e in events if e['event']=='observed_question']})
Path('/tmp/oro-mixed-interacting-prepare-v3.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
for row in result:print(row['fields'],row['hidden'],row['questions'],row['version'],row['score'],row['finished'],row['bought'],row['answers'])
