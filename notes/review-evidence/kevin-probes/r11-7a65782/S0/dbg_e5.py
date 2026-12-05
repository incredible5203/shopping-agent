import s2_tf5 as T
from harness import load_agent
agent = load_agent()
w = T.world("Up to 12599 PHP."); m = T.TF5Model(w, T.contract(partial=True, global_=False))
agent.ProxyClient = lambda **kw: m
ev=[]
fsm = agent.VerificationFSM(w.episode(), agent.InferenceModelPolicy(), ev)
fsm.run()
print("budget", fsm.rules.get("budget"), fsm.rules.get("budget_strict"), "preds", fsm.money_predicates)
for k,l in fsm.listings.items():
    item = fsm.items["1"]
    print(k, l.price, l.currency, l.stock, l.attributes, fsm.check(item,l), fsm.total([(item,l,1)]), fsm.objective_key([(item,l,1)]))
print("options", [(r, [(i["id"], p.key) for i,p,_ in lines]) for r,lines in fsm.proposals(allow_member_unknown=True)])
print("pending", fsm.pending)
print([ (e.get('event'), e.get('reason')) for e in ev if e.get('event') in ('blocked',)])
