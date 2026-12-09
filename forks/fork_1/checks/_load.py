import importlib.util
import sys
import types


def load(path):
    stub = types.ModuleType('src.agent.proxy_client')
    stub.ProxyClient = type('ProxyClient', (), {'__init__': lambda self, **k: None})
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('checked_agent', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
