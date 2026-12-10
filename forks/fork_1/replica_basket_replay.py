"""Offline replay of a paid long-basket run (``fork_eval.py --replica-basket N`` output) against another agent version.

As in ``replica_replay.py``, each episode's recorded model output is served back in call order, here against a fresh
replica basket world of the same goals (``replica_basket.py``), and judged by the basket judge. No network, no key,
no cost. One addition: a request sent to another model than the recorded one is charged at that model's price. The
recorded cost is scaled by the ratio of the two models' median cost per request character in the same run. The
content served is still the recorded model's, so after a model change the replay shows what the change does to spend
and to the code paths that spend drives, not what the other model would have written.

Usage: python3 -I forks/fork_1/replica_basket_replay.py --calls RUN/calls.jsonl --agent PATH [--tasks A+B+C+D ...]
"""
import argparse
import collections
import copy
import importlib.util
import json
import statistics
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
sys.path.insert(0, str(HERE))
import replay  # noqa: E402
from replica_basket import ReplicaBasket  # noqa: E402


def size(request: dict) -> int:
    return len(json.dumps(request.get('messages') or [], separators=(',', ':')))


def model_rates(episodes: dict) -> dict:
    seen = collections.defaultdict(list)
    for rows in episodes.values():
        for row in rows:
            request, cost = row.get('request') or {}, row.get('cost')
            if str(row.get('status')) == '200' and cost and size(request):
                seen[request.get('model')].append(float(cost) / size(request))
    return {model: statistics.median(values) for model, values in seen.items()}


class BasketProxy(replay.ReplayProxy):
    def __init__(self, world, rows, rates):
        super().__init__(world, rows)
        self.rates, self.mismatched, self.repriced, self.spent, self.changes = rates, 0, 0, 0.0, []

    def _inference(self, json_data):
        index = self.index
        body, error = super()._inference(json_data)
        if index < len(self.rows):
            row = self.rows[index]
            recorded = row.get('request') or {}
            sent, was = json_data.get('model'), recorded.get('model')
            if replay.digest(json_data) != replay.digest(recorded):
                self.mismatched += 1
                self.changes.append([index + 1, was.split('/')[-1] if was else was, sent.split('/')[-1] if sent else sent])
            if isinstance(body, dict) and sent != was and sent in self.rates and was in self.rates:
                body = copy.deepcopy(body)
                usage = body.setdefault('usage', {})
                usage['cost'] = float(usage.get('cost') or 0.0) * self.rates[sent] / self.rates[was]
                body['model'] = sent
                self.repriced += 1
        if isinstance(body, dict):
            self.spent += float((body.get('usage') or {}).get('cost') or 0.0)
        return body, error


def run(agent: Path, task: str, rows: list, rates: dict, watchdog: float = 300.0) -> dict:
    name = f'fork_basket_replay_{abs(hash((str(agent), task)))}'
    spec = importlib.util.spec_from_file_location(name, agent)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    world = ReplicaBasket(task.split('+'))
    proxy = BasketProxy(world, rows, rates)
    module.ProxyClient = lambda **kwargs: proxy
    for attr in ('_llm', '_env'):
        if hasattr(module, attr):
            setattr(module, attr, proxy)
    clock = {'t': 1000.0}

    def monotonic():
        clock['t'] += 0.05
        return clock['t']
    module.time = SimpleNamespace(monotonic=monotonic, time=lambda: clock['t'], sleep=lambda s: clock.__setitem__('t', clock['t'] + s))
    out = {}

    def target():
        try:
            out['trace'] = module.agent_main(world.episode())
        except BaseException as exc:
            out['error'] = repr(exc)[:300]
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(watchdog)
    basket = world.basket_verdict()
    marks = collections.Counter(t.get('kind') or t.get('event') for t in out.get('trace') or [] if isinstance(t, dict))
    return {'task': task, 'complete': basket['complete'], 'ordered': basket['ordered'], 'declined': basket['declined'],
            'goals_correct': sum(p.get('category') == 'correct' for p in basket['parts']),
            'parts': [p.get('category') for p in basket['parts']], 'steps': basket['steps'],
            'calls': proxy.index, 'recorded': len(rows), 'diverged_at': proxy.diverged, 'mismatched': proxy.mismatched,
            'repriced': proxy.repriced, 'changes': proxy.changes, 'spent': round(proxy.spent, 5), 'hung': thread.is_alive(), 'error': out.get('error'),
            'marks': {k: marks[k] for k in ('plan_light', 'budget_swap', 'terminal_short') if marks.get(k)}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--calls', type=Path, required=True)
    parser.add_argument('--agent', type=Path, required=True)
    parser.add_argument('--tasks', nargs='*')
    args = parser.parse_args()
    episodes = replay.load_calls(args.calls)
    rates = model_rates(episodes)
    print(json.dumps({'rates_per_char': {m: f'{r:.3g}' for m, r in rates.items()}}))
    results = [run(args.agent, task, episodes[task], rates) for task in (args.tasks or sorted(episodes))]
    for result in results:
        print(json.dumps(result))
    print(json.dumps({'episodes': len(results), 'complete': sum(r['complete'] for r in results),
                      'goals_correct': sum(r['goals_correct'] for r in results), 'ordered': sum(r['ordered'] for r in results),
                      'declined': sum(r['declined'] for r in results), 'diverged': sum(r['diverged_at'] is not None for r in results),
                      'spent': round(sum(r['spent'] for r in results), 4)}))


if __name__ == '__main__':
    main()
