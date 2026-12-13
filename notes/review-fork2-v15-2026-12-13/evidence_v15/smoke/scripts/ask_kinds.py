# Local smokes: split messages into choose-gate messages, property questions and other (capped episodes excluded).
import json, glob, os
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
out = json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/outcomes.json')); excl = {k: set(v) for k, v in out['excluded'].items()}
G = {'v13': ['run66-f2v13-subject-replica', 'run67-f2v13-basket4-subject'],
     'v14': ['run68-f2v14-subject-replica', 'run69-f2v14-basket4-subject', 'run70-f2v14-subject-replica-rerun', 'run71-f2v14-basket4-rerun'],
     'v15': ['run72-f2v15-subject-replica', 'run73-f2v15-basket4-subject']}
for v, runs in G.items():
    tot = gate = prop = 0; other = []
    for run in runs:
        for f in glob.glob(EV + run + '/events/*.json'):
            ep = 'X0:' + os.path.basename(f)[3:-5]
            if ep in excl.get(run, ()):
                continue
            ev = json.load(open(f)); notes = set()
            for e in ev:
                if e['kind'] in ('gate', 'code_gate') and isinstance(e.get('call'), dict):
                    notes.update(x for x in (e['call'].get('args') or {}).values() if isinstance(x, str))
            for e in ev:
                if e['kind'] != 'ask':
                    continue
                tot += 1
                if e['q'] in notes: gate += 1
                elif e['q'].startswith('What ') and 'would you like' in e['q']: prop += 1
                else: other.append((run[:5], ep[3:30], e['q'][:90]))
    print(v, 'messages', tot, 'choose-gate messages', gate, 'property questions', prop, 'other', len(other), other)
