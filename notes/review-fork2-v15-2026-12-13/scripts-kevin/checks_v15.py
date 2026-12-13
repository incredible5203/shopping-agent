"""Assessment checks for the v15 reviews.

1. plan_count: the count the planner receives (`interview`), which the reserve does not enter.
2. source_identity: functions the reviews call source-identical, compared by AST with control/agent_v8.py (text).
3. t3254: the run72 `t-3254025544` trace around the checkout hold and the swap.
4. questions: property questions against messages naming no property, v14 (run68-69) against v15 (run72-73).

Usage: python3 -I checks_v15.py   (paths are absolute)
"""
import ast
import glob
import json
import sys

sys.dont_write_bytecode = True
FORK = '/work/_tensor/oro/private/oro/forks/fork_2'
sys.path.insert(0, FORK + '/analysis/tools')


def plan_count():
    lines = open(FORK + '/agent_v15.py').read().split('\n')
    print('== 1. the planner call in interview')
    for i, line in enumerate(lines, 1):
        if 'count = self.msg_limit - self.msg_used' in line or 'self.plan_lanes(max(count' in line:
            print(f'   agent_v15.py:{i}: {line.strip()}')


def source_identity():
    def fn(path, name):
        for n in ast.walk(ast.parse(open(path).read())):
            if isinstance(n, ast.FunctionDef) and n.name == name:
                return ast.dump(n, include_attributes=False)
    print('== 2. AST against the source')
    for name in ('unstated_need', 'tail', 'finish_keep', 'keep_messages', 'gate_due', 'gate_prompt', 'pick_swap'):
        a, b = fn(FORK + '/agent_v15.py', name), fn(FORK + '/control/agent_v8.py', name)
        print(f'   {name:16s}', 'absent in the source' if b is None else ('identical' if a == b else 'different'))


def t3254():
    f = [x for x in glob.glob(FORK + '/eval/run72-f2v15-subject-replica/events/*.json') if x.endswith('t-3254025544.json')][0]
    tr = json.load(open(f))
    tr = tr if isinstance(tr, list) else tr.get('trace') or []
    print('== 3. run72 t-3254025544 (turn texts and checks, clipped)')
    for i, e in enumerate(tr):
        if e.get('kind') in ('turn', 'check', 'silent_search') and (e.get('text') or e.get('kind') != 'turn'):
            print(f'   {i:2d} {e.get("kind")}: {(e.get("text") or json.dumps(e.get("got") or e.get("need")))[:170]}')


def questions():
    import failure_mechanisms as FMOD
    print('== 4. messages in the smokes')
    for name, runs in (('v14', ('run68-f2v14-subject-replica', 'run69-f2v14-basket4-subject')),
                       ('v15', ('run72-f2v15-subject-replica', 'run73-f2v15-basket4-subject'))):
        c = {'property question': 0, 'naming no property': 0}
        for r in runs:
            for f in glob.glob(f'{FORK}/eval/{r}/events/*.json'):
                tr = json.load(open(f))
                tr = tr if isinstance(tr, list) else tr.get('trace') or []
                for e in tr:
                    if e.get('kind') == 'ask':
                        c['property question' if FMOD.asked(e['q']) else 'naming no property'] += 1
        print(f'   {name}: {c}')


if __name__ == '__main__':
    plan_count()
    source_identity()
    t3254()
    questions()
