"""Kevin's M1 TF6 harness (TFWorld: search {action,results} + 'returned' added; no total/complete) and Kevin's
tf6_contract (fallback tiers [model,color]->[model]->[]), for BOTH agents (M0 gets per-variant relate as in the
team's own r11 TF6 test). Message observation shapes: reply_only and the recorded sent_only {"sent": true}."""
import sys, json, copy, importlib.util
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/M1')
from harness import TFWorld, run, summarize, policy, ideal_relate
from tf6_contract import tf6_contract, TF6_PRODUCTS
AG = {'M0': '/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py',
      'M1': '/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py'}
def load(p):
    spec = importlib.util.spec_from_file_location('tfm1_%d' % len(sys.modules), p)
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); return m
pv = policy('TF6-recovery-200000.json')
class W(TFWorld):
    def handle(self, name, a):
        out = super().handle(name, a)
        if name in ('search', 'filter') and not self.exhaustive: out['returned'] = len(out['results'])
        return out
def brain_for(agent):
    def brain(purpose, ctx, req):
        if purpose == 'compile': return tf6_contract()
        if purpose == 'relate':
            out = ideal_relate(ctx)
            if agent == 'M0':
                raw = ctx['observation']
                for v in raw.get('variants', []):
                    child = ideal_relate({**ctx, 'observation': {**raw, **v}})
                    for k in ('meanings', 'values'): out[k].extend(child[k])
            return out
        r = ctx.get('reply'); txt = r.get('reply') if isinstance(r, dict) else r
        if ctx.get('kind') == 'preference':
            if isinstance(txt, str):
                return {'reply': {'answer': 'unknown', 'quote': txt}, 'clarification': {'status': 'no_preference', 'quote': txt}, 'revisions': [], 'unresolved': [], 'clauses': []}
            return {'reply': {'answer': 'unknown', 'quote': ''}, 'clarification': {'status': 'unknown', 'quote': ''}, 'revisions': [], 'unresolved': [], 'clauses': []}
        return {'reply': {'answer': 'yes' if isinstance(txt, str) and txt.lower().startswith('yes') else 'unknown', 'quote': txt if isinstance(txt, str) else ''}, 'revisions': [], 'unresolved': [], 'clauses': []}
    return brain
for agent in ('M0', 'M1'):
    for scen in ('normal', 'stockout', 'red_oos'):
        for shape in ('reply_only', 'sent_only'):
            prods = copy.deepcopy(TF6_PRODUCTS)
            if scen == 'red_oos': prods[0]['variants'][0]['in_stock'] = False
            w = W(pv, prods, reply_shape=shape, replies=['No preference.'] * 5, stockout_on_add={'s-red'} if scen == 'stockout' else ())
            try:
                proxy, tel, hist = run(load(AG[agent]), w, brain_for(agent)); s = summarize(w, tel, proxy); err = None
            except Exception as e:
                s = {'orders': w.orders, 'calls': [c['name'] for c in w.calls], 'blocked': [], 'messages': w.messages}; err = repr(e)[:150]
            print(f"{agent} {scen:8s} msg={shape:10s} -> orders={[o['sku'] for o in s['orders']]} steps={len(s['calls'])} blocked={s['blocked'][-2:]} err={err}")
            print('      calls=', [x.split(':')[0] for x in s['calls']])
            if s['messages']: print('      msgs=', [m[:110] for m in s['messages']])
