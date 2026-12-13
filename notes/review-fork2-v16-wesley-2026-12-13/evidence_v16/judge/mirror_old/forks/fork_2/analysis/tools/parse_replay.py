"""Replay released race observations through Sasu-line parsing: restore, row absorption and shape preconditions.

For every tool observation in the given feedback files (public episode feedback, one JSON per episode), it
restores the observation as the agent does before using it (`_fold_twins(_restore(...))`), absorbs it into a
bare `CatalogRows`, and counts:
- listing records written as text, and the rows the agent absorbs from them (with an id);
- absorbed rows that carry a price-like and a stock-like field the agent's `price_figure` can read;
- result pages (two or more records) where `read_shape` can run at all: it needs a top-level list of two or more
  records in the restored observation, and it is the only place the price and stock keys are learned;
- wrapped observations (one top-level key holding a dict) and how many of them still meet that precondition.
Only pure parsing code runs: no model, no network, and the agent's episode loop is never started.

Usage: python3 -I parse_replay.py AGENT_PATH FEEDBACK_DIR [FEEDBACK_DIR ...]
"""
import collections
import glob
import importlib.util
import json
import re
import sys
import types

TEXT_RECORD = re.compile(r'^[A-Za-z][\w ]{0,40}: .+? \| [A-Za-z][\w ]{0,40}: ')
PRICE_WORD = re.compile(r'(?i)price|cost|amount')
STOCK_WORD = re.compile(r'(?i)stock|avail|shelf|sold')


def load(path):
    stub = types.ModuleType('src.agent.proxy_client')
    stub.ProxyClient = type('ProxyClient', (), {'__init__': lambda self, **k: None})
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('replay_agent', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def text_rows(value):
    if isinstance(value, list):
        return sum(1 for v in value if isinstance(v, str) and TEXT_RECORD.match(v)) + sum(text_rows(v) for v in value if not isinstance(v, str))
    if isinstance(value, dict):
        return sum(text_rows(v) for v in value.values())
    if isinstance(value, str) and TEXT_RECORD.match(value):
        return 1
    return 0


def dict_rows(value, depth=0):
    if depth > 6:
        return 0
    if isinstance(value, list):
        here = sum(1 for v in value if isinstance(v, dict) and any(re.fullmatch(r'p-[0-9a-f]{6,}', str(x)) for x in v.values()))
        return here + sum(dict_rows(v, depth + 1) for v in value if isinstance(v, (dict, list)))
    if isinstance(value, dict):
        return sum(dict_rows(v, depth + 1) for v in value.values())
    return 0


def shape_ready(view):
    return isinstance(view, dict) and any(isinstance(v, list) and len(v) >= 2 and all(isinstance(r, dict) for r in v) for v in view.values())


def main():
    a = load(sys.argv[1])

    class Probe(a.CatalogRows):
        def __init__(self):
            a.CatalogRows._state(self)
            self.stock_key = None

    c = collections.Counter()
    for folder in sys.argv[2:]:
        for path in glob.glob(folder + '/*.json'):
            fb = json.load(open(path))
            c['episodes'] += 1
            probe = Probe()
            for step in fb.get('interaction') or []:
                for call in step.get('calls') or []:
                    obs = call.get('observation')
                    if isinstance(obs, dict) and isinstance(obs.get('value'), str):
                        continue
                    c['observations'] += 1
                    expected = text_rows(obs)
                    records = expected + dict_rows(obs)
                    page = records < 2
                    view = a._fold_twins(a._restore(obs, page=page))
                    before = set(probe.rows)
                    probe.absorb(view)
                    found = [i for i, _ in probe.records_in(view)]
                    wrapped = isinstance(obs, dict) and len(obs) == 1 and isinstance(next(iter(obs.values())), dict)
                    c['wrapped'] += wrapped
                    if expected:
                        c['with_text_rows'] += 1
                        c['text_rows'] += expected
                        c['text_rows_absorbed'] += min(expected, len(found))
                        c['text_obs_fully_read'] += len(found) >= expected
                    if records >= 2:
                        c['result_pages'] += 1
                        c['result_pages_shape_ready'] += shape_ready(view)
                        c['result_pages_wrapped'] += wrapped
                        c['result_pages_wrapped_shape_ready'] += wrapped and shape_ready(view)
                    for ident in set(probe.rows) - before:
                        row = probe.rows[ident]
                        c['rows_new'] += 1
                        prices = [k for k in row if PRICE_WORD.search(k) and probe.price_figure(row[k]) is not None]
                        stocks = [k for k in row if STOCK_WORD.search(k)]
                        c['rows_with_price_field'] += bool(prices)
                        c['rows_with_stock_field'] += bool(stocks)
            c['episodes_with_id_key'] += probe.id_key is not None
    print(json.dumps(dict(c), indent=1))


if __name__ == '__main__':
    main()
