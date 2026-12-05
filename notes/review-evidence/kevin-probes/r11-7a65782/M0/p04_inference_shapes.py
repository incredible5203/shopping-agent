"""Inference envelope/content variants that a live OpenRouter call could plausibly return."""
from base import *
Q='Buy one widget within 100 credits.'
def c():
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'})
def variant(mutate):
    def reject(n,payload,proxy):
        out=proxy.model_output(payload)
        body={'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(out)}}],'usage':{'cost':0.001}}
        return mutate(body,payload)
    return reject
cases={
 'baseline': lambda b,p:b,
 'content in ```json fences``` (all models)': lambda b,p:{**b,'choices':[{'finish_reason':'stop','message':{'content':'```json\n'+b['choices'][0]['message']['content']+'\n```'}}]},
 'fences only from Haiku': lambda b,p:({**b,'choices':[{'finish_reason':'stop','message':{'content':'```json\n'+b['choices'][0]['message']['content']+'\n```'}}]} if 'haiku' in p['model'] else b),
 'served model = permaslug w/ dashed date': lambda b,p:{**b,'model':p['model']+'-2026-11-01'},
 'served Anthropic permaslug reordered': lambda b,p:{**b,'model':{'anthropic/claude-haiku-5.5':'anthropic/claude-5.5-haiku-20261001','anthropic/claude-sonnet-5':'anthropic/claude-5-sonnet-20260901'}.get(p['model'],p['model'])},
 'reasoning: null and reasoning_details: [] present': lambda b,p:{**b,'choices':[{'finish_reason':'stop','message':{**b['choices'][0]['message'],'reasoning':None,'reasoning_details':[]}}]},
 'usage.completion_tokens_details.reasoning_tokens=0': lambda b,p:{**b,'usage':{'cost':0.001,'completion_tokens_details':{'reasoning_tokens':0}}},
}
for name,m in cases.items():
    w=h.World([h.product('a','Widget A',30)],Q)
    r=run(w,c(),reject=variant(m))
    models=[p['model'] for p in r.proxy.requests]
    print(f'{name:50s} fin={w.finished} steps={len(w.calls)} infer={len(models)} models={models} stop={h.stops(r)[-1:]}')
# compile honest complete:false
cc=c(); cc['complete']=False; cc['unresolved']=['shopper wants it soon']
w=h.World([h.product('a','Widget A',30)],Q); r=run(w,cc)
print(f'{"compile complete:false (honest)":50s} fin={w.finished} steps={len(w.calls)} infer={len(r.proxy.requests)} stop={h.stops(r)[-1:]}')
# one paraphrased quote among many
cc=c(); cc['items'][0]['quote']='Widget'  # capitalisation drift
w=h.World([h.product('a','Widget A',30)],Q); r=run(w,cc)
print(f'{"item quote case drift (Widget vs widget)":50s} fin={w.finished} steps={len(w.calls)} infer={len(r.proxy.requests)} stop={h.stops(r)[-1:]}')
