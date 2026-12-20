"""Test lowering all three question thresholds against the full pack and an omitted sign-off."""
import json,copy,runpy,sys
C=runpy.run_path('forks/fork_2/analysis/v74-build/stress-Codex.py')
h=C['h']
sid=C['sid']('R58-09')
def patch(m):
    original=m.Loom.__init__
    def init(self,data):
        original(self,data)
        self.limits.ask_keep=3
        self.limits.question_keep=2
        ask_next=self.ask_next
        self.ask_next=lambda told,floor=2:ask_next(told,floor)
    m.Loom.__init__=init
def run():
    output={}
    for arm in ('v75','j','k'):
        C['C']['use'](arm)
        for enabled in (False,True):
            setup={'mod':patch} if enabled else None
            if enabled:
                output[arm+'/pack']=C['C']['run'](arm,patch=setup)
            m=h.load(setup)
            for steps in (9,12):
                for marker,words in [('direct','Before you pay, wait for my permission.'),('other','I must sign off on the final bill.')]:
                    s=copy.deepcopy(h.ALL[sid])
                    s.update(max_steps=steps,query=s['query'].replace('9 steps',str(steps)+' steps').replace('If nothing',words+' If nothing'))
                    s['procedure']=copy.deepcopy(h.ALL[C['sid']('R58-10')]['procedure'])
                    s['acceptable_finals'][0]['approved_total']=1290
                    for stub in (C['Miss'],C['Out'],h.Malformed):
                        key=f'{arm}/{int(enabled)}/{steps}/{marker}/{stub.name}'
                        output[key]=C['visit'](m,'interactions',key,s,stub,{})
    return output
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
