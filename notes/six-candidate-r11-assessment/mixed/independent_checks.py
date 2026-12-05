"""Fresh source/control typed-property checks and native honest membership labels."""
import hashlib,importlib.util,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P
BASE='91307180f1887677429de67a94ae1bb53b814b59'
rows=[]
with tempfile.TemporaryDirectory(prefix='oro-r11-led-control-') as tmp:
 for name,filename in [('X0','agent.py'),('X1','alternate.py')]:
  source=ROOT/'implementations/mixed_adaptive'/filename
  blob=subprocess.check_output(['git','show',BASE+':implementations/mixed_adaptive/'+filename],cwd=ROOT)
  control=Path(tmp)/filename;control.write_bytes(blob)
  for version,path in [('control',control),('current',source)]:
   for text in ['Go for LED on that one.','I want an LED type.','Go for LED on that one. Include a cable.']:
    r=P.hidden(path,name,text,typed=True)
    row={'group':'property','candidate':name,'version':version,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source':text,**r}
    rows.append(row);print(json.dumps({k:row[k] for k in ['group','candidate','version','source','bought','questions','error']},ensure_ascii=False),flush=True)
# Isolate Kevin's membership-label premise in its own import namespace.
for key in ['common','model','worlds']:sys.modules.pop(key,None)
sys.path.insert(0,str(ROOT/'notes/review-evidence/kevin-probes/r11-7a65782/X1'))
from common import load,run
from worlds import RealTF6World
import model as M
for reply in ['Correct.','Exactly.','Yes, exactly.','Yes, that works.']:
 class Honest(M.IdealModel):
  def propose(self,snapshot,request):
   out=super().propose(snapshot,request)
   for record in out.get('responses',[]):
    for piece in record['pieces']:piece['type']='yes'
   return out
 m=load();w=RealTF6World('normal',shopper=lambda text,r=reply:r)
 _,_,_=run(m,w,Honest(w,'plain'))
 state=m._captured[-1]
 row={'group':'membership_actual_yes','source':reply,'orders':w.orders,'questions':w.messages,'pending':state.pending,'membership':repr(state.membership),'diagnostics':state.diagnostics}
 rows.append(row);print(json.dumps(row,ensure_ascii=False,default=str),flush=True)
(HERE/'independent-results.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2,default=str)+'\n')
