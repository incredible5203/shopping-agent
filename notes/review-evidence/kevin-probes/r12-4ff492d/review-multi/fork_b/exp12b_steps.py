"""exp12b: Kevin's exp12 (TF6 normal + approval duty, public search shape, M1 harness)
with a CONTENT-AWARE shopper: 'No preference.' only to preference questions, 'Yes.' otherwise.
Runs M1 (Kevin's original brain) and M0 (team test brain: per-variant relate). Sweeps max_steps."""
import sys, json, copy, importlib.util
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/M1')
from harness import TFWorld, run, summarize, policy, ideal_relate
from tf6_contract import tf6_contract, TF6_PRODUCTS
AG = {'M0': '/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py',
      'M1': '/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py'}
def load(p):
    spec = importlib.util.spec_from_file_location('e12b_%d' % len(sys.modules), p)
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); return m
pv = policy('TF6-recovery-200000.json')
Q = pv['query'] + ' Ask for my approval before ordering.'
c = tf6_contract()
c['duties'] = [{'key': 'approve', 'kind': 'approval', 'quote': 'Ask for my approval before ordering', 'action': {'tool': 'message', 'args': {'content': 'May I order?'}}, 'depends_on': [], 'repeat_on_change': True}]
def text_of(r):
    return r.get('reply') if isinstance(r, dict) else r
def brain_for(agent):
    def brain(purpose, ctx, req):
        if purpose == 'compile': return copy.deepcopy(c)
        if purpose == 'relate':
            out = ideal_relate(ctx)
            if agent == 'M0':
                raw = ctx['observation']
                for v in raw.get('variants', []):
                    child = ideal_relate({**ctx, 'observation': {**raw, **v}})
                    for k in ('meanings', 'values'): out[k].extend(child[k])
            return out
        txt = text_of(ctx.get('reply'))
        if ctx.get('kind') == 'preference':
            return {'reply': {'answer': 'unknown', 'quote': txt}, 'clarification': {'status': 'no_preference', 'quote': txt}, 'revisions': [], 'unresolved': [], 'clauses': []}
        return {'reply': {'answer': 'yes' if str(txt).lower().startswith('yes') else 'unknown', 'quote': txt}, 'revisions': [], 'unresolved': [], 'clauses': []}
    return brain
class W(TFWorld):
    def handle(self, name, a):
        if name == 'message':
            self.messages.append(a.get('content'))
            return {'reply': 'No preference.' if 'preference' in a.get('content', '').lower() else 'Yes.'}
        return super().handle(name, a)
for agent in ('M1', 'M0'):
    for ms in (30, 14, 13, 12, 11, 10, 9, 8, 7):
        mod = load(AG[agent])
        w = W(pv, copy.deepcopy(TF6_PRODUCTS), query=Q, max_steps=ms)
        orig = w.respond
        def respond(env, w=w, orig=orig, ms=ms):
            if env['step'] > ms and env['step'] not in w.responses: raise AssertionError('agent exceeded max_steps')
            return orig(env)
        w.respond = respond
        try:
            proxy, tel, hist = run(mod, w, brain_for(agent)); s = summarize(w, tel, proxy); err = None
        except Exception as e:
            s = {'orders': w.orders, 'calls': [x['name'] for x in w.calls], 'blocked': [], 'messages': w.messages}; err = repr(e)[:120]
        calls = [x.split(':')[0] for x in s['calls']]
        print(f"{agent} max_steps={ms:2}: finished={bool(s['orders'])} orders={[o['sku'] for o in s['orders']]} steps={len(calls)} blocked={s['blocked']} err={err} calls={calls}")
        print('      msgs=', [m[:90] for m in s['messages']])
