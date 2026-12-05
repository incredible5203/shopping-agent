import importlib.util, sys, json, copy, time, os
from types import SimpleNamespace
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'stub'))
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
AGENT = '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py'
for k in ('INFERENCE_PROVIDER', 'SANDBOX_MODEL', 'ORO_MINER_MODEL_PIN'):
    os.environ.pop(k, None)

def load(name='x0_under_review'):
    spec = importlib.util.spec_from_file_location(name, AGENT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

def chat(content=None, tool_calls=None, model='anthropic/claude-haiku-5.5', finish='stop'):
    msg = {'role': 'assistant', 'content': content}
    if tool_calls is not None:
        msg['tool_calls'] = tool_calls
    return {'choices': [{'message': msg, 'finish_reason': finish}], 'usage': {'cost': 0.0001, 'prompt_tokens': 1, 'completion_tokens': 1}, 'model': model}
