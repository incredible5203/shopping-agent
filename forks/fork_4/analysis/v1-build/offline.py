"""Private, in-memory transport for comparing build stages. No winner file is executed."""
from hashlib import sha256
from pathlib import Path
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'v0' / 'probes'))
import check


def load(path):
    assert __debug__
    p = Path(path).resolve(strict=True)
    if not (p.is_relative_to(FORK) or p.is_relative_to('/tmp/oro-f4-v1')):
        raise ValueError('Expected a local fork copy or the dedicated build directory')
    raw = p.read_bytes()
    digest = sha256(raw).hexdigest()
    if p == check.COPY:
        assert digest == check.SHA256
    for name in ('src', 'src.agent', 'src.agent.proxy_client'):
        sys.modules[name] = ModuleType(name)
    sys.modules['src.agent.proxy_client'].ProxyClient = check.OfflineProxy
    a = ModuleType('offline_' + digest[:12])
    a.__file__, a.source_digest = str(p), digest
    sys.modules[a.__name__] = a
    exec(compile(raw, str(p), 'exec'), a.__dict__)
    return a
