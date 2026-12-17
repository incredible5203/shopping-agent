"""Run the 87 native public stock cases on an unmodified candidate entrypoint."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import time
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[1] / 'v13-review/stock'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


fixtures = module('stock_public', REVIEW / 'check.py')


def load(source, expected):
    assert __debug__ and sha256(source.read_bytes()).hexdigest() == expected
    for name in ('src', 'src.agent', 'src.agent.proxy_client'):
        sys.modules[name] = ModuleType(name)
    sys.modules[name].ProxyClient = fixtures.Proxy
    m = module('stock_candidate_' + expected[:10], source)
    m.time = SimpleNamespace(monotonic=time.monotonic, sleep=lambda _: None)
    assert m.GATE_ROUNDS == 3
    return m


class Shop(fixtures.Shop):
    def __init__(self, c):
        super().__init__(c)
        self.records = []

    def model(self, body):
        result = super().model(body)
        self.records.append(dict(kind=self.models[-1], input=sha256(json.dumps(
            body, sort_keys=True).encode()).hexdigest(), reply=deepcopy(result)))
        return result


def episode(m, c):
    fixtures.m = m
    fixtures.shop = store = Shop(c)
    started = time.monotonic()
    dialogue = m.agent_main(dict(environment=dict(binding={}, policy_view=store.view())))
    seconds = time.monotonic() - started
    assert not store.errors, (c.name, store.errors)
    calls = store.calls
    names = [e['name'] for e in calls]
    assert [turn['tool_call']['name'] for turn in dialogue if 'tool_call' in turn] == names
    assert all(json.loads(d['tool_call']['arguments']) == x['args']
               and d['environment_result']['observation'] == x['observation']
               for d, x in zip(dialogue, calls))
    end = names[-1] if names and names[-1] in ('order', 'decline') else 'open'
    assert names.count('ask') <= 1 and len(calls) <= c.steps
    if end == 'order':
        assert store.cart == {fixtures.SKU: c.quantity} and names.count('ask') == 1
    return dict(end=end, trace=calls, requests=store.records, seconds=round(seconds, 6))


def diff(old, new):
    for i in range(max(len(old),len(new))):
        left = old[i] if i < len(old) else None
        right = new[i] if i < len(new) else None
        if left != right:
            return dict(index=i+1, previous=left, current=right)


def run(source, expected):
    source = Path(source).resolve()
    old = load(fixtures.SOURCE, fixtures.PIN)
    candidate = load(source, expected)
    witness = json.loads((REVIEW / 'results.json').read_text())
    rows = []
    summaries = {}
    for panel, make in [('native', fixtures.cases), ('closure', fixtures.closure)]:
        trials = []
        prior = witness[panel]['rows']
        for c, ref in zip(make(), prior, strict=True):
            assert c.name == ref['name'] and c.want == ref['want']
            a, b = episode(old, c), episode(candidate, c)
            assert a['end'] == ref['ends'][0] and len(a['requests']) == ref['models'][0]
            assert [x['name'] for x in a['trace'] if not x['finished']] == ref['actions']
            first = diff(a['requests'],b['requests'])
            changed = diff(a['trace'],b['trace'])
            record = dict(case=c.name, want=c.want, pin=a['end'], candidate=b['end'],
                          old_models=len(a['requests']), models=len(b['requests']), trace=b['trace'],
                          seconds=b['seconds'], first_model=first, first_call=changed)
            trials.append(record)
        rows.extend(trials)
        summaries[panel] = summary(trials)
    summaries['all'] = summary(rows)
    assert sha256(source.read_bytes()).hexdigest() == expected
    return dict(source=expected, fixture=sha256((REVIEW / 'check.py').read_bytes()).hexdigest(),
                baseline=fixtures.PIN, panels=summaries, rows=rows)


def summary(rows):
    return dict(n=len(rows), passed=sum(r['want'] == r['candidate'] for r in rows),
                old_models=sum(r['old_models'] for r in rows), models=sum(r['models'] for r in rows),
                calls=sum(len(r['trace']) for r in rows),
                model_deltas=dict(Counter(r['models']-r['old_models'] for r in rows)),
                regressions=[r['case'] for r in rows if r['pin'] == r['want'] != r['candidate']],
                failures=[r['case'] for r in rows if r['candidate'] != r['want']])


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('--out', type=Path)
    options = parser.parse_args()
    result = run(options.source, options.sha256)
    print(json.dumps(result['panels'], indent=2))
    if options.out:
        options.out.write_text(json.dumps(result, separators=(',', ':')) + '\n')
