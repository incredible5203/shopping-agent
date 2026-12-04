"""Portable loader/helpers for review-7 probes of the mixed family (X0 agent.py, X1 agent_v1.py).

Offline and scripted: no network, no real inference, nothing under winners/ is imported or run.
Locate the private repo with ORO_PRIVATE_ROOT (default: the repository that contains this file); the public
checkout (for src.agent.proxy_client) is ORO_PUBLIC_ROOT or <private>/../../public/oro.
Reviewed previous versions (X0 v3, X1 v1) are extracted read-only from git commit f85f1bc into a
temporary directory for side-by-side comparison; the repository is never written.
Run every probe with PYTHONDONTWRITEBYTECODE=1.
"""
import importlib.util, json, os, subprocess, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
PRIVATE = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
PUBLIC = Path(os.environ.get('ORO_PUBLIC_ROOT', str(PRIVATE.parents[1] / 'public' / 'oro')))
if str(PUBLIC) not in sys.path:
    sys.path.insert(0, str(PUBLIC))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

X0 = PRIVATE / 'miners/03_mixed_adaptive/agent.py'
X1 = PRIVATE / 'miners/03_mixed_adaptive/agent_v1.py'
REVIEWED_COMMIT = 'f85f1bc'
_OLD = {}


def old_path(which):
    """Path of the reviewed (pre-repair) source: which in {'x0', 'x1'}; extracted from git, read-only."""
    if which in _OLD:
        return _OLD[which]
    rel = {'x0': 'implementations/mixed_adaptive/agent.py', 'x1': 'implementations/mixed_adaptive/alternate.py'}[which]
    data = subprocess.run(['git', '-c', 'safe.directory=' + str(PRIVATE), '-C', str(PRIVATE), 'show', REVIEWED_COMMIT + ':' + rel],
                          check=True, capture_output=True).stdout
    folder = Path(tempfile.mkdtemp(prefix='review7_old_'))
    path = folder / (which + '_reviewed.py')
    path.write_bytes(data)
    _OLD[which] = path
    return path


_n = [0]


def load(path):
    _n[0] += 1
    name = 'r7probe_%d' % _n[0]
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class Clock:
    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, s):
        self.now += max(0, s)


def install(module, proxy, clock=None):
    clock = clock or Clock()
    module.ProxyClient = lambda **kw: proxy
    module.time = SimpleNamespace(monotonic=clock.monotonic, sleep=clock.sleep)
    return clock


def tool(name, description, properties=None, required=(), additional=False):
    return {'type': 'function', 'function': {'name': name, 'description': description,
            'parameters': {'type': 'object', 'properties': properties or {}, 'required': list(required), 'additionalProperties': additional}}}


def env(clear=('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'), **values):
    for k in clear:
        os.environ.pop(k, None)
    os.environ.update(values)
