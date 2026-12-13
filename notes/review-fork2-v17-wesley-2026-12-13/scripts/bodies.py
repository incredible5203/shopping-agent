"""Reads the public race bodies of races 50-52 into per-run reach records (shared by reach.py and anatomy.py).

Per run: when each listing id was first shown in a reply, first named in a non-cart call (opened), and first put in the
cart; the final cart; outcome fields. A cart write is a call g1_race_measures.cart_of reads as one, so no tool names are
used. Results are cached as pickles when a cache directory is given.
"""
import collections
import glob
import gzip
import json
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import g1_race_measures as G  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
LEADERS = {'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2'}

H = '/work/_tensor/oro/harvest/'
RACES = {50: 'race50-2026-12-11/raw', 51: 'race51-2026-12-12/raw', 52: 'race52-2026-12-13/raw2'}
PID = re.compile(r'p-[0-9a-f]{12}')
LEADERS = {'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2'}


def read(raw):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    out = []
    for a in sel:
        path = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(path):
            continue
        doc = json.load(gzip.open(path))['body']
        for g in doc.get('generated_results') or []:
            for it in g['items']['items']:
                e = it.get('episode_result_id')
                f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
                if not e or not os.path.exists(f):
                    continue
                b = json.load(gzip.open(f))['body']
                shown, opened, carted = {}, {}, {}
                cart, final = {}, {}
                price = {}
                for si, step in enumerate(b.get('interaction') or []):
                    for call in step.get('calls') or []:
                        args_ids = set(PID.findall(json.dumps(call.get('args') or {})))
                        obs_text = json.dumps(call.get('observation'))
                        got = G.cart_of(call)
                        if got is not None:
                            if '_update' in got:
                                i, q = got['_update']
                                cart = dict(cart, **{i: q})
                            else:
                                cart = got
                            cart = {i: q for i, q in cart.items() if q > 0}
                            for i in cart:
                                carted.setdefault(i, si)
                        else:
                            for i in args_ids:
                                opened.setdefault(i, si)
                        for i in set(PID.findall(obs_text)):
                            shown.setdefault(i, si)
                final = dict(cart)
                out.append(dict(agent=a['agent_name'], task=b['task_id'], world=b.get('family'), passed=bool(b.get('passed')),
                                validator=(it.get('validator_hotkey') or '')[:6],
                                category=b.get('failure_category'), term=b.get('termination_code'), steps=b.get('step_count') or 0,
                                shown=shown, opened=opened, carted=carted, final=final))
    return out


def load(race, cache=None):
    path = os.path.join(cache, f'reach{race}.pkl') if cache else None
    if path and os.path.exists(path):
        return pickle.load(open(path, 'rb'))
    runs = read(H + RACES[race])
    for r in runs:
        r['race'] = race
    if path:
        pickle.dump(runs, open(path, 'wb'))
    return runs


def group_of(a):
    return 'train' if a == 'train' else 'sasu_v8' if a == 'sasu_v8' else 'leaders' if a in LEADERS else 'field'
