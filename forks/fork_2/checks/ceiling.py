"""Offline cases for AGENTS.md rule 3 (one spend ceiling per episode for any task mix).

The ceiling is the smaller of `(0.8 × cap − share × n) / n` for qualifying ($2 over 30 tasks) and the race ($5 over 90),
with the conservative validator share of $0.0067 per task. Before each model call the guard adds that call's expected
cost (v0-v2: the model's observed cost per request character in this episode, with a margin, or a fixed room before the
model has been seen; from v3: the model's observed input cost per character plus the largest output cost seen for that
model and call kind, or a prior from fork_2's paid runs, with the margin), so the last call cannot carry the episode over the ceiling; actual reported cost is counted
after each call. Each case scripts the proxy's answers and checks what the agent sent. Offline: no network.

From v18 (the user's decision of December 14, 2026: a ceiling up to what the validator's own cap permits) an agent that
defines HEAVY_CEILING has two lines: light-model calls are held to the formula with the whole cap, $0.0489, and every
heavy-model call keeps the formula with 0.8 of it, $0.0377. The cases read which form the agent has.

Usage: python3 -I checks/ceiling.py AGENT_PATH
"""
import importlib.util
import sys
import types


class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error


def ok(cost):
    return Reply({'choices': [{'message': {'content': '{"ok": true}'}}], 'usage': {'cost': cost}})


def load(path, script):
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        def __init__(self, **kwargs):
            pass

        def post_verbose(self, route, body):
            if route == '/inference/chat/completions':
                script['sent'].append(body.get('model'))
                return script['answers'].pop(0) if script['answers'] else ok(0.001)
            return Reply(None, {'status': 503, 'body': 'no environment in this case'})
    stub.ProxyClient = ProxyClient
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('ceiling_case_agent', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.time.sleep = lambda seconds: None
    return module


def main():
    script = {'answers': [], 'sent': []}
    m = load(sys.argv[1], script)
    results = []

    def episode(cost=0.0, paid=None, rates=None):
        ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': [], 'max_steps': 30}, 'binding': {}}})
        ep.cost = cost
        if paid:
            ep.model_paid = {k: list(v) for k, v in paid.items()}
        if rates and hasattr(ep, 'out_seen'):
            for model, (per_char, outs) in rates.items():
                ep.in_rate[model] = per_char
                ep.out_seen.update({(model, kind): out for kind, out in outs.items()})
        script['answers'], script['sent'] = [], []
        return ep

    heavy_line = min(0.8 * 2.0 / 30 - 0.0067, 0.8 * 5.0 / 90 - 0.0067)
    split = hasattr(m, 'HEAVY_CEILING')
    ceiling = min(2.0 / 30 - 0.0067, 5.0 / 90 - 0.0067) if split else heavy_line
    ep = episode()
    if split:
        results.append(('the hard ceiling is the rule-3 ceiling with the whole cap for light calls, 0.8 of it for heavy calls; the soft limit sits below it',
                        abs(ep.limits.spend_hard - ceiling) < 1e-9 and abs(ep.limits.heavy_hard - heavy_line) < 1e-9 and ep.limits.spend_soft < ep.limits.spend_hard,
                        (ep.limits.spend_hard, ep.limits.heavy_hard, ep.limits.spend_soft)))
    else:
        results.append(('the hard ceiling is the rule-3 ceiling; the soft limit sits below it', abs(ep.limits.spend_hard - ceiling) < 1e-9 and ep.limits.spend_soft < ep.limits.spend_hard,
                        (ep.limits.spend_hard, ep.limits.spend_soft)))

    prompt = [{'role': 'user', 'content': 'x' * 4000}]
    ep = episode(cost=0.030)
    got = ep.think('brief', prompt, [m.HEAVY, m.LIGHT], 800)
    results.append(('a heavy call whose room no longer fits is skipped for the light model', got is not None and script['sent'] == [m.LIGHT], script['sent']))

    ep = episode(cost=ceiling - 0.001)
    got = ep.think('brief', prompt, [m.LIGHT], 800)
    results.append(('a first light call that would cross the ceiling is not sent', got is None and script['sent'] == [], script['sent']))

    ep = episode(cost=ceiling - 0.003, paid={m.LIGHT: [0.002, 20000]}, rates={m.LIGHT: (5e-08, {'brief': 0.0005})})
    got = ep.think('brief', prompt, [m.LIGHT], 800)
    results.append(('a light call whose observed cost fits is sent', got is not None and script['sent'] == [m.LIGHT], script['sent']))

    ep = episode(cost=heavy_line - 0.010, paid={m.HEAVY: [0.02, 4000]})
    got = ep.think('brief', [{'role': 'user', 'content': 'x' * 8000}], [m.HEAVY], 800)
    results.append(('a heavy call expected at twice its last cost is not sent near the ceiling', got is None and script['sent'] == [], script['sent']))

    ep = episode(cost=0.0144, paid={m.HEAVY: [0.0016, 3000]}, rates={m.HEAVY: (5.3e-07, {'plan': 0.0016})})
    got = ep.think('audit.dear', [{'role': 'user', 'content': 'x' * 24000}], [m.HEAVY], 4000)
    results.append(('run25: a heavy review of a large prompt at $0.0144 spent, after one small heavy call, is not sent', got is None and script['sent'] == [], script['sent']))

    ep = episode()
    script['answers'] = [ok(0.0123)]
    ep.think('brief', prompt, [m.LIGHT], 800)
    results.append(('reported cost is counted after the call', abs(ep.cost - 0.0123) < 1e-9, ep.cost))

    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:160])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
