import sys, json, copy
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/M1')
exec(open('exp8b_cooperative.py').read().split('variants = {')[0])
import harness
harness.AGENT=harness.Path('/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py'); mod=load()
c=tf6_contract(); c["actions"][1]["records"]["variants"].update(price=["current_price"])
w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), reply_shape="reply_only", replies=["No preference."] * 4)
proxy, tel, hist = run(mod, w, brain_for(c,False))
s=summarize(w,tel,proxy)
for x in s['calls']: print(x)
print([t.get('event') for t in tel if t.get('event') not in ('inference',)][:60])
