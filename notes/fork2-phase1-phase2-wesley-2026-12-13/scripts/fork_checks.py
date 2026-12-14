"""The fork's own offline checks, run read-only on two agent files, and where their outputs differ.

forks/fork_2/checks/ holds the builder's offline cases. This runs those that take only the agent's path (and, for
some, the replica's catalogue) on a base file and on a candidate, with `python3 -I -B` from the fork's folder, and
compares the two outputs. Nothing is written in the repository: outputs go to the folder given, which must be
outside it, and the checks run on copies of the two agent files made there (one of the checks loads the agent in a
way that writes bytecode beside it). Checks that write files of their own, or that need run records or the
practice pack, are left out and listed.

usage: python3 -I -B fork_checks.py BASE_AGENT CANDIDATE_AGENT OUT_DIR
"""
import difflib
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
ROOT = '/work/_tensor/oro/private/oro'
FORK = ROOT + '/forks/fork_2'
CATALOGUE = ROOT + '/notes/qualifying-replica/data/catalogue.jsonl.gz'
ONE = ['approval_proof', 'authority_r1_r2', 'budgets', 'caps', 'ceiling', 'd123_replay', 'evidence', 'finish', 'finish_rule', 'heard_named', 'hearing_layer', 'interview', 'items',
       'nested_schemas', 'no_wrong_decline', 'order_gate', 'overrule_strict', 'pick_code', 'picks', 'plan_room', 'process_steps', 'purchase_validation', 'refusals', 'review_v4_cases',
       'review_v5_cases', 'silent_search', 'source_width', 'step_wordings', 'twin_keys', 'twin_pair', 'vocab_binding']
TWO = ['check_overrule', 'choose_told', 'decline_tasks', 'decline_verify', 'late_buy', 'near_hold_cases', 'reading']
LEFT_OUT = ['brief_conflicts', 'cost_replay', 'held_back_reveals', 'hidden_needs', 'lead_allocation', 'race_shopper', 'review_v10_cases', 'review_v9_cases', 'subject_shopper', 'value_match']
base, cand, out_dir = (os.path.abspath(p) for p in sys.argv[1:4])
assert not out_dir.startswith(ROOT), 'the output folder must be outside the repository'
os.makedirs(out_dir + '/base', exist_ok=True)
os.makedirs(out_dir + '/candidate', exist_ok=True)
named = (base, cand)
copies = []
for side, path in (('base', base), ('candidate', cand)):
    os.makedirs(f'{out_dir}/agents/{side}', exist_ok=True)
    copies.append(shutil.copy(path, f'{out_dir}/agents/{side}/{os.path.basename(path)}'))
base, cand = copies


def run(job):
    side, name, agent = job
    args = ['python3', '-I', '-B', f'checks/{name}.py', agent] + ([CATALOGUE] if name in TWO else [])
    try:
        got = subprocess.run(args, cwd=FORK, capture_output=True, text=True, timeout=600)
        text = got.stdout + got.stderr
    except subprocess.TimeoutExpired:
        text = 'timed out\n'
    open(f'{out_dir}/{side}/{name}.out', 'w').write(text)
    return side, name, text


jobs = [(side, name, agent) for name in ONE + TWO for side, agent in (('base', base), ('candidate', cand))]
with ThreadPoolExecutor(8) as pool:
    got = {(side, name): text for side, name, text in pool.map(run, jobs)}
last = lambda t: next((l.strip() for l in reversed(t.strip().split('\n')) if l.strip()), '')[:90]
same = [n for n in ONE + TWO if got['base', n] == got['candidate', n]]
diff = [n for n in ONE + TWO if got['base', n] != got['candidate', n]]
print(f'base      {os.path.relpath(named[0], ROOT)}\ncandidate {os.path.relpath(named[1], ROOT)}')
print(f'checks run on both: {len(ONE + TWO)}; the same output: {len(same)}; different: {len(diff)}; left out (they write files or need run records): {", ".join(LEFT_OUT)}')
print('the same: ' + '; '.join(f'{n} [{last(got["base", n])}]' for n in same))
for n in diff:
    print(f'\n=== {n}\n   base:      {last(got["base", n])}\n   candidate: {last(got["candidate", n])}')
    for line in difflib.unified_diff(got['base', n].split('\n'), got['candidate', n].split('\n'), 'base', 'candidate', lineterm='', n=0):
        if not line.startswith(('---', '+++', '@@')):
            print('      ' + line[:260])
