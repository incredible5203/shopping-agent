"""Replay released race observations through an agent's record normaliser and shelf.

For every tool observation in the given feedback files (public episode feedback, one JSON per
episode), it counts listing records written as text, the listings the agent's Shelf reads after
normalisation, and how many of them carry an id, a price, a stock flag, a category label and an
attribute block; cart observations are checked with read_cart, search pages with note_page.
Nothing but the agent module's pure parsing classes is called; no model, no network.

Usage: python3 -I parse_replay.py AGENT_PATH FEEDBACK_DIR [FEEDBACK_DIR ...]
"""
import collections
import glob
import importlib.util
import json
import re
import sys
import types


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


TEXT_RECORD = re.compile(r'^[A-Za-z][\w ]{0,40}: .+? \| [A-Za-z][\w ]{0,40}: ')


def text_rows(value):
    if isinstance(value, list):
        return sum(1 for v in value if isinstance(v, str) and TEXT_RECORD.match(v)) + sum(text_rows(v) for v in value if not isinstance(v, str))
    if isinstance(value, dict):
        return sum(text_rows(v) for v in value.values())
    return 0


def main():
    a = load(sys.argv[1])
    c = collections.Counter()
    for folder in sys.argv[2:]:
        for path in glob.glob(folder + '/*.json'):
            fb = json.load(open(path))
            for step in fb.get('interaction') or []:
                for call in step.get('calls') or []:
                    obs = call.get('observation')
                    if isinstance(obs, dict) and isinstance(obs.get('value'), str):
                        continue
                    expected = text_rows(obs)
                    view = getattr(a, 'normalise', lambda value: value)(obs)
                    shelf = a.Shelf()
                    idents = shelf.absorb(view, 1, True)
                    c['observations'] += 1
                    if expected:
                        c['with_text_rows'] += 1
                        c['text_rows'] += expected
                        c['read'] += len(idents)
                        c['obs_fully_read'] += len(idents) >= expected
                        for ident in idents:
                            listing = shelf.listings[ident]
                            c['with_price'] += listing.price() is not None
                            c['with_stock'] += listing.in_stock() is not None
                            c['with_label'] += bool(listing.label())
                            c['with_facts'] += bool(listing.facts)
                    root = a.Shelf.page_root(view) if hasattr(a.Shelf, 'page_root') else view
                    if expected and root is not None:
                        _, token, total, seen = shelf.note_page('t', dict(call.get('args') or {}), view, None)
                        c['pages_total_known'] += total is not None
                    if isinstance(obs, dict) and re.search(r'(?i)cart|trolley|basket|bag|lines', json.dumps(list(obs.keys()))):
                        c['cart_like'] += 1
                        c['cart_read'] += shelf.read_cart(view, 1)
    print(json.dumps(dict(c), indent=1))


if __name__ == '__main__':
    main()
