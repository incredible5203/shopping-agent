"""MEASURED: how the fork_2 brief model labels process steps on the suite-160 qualifying requests (same suite as races
49-51), from the recorded 'brief' events of every local eval run (read-only)."""
import json, glob, os, collections
B = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
tot = collections.Counter(); per = collections.defaultdict(collections.Counter); ex = {}
allk = collections.Counter(); nb = 0
for f in sorted(glob.glob(B + '/*/events/*.json')):
    run = f.split('/')[-3]
    for ev in json.load(open(f)):
        if ev.get('kind') != 'brief': continue
        nb += 1
        for p in ev['brief'].get('process') or []:
            if isinstance(p, dict): allk[(p.get('when'), p.get('messages'))] += 1
        if 'replica' not in run: continue
        t = os.path.basename(f)[3:-5]; tot[t] += 1
        for p in ev['brief'].get('process') or []:
            if isinstance(p, dict):
                per[t][p.get('when')] += 1; ex.setdefault((t, p.get('when')), p.get('step'))
print('all briefs', nb, 'process steps by (when, messages):', dict(allk))
print('replica single-task episodes', sum(tot.values()), 'tasks', len(tot))
ch = 0
for t in sorted(per):
    print(f"  {t}: {dict(per[t])} of {tot[t]} briefs; e.g. {ex.get((t, 'choose')) or ex.get((t, 'order'))}")
    ch += per[t].get('choose', 0)
print(f'choose-labelled briefs {ch}/{sum(tot.values())} = {ch/sum(tot.values()):.3f} -> {90*ch/sum(tot.values()):.1f} per 90 tasks')
