from base import *
import traceback
Q='Buy one red widget within 100 credits.'
def c():
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'},
        predicates=[{'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':True,'quote':'red widget'}])
w=h.World([h.product('a','Widget A',30,color='red'),h.product('b','Widget B',40,colour='red')],Q)
cnt={'n':0}
def reject(n,payload,proxy):
    if proxy.purpose(payload)=='relate':
        cnt['n']+=1
        if cnt['n'] in (2,3):
            return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':'not json'}}],'usage':{'cost':0.001}}
    return NotImplemented
orig_load=h.load
def load(agent):
    m=orig_load(agent)
    inf=m.OptimizerEpisode.infer
    def wrapped(self,purpose,data,validator=None):
        try: return inf(self,purpose,data,validator)
        except Exception as e:
            print('INFER RAISED',purpose,e); traceback.print_stack(limit=4); raise
    m.OptimizerEpisode.infer=wrapped
    return m
h.load=load
r=run(w,c(),reject=reject)
print([x['name']+str(x['args']) for x in w.calls])
