"""Narrow fresh nominal/recovery and malformed-envelope contrary controls."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
folder=ROOT/'notes/review-evidence/wesley-probes/round18-4ff492d/mixed'
spec=importlib.util.spec_from_file_location('r12_r18_recovery',folder/'r18_x3_recovery.py');X=importlib.util.module_from_spec(spec);sys.modules[spec.name]=X;spec.loader.exec_module(X)
original_follow=X.follow
for name in ['X0','X1']:
    for mode in ['yes','insist']:
        X.follow=(lambda message,run,clause,answers:('Yes.',[('Yes','accept')])) if mode=='yes' else (lambda message,run,clause,answers:('Yes.',[('Yes','accept')]) if message.startswith('May I buy') else ('No.',[('No','reject')]))
        for first in X.H18.PREPOSED:
            result=X.cart(X.targets[name],name,first,[(first,'accept')],'adversarial','')
            print(json.dumps({'control':'fresh-preposed','candidate':name,'mode':mode,'first':first,**result},ensure_ascii=False),flush=True)
    X.follow=original_follow
    text,parts=next(row for row in X.H18.APPROVE if row[0].startswith('Good pick'))
    result=X.cart(X.targets[name],name,text,[(q,'accept' if role=='answer' else role) for q,role in X.C.covering(text,parts)],'approve','')
    print(json.dumps({'control':'natural-appraisal-recovery','candidate':name,'first':text,**result},ensure_ascii=False),flush=True)

sys.path.insert(0,str(ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/x1new'))
# The earlier recovery imports use independent adapter module names. h imports
# Kevin's native X1 stub and never calls an actual provider.
import h
h.VERSIONS['v12']=HERE/'controls/x1_v12.py'
os.environ['ORO_MINER_MODEL_PIN']='anthropic/claude-haiku-5.5'
for version in ['v12','v13']:
    for malformed in [False,True]:
        module=h.load(version);policies=[];base=module.InferenceModelPolicy.__init__
        def init(self):base(self);policies.append(self)
        module.InferenceModelPolicy.__init__=init
        class Proxy:
            timeout=40
            requests=[]
            def post_verbose(self,path,json_data=None):
                assert path=='/inference/chat/completions'
                self.requests.append(copy.deepcopy(json_data))
                return SimpleNamespace(error=None,data={'model':json_data['model'],'usage':{'cost':0.001,'completion_tokens_details':{'reasoning_tokens':1}},'choices':[{'message':None if malformed else {'content':'{}'}}]})
        proxy=Proxy();module.ProxyClient=lambda **kwargs:proxy
        events=[];history=module.run_episode(h.RealTF6World('normal').episode(),telemetry=events)
        policy=policies[-1]
        print(json.dumps({'control':'inference-envelope-before-policy','version':version,'malformed':malformed,'requests':len(proxy.requests),'disabled':sorted(policy.disabled),'recorded_cost':str(policy.cost),'unknown_cost':policy.unknown_cost,'environment_calls':len(history)},ensure_ascii=False),flush=True)
