"""Offline cases for spending the episode's ceiling where the basket needs it.

The question plan uses the heavy model only when its expected cost (the request size at the heavy model's observed
cost per character, or a conservative prior before it has been seen) still leaves the loop a room for every step left
under the ceiling; otherwise it plans with the light model. A brief that comes back as almost-JSON (a bare key) is
repaired; a brief that cannot be read is asked again from the light model before the heavy re-read.
Each case scripts the proxy's answers and checks what the agent sent. Offline: no network.

Usage: python3 -I checks/plan_room.py AGENT_PATH
"""
import importlib.util
import json
import sys
import types


class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error


def said(text, cost=0.001):
    return Reply({'choices': [{'message': {'content': text}}], 'usage': {'cost': cost}})


GOOD = json.dumps({'items': [{'name': 'cola', 'shelf': '', 'quantity': 1, 'musts': []}], 'roles': {'buy': 'checkout', 'search': 'search_items'}})


def load(path, script):
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        def __init__(self, **kwargs):
            pass

        def post_verbose(self, route, body):
            if route == '/inference/chat/completions':
                script['sent'].append(body.get('model'))
                return script['answers'].pop(0) if script['answers'] else said(GOOD)
            return Reply(None, {'status': 503, 'body': 'no environment in this case'})
    stub.ProxyClient = ProxyClient
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('plan_room_case_agent', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.time.sleep = lambda seconds: None
    return module


def main():
    script = {'answers': [], 'sent': []}
    m = load(sys.argv[1], script)
    results = []
    if not hasattr(m.Loom, 'heavy_plan_fits'):
        print('passed 0 of 5 (no plan room in this source)')
        return

    def episode(steps, cost):
        ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': [], 'max_steps': steps}, 'binding': {}}})
        ep.cost = cost
        script['answers'], script['sent'] = [], []
        return ep

    ep = episode(38, 0.002)
    results.append(('one item, 38 steps, a 3.6k-character plan prompt: the heavy plan fits', ep.heavy_plan_fits('x' * 3600), ep.trace[-1:] if ep.trace else ''))

    ep = episode(128, 0.003)
    results.append(('four items, 128 steps, a 9k-character plan prompt: plan with the light model', not ep.heavy_plan_fits('x' * 9000), ep.trace[-1:]))

    bad = '{"items":[{"name":"cola","musts":[]}],"fits":[],Roles:null,"roles":{"buy":"checkout"},"rules":["ask, then: wait"]}'
    got = m._reply_obj(bad)
    results.append(('a brief with a bare key is read whole', isinstance(got, dict) and got.get('items') and got.get('roles', {}).get('buy') == 'checkout' and got.get('rules') == ['ask, then: wait'], got))

    ep = episode(38, 0.002)
    script['answers'] = [said(GOOD)]
    brief = ep.reread_brief({}, 'PROMPT')
    results.append(('an unreadable brief is asked again from the light model first, and the heavy model is not asked', bool(brief.get('items')) and script['sent'] == [m.LIGHT], script['sent']))

    ep = episode(38, 0.002)
    script['answers'] = [said('not json at all'), said(GOOD)]
    brief = ep.reread_brief({}, 'PROMPT 2')
    results.append(('when the light retry fails too, the heavy re-read follows', bool(brief.get('items')) and script['sent'] == [m.LIGHT, m.HEAVY], script['sent']))

    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:160])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
