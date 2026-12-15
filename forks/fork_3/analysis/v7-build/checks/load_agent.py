"""Load a fork_3 agent file as a module with the proxy client stubbed (no model, no network); used by the v6 checks."""
import importlib.util
import sys
import types


def load(path, name='fork3_agent'):
    for mod in ('src', 'src.agent'):
        sys.modules.setdefault(mod, types.ModuleType(mod))
    proxy = types.ModuleType('src.agent.proxy_client')
    proxy.ProxyClient = type('P', (), {'__init__': lambda self, *a, **k: None})
    sys.modules['src.agent.proxy_client'] = proxy
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
