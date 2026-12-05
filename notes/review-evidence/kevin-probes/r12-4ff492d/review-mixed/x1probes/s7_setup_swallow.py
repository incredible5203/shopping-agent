"""S7: what run_episode's setup guard swallows (returns [] with zero environment calls)."""
import sys, os, copy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
def attempt(label, mutate=None, env=None):
    saved = {k: os.environ.get(k) for k in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN')}
    for k, v in (env or {}).items(): os.environ[k] = v
    try:
        m = load(); w = RealTF6World('normal')
        ep = w.episode()
        if mutate: mutate(ep['environment']['policy_view'])
        px = []
        m.ProxyClient = lambda **kw: px.append(1) or None
        out = m.run_episode(ep)
        print('%-55s -> returned %r, proxy constructed: %s' % (label, out, bool(px)))
    except Exception as e:
        print('%-55s -> EXCEPTION %s: %s' % (label, type(e).__name__, e))
    finally:
        for k, v in saved.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v
attempt('INFERENCE_PROVIDER=chutes', env={'INFERENCE_PROVIDER': 'chutes'})
attempt('ORO_MINER_MODEL_PIN=deepseek/deepseek-v3.2', env={'ORO_MINER_MODEL_PIN': 'deepseek/deepseek-v3.2'})
attempt('one tool in flat {name,description,parameters} form', mutate=lambda pv: pv['tools'].append({'name': 'decline', 'description': 'Decline the request.', 'parameters': {}}))
attempt('one tool entry is null', mutate=lambda pv: pv['tools'].append(None))
attempt('max_steps given as "30" (string)', mutate=lambda pv: pv.update(max_steps='30'))
