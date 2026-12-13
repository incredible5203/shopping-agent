"""Offline replay of a paid long-basket run against a Sasu-line agent (fork_2).

It reuses fork_1's replay machinery (`replica_basket_replay.BasketProxy`, `replay.load_calls`): each episode's recorded
model output is served back in call order against a fresh replica basket world of the same goals, which the basket
judge then judges. No network, no key, no cost.

Three things differ from fork_1's tool, all to match how `fork_eval.py` ran the Sasu-line source:
- `src.agent.proxy_client` is stubbed before the source is imported (the source imports it at import time);
- a call that sends several actions at once is answered with HTTP 422, one action per call, as the paid runner does;
- the source's `_llm_short` cache is cleared.

With `--agent` set to another version, the replay shows what that version's code does with the same model output up
to the first call whose request differs (`diverged_at`); after that the served output belongs to another request.

Usage: python3 -I basket_replay.py --calls RUN/calls.jsonl[.gz] --agent PATH [--tasks A+B+C+D ...] [--trace KINDS]
"""
import argparse
import collections
import gzip
import importlib.util
import json
import sys
import tempfile
import threading
import types
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[4]
FORK1 = ROOT / 'forks' / 'fork_1'
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(FORK1))
import replay  # noqa: E402
import replica_basket_replay as rbr  # noqa: E402
from replica_basket import ReplicaBasket  # noqa: E402


def stub_proxy_client():
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        def __init__(self, **kwargs):
            pass
    stub.ProxyClient = ProxyClient
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub


def calls_path(path: Path) -> Path:
    if path.suffix != '.gz':
        return path
    out = Path(tempfile.mkdtemp()) / 'calls.jsonl'
    out.write_bytes(gzip.open(path).read())
    return out


def run(agent: Path, task: str, rows: list, rates: dict, kinds: set, watchdog: float = 300.0) -> dict:
    stub_proxy_client()
    name = f'fork2_basket_replay_{abs(hash((str(agent), task)))}'
    spec = importlib.util.spec_from_file_location(name, agent)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    world = ReplicaBasket(task.split('+'))
    proxy = rbr.BasketProxy(world, rows, rates)
    single = proxy._environment

    def environment(json_data, single=single):
        if isinstance(json_data, dict) and 'actions' in json_data and 'action' not in json_data:
            return None, {'kind': 'upstream', 'status': 422, 'body': '{"error": "invalid_request", "detail": "one action per call"}'}
        return single(json_data)
    proxy._environment = environment
    module.ProxyClient = lambda **kwargs: proxy
    for attr in ('_llm', '_env'):
        if hasattr(module, attr):
            setattr(module, attr, proxy)
    if isinstance(getattr(module, '_llm_short', None), dict):
        module._llm_short.clear()
    clock = {'t': 1000.0}

    def monotonic():
        clock['t'] += 0.05
        return clock['t']
    module.time = SimpleNamespace(monotonic=monotonic, time=lambda: clock['t'], perf_counter=monotonic,
                                  sleep=lambda s: clock.__setitem__('t', clock['t'] + s))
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
    trace = [t for t in out.get('trace') or [] if isinstance(t, dict)]
    return {'task': task, 'complete': basket['complete'], 'ordered': basket['ordered'], 'declined': basket['declined'],
            'goals_correct': sum(p.get('category') == 'correct' for p in basket['parts']),
            'parts': [p.get('category') for p in basket['parts']], 'steps': basket['steps'],
            'calls': proxy.index, 'recorded': len(rows), 'diverged_at': proxy.diverged, 'mismatched': proxy.mismatched,
            'hung': thread.is_alive(), 'error': out.get('error'),
            'kinds': dict(collections.Counter(t.get('kind') for t in trace)),
            'events': [t for t in trace if t.get('kind') in kinds]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--calls', type=Path, required=True)
    parser.add_argument('--agent', type=Path, required=True)
    parser.add_argument('--tasks', nargs='*')
    parser.add_argument('--trace', default='ruled_decline,ruled_swap,decline_proven_basket,code_gate,late_ruled_decline,brief')
    args = parser.parse_args()
    episodes = replay.load_calls(calls_path(args.calls))
    rates = rbr.model_rates(episodes)
    kinds = set(k for k in args.trace.split(',') if k)
    for task in (args.tasks or sorted(episodes)):
        print(json.dumps(run(args.agent, task, episodes[task], rates, kinds), default=str)[:6000])


if __name__ == '__main__':
    main()
