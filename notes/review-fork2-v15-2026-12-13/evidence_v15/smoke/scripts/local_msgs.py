# Local smokes v12-v15: per episode, messages sent (ask/late_ask events + gate/code_gate notes), the limit, unused
# messages, late asks (after the checkout check), choose-gate messages; capped episodes excluded.
import json, glob, os, collections
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
out = json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/outcomes.json'))
excl = {k: set(v) for k, v in out['excluded'].items()}
GROUPS = {'v12': ['run64-f2v12-subject-replica', 'run65-f2v12-basket4-subject'],
          'v13': ['run66-f2v13-subject-replica', 'run67-f2v13-basket4-subject'],
          'v14': ['run68-f2v14-subject-replica', 'run69-f2v14-basket4-subject', 'run70-f2v14-subject-replica-rerun', 'run71-f2v14-basket4-rerun'],
          'v15': ['run72-f2v15-subject-replica', 'run73-f2v15-basket4-subject']}
for v, runs in GROUPS.items():
    c = collections.Counter(); lines = []
    for run in runs:
        for f in sorted(glob.glob(EV + run + '/events/*.json')):
            ep = 'X0:' + os.path.basename(f)[3:-5]
            if ep in excl.get(run, ()):
                continue
            ev = json.load(open(f))
            brief = next((e['brief'] for e in ev if e['kind'] == 'brief'), {})
            lim = brief.get('messages') or 0
            asks = [e for e in ev if e['kind'] == 'ask']
            late = [e for e in ev if e['kind'] == 'late_ask']
            # 'ask' events include gate messages (they are logged as ask too); late_ask duplicates an ask
            gate_msgs = [e for e in ev if e['kind'] in ('gate', 'code_gate') and e.get('stage') == 'choose' and isinstance(e.get('call'), dict) and e['call'].get('tool') == (brief.get('roles') or {}).get('ask')]
            sent = len(asks)
            c['episodes'] += 1
            c['messages sent'] += sent
            c['limit total'] += lim
            c['episodes leaving >=1 message unused'] += sent < lim
            c['unused messages'] += max(0, lim - sent)
            c['episodes with a choose-gate message'] += bool(gate_msgs)
            c['late asks (after checkout check)'] += len(late)
            c['episodes with a late ask'] += bool(late)
            if sent < lim:
                lines.append((run[:5], ep[3:40], f'{sent}/{lim}'))
    print(v, dict(c))
    for l in lines:
        print('     unused:', l)
