"""Offline cases for how a Sasu-line agent reads model-call refusals on the run key.

The validator's own rule (public ORO commit 77916de): only HTTP 403 "key limit exceeded", and HTTP 402 "insufficient
credits" or "requires more credits" without "can only afford", mean the key is spent. A 402 "can only afford N"
refuses one call's max_tokens; smaller calls still run. Any other 402 (an in-flight reservation) clears as other calls
finish. Each case scripts the proxy's answers to one model call (the last answer repeats, as a standing refusal
does) and checks whether the agent stops all inference for the episode (`no_credit`), and what it sent.
Offline: no network.

Usage: python3 -I checks/refusals.py AGENT_PATH
"""
import importlib.util
import json
import sys
import types


class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error


OK = Reply({'choices': [{'message': {'content': '{"ok": true}'}}], 'usage': {'cost': 0.001}})
AFFORD = 'This request requires more credits, or fewer max_tokens. You requested up to 4000 tokens, but can only afford {n}. To increase, visit the credits page.'
CASES = [
    ('can only afford 900: retry once with fewer tokens', [Reply(None, {'status': 402, 'body': AFFORD.format(n=900)}), OK], True, False),
    ('can only afford 100: skip this call, keep the key', [Reply(None, {'status': 402, 'body': AFFORD.format(n=100)})], False, False),
    ('402 insufficient credits: the key is spent', [Reply(None, {'status': 402, 'body': 'Insufficient credits. Add more using the credits page.'})], False, True),
    ('403 key limit exceeded: the key is spent', [Reply(None, {'status': 403, 'body': 'Key limit exceeded.'})], False, True),
    ('402 in-flight reservation: wait and retry', [Reply(None, {'status': 402, 'body': 'Payment required: a reservation is still in flight.'}), OK], True, False),
]


def load(path, script):
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        def __init__(self, **kwargs):
            pass

        def post_verbose(self, route, body):
            if route == '/inference/chat/completions':
                script['sent'].append(body.get('max_tokens') or body.get('max_completion_tokens'))
                return script['answers'].pop(0) if len(script['answers']) > 1 else script['answers'][0]
            return Reply(None, {'status': 503, 'body': 'no environment in this case'})
    stub.ProxyClient = ProxyClient
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('refusal_case_agent', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.time.sleep = lambda seconds: None
    return module


def main():
    script = {'answers': [], 'sent': []}
    m = load(sys.argv[1], script)
    ok = 0
    for name, answers, want_message, want_spent in CASES:
        script['answers'], script['sent'] = list(answers), []
        ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': [], 'max_steps': 30}, 'binding': {}}})
        message = ep.think('brief', [{'role': 'user', 'content': 'x'}], [m.LIGHT], 4000)
        got = (message is not None, bool(ep.no_credit))
        good = got == (want_message, want_spent)
        ok += good
        print('ok ' if good else 'BAD', name, '| answered', got[0], 'stopped', got[1], '| max_tokens sent', script['sent'])
    print('passed', ok, 'of', len(CASES))


if __name__ == '__main__':
    main()
