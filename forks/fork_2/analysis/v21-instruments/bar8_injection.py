"""I8's check on recorded traces: does bar 8 see a refused loop call sent again at once?

Kevin's Codex v20 review injected, in memory, an immediate repeat of each refusal into the six P2 traces with a
`starved` entry: v20-prep's bar 8 caught 1 of 6, and ignoring `loop_guess` caught 6 of 6. This repeats the check
with both scripts' own functions (read from their source, nothing else of them is run):
  - as recorded, every episode must pass under both readings (no re-send was made);
  - with the re-send injected, every episode must fail under the v21 reading.
The injected re-send is what the agent writes when it sends the loop's call again: the refused pair together with
the `loop_guess` entry written just before it, if there is one, placed directly after the `starved` entry.

usage: python3 -I -B bar8_injection.py RUN_DIR [RUN_DIR ...]
"""
import ast
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))


def functions(path, names):
    tree = ast.parse(open(path).read())
    space = {'ESTIMATES': ('loop_guess',)}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module(body=[node], type_ignores=[]), path, 'exec'), space)
    return space


old = functions(os.path.join(HERE, '..', 'v20-prep', 'run_lines.py'), ('refused_pairs', 'refusals'))
new = functions(os.path.join(HERE, 'run_lines.py'), ('refused_pairs', 'refusals', 'actions'))


def passes(space, trace):
    trace = space['actions'](trace) if 'actions' in space else trace
    return not space['refusals'](trace)[1]


def injected(trace):
    pairs = old['refused_pairs'](trace)
    marks = [i for i, e in enumerate(trace) if e.get('kind') == 'starved']
    if not pairs or not marks:
        return None
    pair = max(p for p in pairs if p < marks[0])
    start = pair - 1 if pair > 0 and trace[pair - 1].get('kind') == 'loop_guess' else pair
    return trace[:marks[0] + 1] + [dict(e) for e in trace[start:pair + 2]] + trace[marks[0] + 1:]


rows, bad = [], 0
for run in sys.argv[1:]:
    for line in open(os.path.join(run, 'episodes.jsonl')):
        ep = json.loads(line)
        path = os.path.join(run, 'events', f"{ep['slot']}-{ep['task']}.json")
        trace = [e for e in json.load(open(path)) if isinstance(e, dict)] if os.path.exists(path) else []
        if not any(e.get('kind') == 'starved' for e in trace):
            continue
        hurt = injected(trace)
        with_guess = hurt is not None and any(e.get('kind') == 'loop_guess' for e in hurt[[i for i, e in enumerate(hurt) if e.get('kind') == 'starved'][0] + 1:][:1])
        row = (os.path.basename(run), ep['task'][:28], passes(old, trace), passes(new, trace),
               passes(old, hurt), passes(new, hurt), with_guess)
        rows.append(row)
        bad += (not row[2]) or (not row[3]) or row[5]
print('run, basket: recorded passes (v20-prep / v21); injected re-send passes (v20-prep / v21); injected re-send begins with loop_guess')
for r in rows:
    print('  %s %s: recorded %s / %s; injected %s / %s; loop_guess first %s' % r)
caught_old = sum(1 for r in rows if not r[4])
caught_new = sum(1 for r in rows if not r[5])
print(f'episodes with a starved entry: {len(rows)}; injected re-sends caught: v20-prep {caught_old}, v21 {caught_new}')
print('result:', 'PASS (recorded traces pass both readings; v21 catches every injected re-send)' if rows and not bad else 'FAIL')
sys.exit(0 if rows and not bad else 1)
