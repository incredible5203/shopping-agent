"""Shared loaders for Anthony r16 mixed probes. Agents load by ABSOLUTE path; the proxy is stubbed."""
import importlib.util, json, sys, types, hashlib, os
for _n in ('src', 'src.agent'):
    sys.modules.setdefault(_n, types.ModuleType(_n))
_pc = types.ModuleType('src.agent.proxy_client')
class _NoProxy:
    def __init__(self, **kw): raise AssertionError('real proxy must never be constructed')
_pc.ProxyClient = _NoProxy
sys.modules['src.agent.proxy_client'] = _pc
for _k in ('INFERENCE_PROVIDER', 'SANDBOX_MODEL', 'ORO_MINER_MODEL_PIN'):
    os.environ.pop(_k, None)

SUB_X0 = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', 'r16-497a90f0', 'submitted', '03_mixed_adaptive.agent.py')
CUR_X0 = '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py'
CUR_X1 = '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py'
RAW = '/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/mind'
AGENTS = {'subX0': SUB_X0, 'curX0': CUR_X0, 'curX1': CUR_X1}
_count = [0]

def load(path):
    _count[0] += 1
    name = 'r16_agent_%d' % _count[0]
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return m

def ident(path):
    b = open(path, 'rb').read()
    return '%s %d bytes sha256=%s' % (path.rsplit('/', 1)[-1], len(b), hashlib.sha256(b).hexdigest()[:12])

def goals():
    return json.load(open(RAW + '/problems.json'))['response']['qualifying_tasks']

def feedback():
    import glob
    out = []
    for fn in sorted(glob.glob(RAW + '/feedback/*.json')):
        out.append(json.load(open(fn))['response'])
    return out
