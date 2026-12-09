"""Import an X0 source file as a module with a stub proxy client (no network, no model call)."""
import importlib.util
import sys
import types

import os

SRC = os.environ.get('VETO_AUDIT_SRC', '/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/src/')


def load(name):
    for mod in ["src", "src.agent", "src.agent.proxy_client"]:
        sys.modules.setdefault(mod, types.ModuleType(mod))
    sys.modules["src.agent.proxy_client"].ProxyClient = object
    spec = importlib.util.spec_from_file_location('x0_' + name, SRC + name + '.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules['x0_' + name] = module
    spec.loader.exec_module(module)
    return module
