"""Local smokes run53-73: every pick_swap / silent_search event that moved a line, and whether a later model turn put
the old line back (a revert). Also the episode outcome and steps used vs limit. Usage: python3 -I -B pickswap_revert.py"""
import json, glob, os, re, collections
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
out = collections.Counter()
for d in sorted(glob.glob(EV + '/run*')):
    m = re.match(r'run(\d+)', os.path.basename(d))
    if not m or int(m.group(1)) < 53:
        continue
    epis = {}
    try:
        for line in open(d + '/episodes.jsonl'):
            e = json.loads(line); epis[e['task']] = e
    except Exception:
        pass
    for f in sorted(glob.glob(d + '/events/*.json')):
        ev = json.load(open(f))
        brief = next((e['brief'] for e in ev if e.get('kind') == 'brief'), {}) or {}
        end = next((e for e in ev if e.get('kind') == 'end'), {}) or {}
        task = os.path.basename(f)[3:-5]
        for i, e in enumerate(ev):
            if e.get('kind') not in ('pick_swap', 'silent_search') or not e.get('moved'):
                continue
            old, new = e['line'], e['best']
            later = [x for x in ev[i + 1:] if x.get('kind') == 'turn']
            back = any(old in c.get('arguments', '') and re.search(r'plus|add|"quantity": ?[1-9]|count_needed', c.get('arguments', '')) and 'discard' not in c.get('arguments', '') for x in later for c in x.get('calls') or [])
            out[(e['kind'], 'moved')] += 1
            if back:
                out[(e['kind'], 'reverted by the model')] += 1
            ep = epis.get(task, {})
            verdict = (ep.get('verdict') or {}).get('category') if ep else None
            print(os.path.basename(d)[:30], task[:60], e['kind'], old, '->', new, 'reverted' if back else '', '| steps', end.get('steps'), 'of', brief.get('steps'), '| verdict', verdict)
print(dict(out))
