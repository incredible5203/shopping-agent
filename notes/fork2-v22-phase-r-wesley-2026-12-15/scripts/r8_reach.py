"""R8: how often `train` and the field met the events each v22 change acts on, races 49-54.

Phase R of the fork_2 v22 plan (R8: "how often races meet each defect class of 1.1-1.4 ... each change's reach in
races before it is built"). Read only: the builder's v21 replay folders (eps<RACE>.pkl, roles<RACE>.json), and R2's own
selection of approval-like messages (forks/fork_2/analysis/v21-instruments/r2_approval_replies.py, not run:
its regular expressions are read from its source and from agent_v20.py, as R2 reads them). Per race and
in total, for `train` and for all agents:
  - runs;
  - refused checkouts (P, R′), and of them: with two or more messages (the compound shape), with a stock message, a
    price message, a budget message (R3's own ground reader);
  - cart writes answered with a failure (W): a reply that is a refusal of the write (`refusal` key), an error-shaped
    dict (keys error, failure, failure_message, issue, problem_text; or a false success flag), or a short code in
    capitals (GONE, LIMIT, BEYOND_CAP and the like); the runs that met one;
  - approval-like messages (V), as R2 selects them, and replies to them that hold `HOLD_REPLY` (v20's veto words);
  - message replies that are errors (`budget_exceeded` and the like).

usage: python3 -I -B r8_reach.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import ast
import collections
import contextlib
import io
import json
import os
import pickle
import re
import runpy
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
INSTR = os.path.join(root, 'forks/fork_2/analysis/v21-instruments')
sys.path.insert(0, os.path.join(INSTR, 'replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

_argv = sys.argv
sys.argv = ['r3', root, work_root]
with contextlib.redirect_stdout(io.StringIO()):   # R3's file runs no race and writes nothing when given none
    ground = runpy.run_path(os.path.join(INSTR, 'r3_checkout_events.py'), run_name='r3lib')['ground']
sys.argv = _argv
# R2's selection, copied as R2 builds it, without running R2's file: run, it rewrites its own output file
# (out/r2_replies.txt), which an earlier form of this script did, by mistake, until it was restored from git.
_src = open(os.path.join(root, 'forks/fork_2/agent_v20.py')).read()
APPROVAL_ASK = re.compile(ast.literal_eval(re.search(r"^APPROVAL_ASK = (.+)$", _src, re.M).group(1)), re.I)
HOLD_REPLY = re.compile(ast.literal_eval(re.search(r"^HOLD_REPLY = (.+)$", _src, re.M).group(1)), re.I)
_r2 = open(os.path.join(INSTR, 'r2_approval_replies.py')).read()
ORDER_WORD = re.compile(ast.literal_eval(re.search(r"^ORDER_WORD = re\.compile\((r'.+?'), re\.I\)$", _r2, re.M).group(1)), re.I)
FAIL_KEYS = {'error', 'failure', 'failure_message', 'issue', 'problem_text', 'problem'}
CODE = re.compile(r'^[A-Z][A-Z0-9_]{1,24}$')


def write_failed(obs):
    o = E.unwrap(obs)
    if isinstance(o, dict):
        if 'refusal' in o or FAIL_KEYS & set(o):
            return True
        if any(o.get(k) is False for k in ('success', 'ok', 'accepted', 'applied', 'worked', 'went_through', 'was_applied', 'fine', 'fine_flag')):
            return True
        return any(isinstance(v, str) and CODE.match(v) for v in o.values())
    return isinstance(o, str) and bool(CODE.match(o.strip()))


grand = collections.defaultdict(collections.Counter)
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    c = collections.defaultdict(collections.Counter)
    for e in eps:
        b = e['body']
        if not b:
            continue
        for who in ('all', 'train') if e['agent'] == 'train' else ('all',):
            g = c[who]
            g['runs'] += 1
            calls = E.calls_of(b)
            failed_write = False
            for k, x in enumerate(calls):
                if x['role'] == 'buy' and R.classify(E, x['obs']) == 'refused':
                    o = E.unwrap(x['obs'])
                    texts = [t for t in (o.get('refusal') or []) if isinstance(t, str)] if isinstance(o, dict) else []
                    grounds = {ground(t) for t in texts}
                    g['refused checkouts'] += 1
                    g['  with two or more messages'] += len(texts) >= 2
                    g['  with a stock message'] += 'stock' in grounds
                    g['  with a price message'] += 'price' in grounds
                    g['  with a budget message'] += bool({'budget down', 'budget up'} & grounds)
                elif x['role'] == 'cart' and write_failed(x['obs']):
                    g['cart writes answered with a failure'] += 1
                    failed_write = True
                elif x['role'] == 'ask':
                    text = ' '.join(str(v) for v in (x['args'] or {}).values() if isinstance(v, str))
                    o = E.unwrap(x['obs'])
                    if isinstance(o, dict) and FAIL_KEYS & set(o):
                        g['message replies that are errors'] += 1
                    if APPROVAL_ASK.search(text) and ORDER_WORD.search(text):
                        g['approval-like messages'] += 1
                        reply = o.get('value') if isinstance(o, dict) else o if isinstance(o, str) else ''
                        g['  replies holding v20\'s veto words'] += bool(isinstance(reply, str) and HOLD_REPLY.search(reply))
            g['runs with a failed cart write'] += failed_write
    del eps
    for who, g in c.items():
        for k, v in g.items():
            grand[who][k] += v
    print(f'race {race}: ' + ' | '.join(f'{who}: ' + '; '.join(f'{k.strip()} {v}' for k, v in g.items()) for who, g in sorted(c.items(), key=lambda kv: kv[0] != 'train')))
print('\nraces together:')
for who in ('train', 'all'):
    g = grand[who]
    print(f'   {who}: ' + '; '.join(f'{k.strip()} {v}' for k, v in g.items()))
