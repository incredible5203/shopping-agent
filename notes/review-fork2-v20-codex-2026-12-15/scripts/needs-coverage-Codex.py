"""Measure accepted checkout coverage when building needs from public feedback.

Run python3 -I -B needs-coverage-Codex.py forks/fork_2 RACE REPLAY_DIR.
This reproduces needs.py's pre-replay role state before learn_roles().
Read only trusted eps and needs outputs of the local replay pipeline.
"""
import collections
import pickle
import sys
from pathlib import Path

fork, race, work = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(fork.resolve() / 'analysis' / 'e2-judge' / 'replay'))
import engine51 as E

with (work / f'eps{race}.pkl').open('rb') as f:
    eps = pickle.load(f)
with (work / f'needs{race}.pkl').open('rb') as f:
    needs = pickle.load(f)
passed = [e['body'] for e in eps if e['body'] and e['body']['passed'] and e['body']['termination_code'] == 'placed_order']
seen = sum(E.final_buy(E.calls_of(b)) is not None for b in passed)
print('race', race, 'accepted checkouts found before role learning', seen, 'of', len(passed))
print('tasks', len(needs), 'tasks with multiple replay sections', sum(len(n['sections']) >= 2 for n in needs.values()))
print('section count histogram', dict(sorted(collections.Counter(len(n['sections']) for n in needs.values()).items())))
