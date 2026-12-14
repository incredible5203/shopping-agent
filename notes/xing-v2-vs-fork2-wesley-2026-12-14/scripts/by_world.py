"""Per world: an agent against a reference and the harvested median, with the kind of shopper the world has.

The kind of shopper is read from the replies of every harvested agent in the world: 'pacing' when list questions
(two or more properties) are answered with a one-at-a-time reply more often than any question is answered with a
did-not-follow reply, 'confusion' in the reverse case. Reply patterns are those of the phase 2 study
(../fork2-phase1-phase2-wesley-2026-12-13/scripts/questions.py) with fork_2's reply classifier before them.

usage: python3 -I -B by_world.py CACHE RACES AGENT[,AGENT...] REFERENCE
"""
import collections
import pickle
import re
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/fork2-phase1-phase2-wesley-2026-12-13/scripts')
PACING = re.compile(r"one (?:at a time|thing at a time|question at a time|by one)|single file|single (?:matter|item|question|thing|query|enquiry)|(?:just|only) (?:the )?(?:one|a single|the first|the next)|on its own|one (?:thing|matter|question|query) (?:at|per|now|each)|"
                    r"don't stack|not stack|stack your|hold (?:back )?the (?:rest|others)|hold the rest|separate your|space (?:out|them)|between questions|each as it comes|first (?:matter|question|thing|one)|"
                    r"in order|slow down|take it gently|per round|one in front|queue|too many (?:questions|sails|things)|before the second|crowded plate|too much at once|all at once", re.I)
CONFUSED = re.compile(r"haven't a clue|what you meant|what you're getting at|give it (?:me )?(?:another go|again)|puzzle out|slipped through|didn't (?:catch|follow|quite)|did not (?:catch|follow)|lost me|"
                      r"make (?:head|sense)|beyond me|over my head|can't make out|couldn't make out|say (?:it|that) again|run that by me|not sure what you|don't (?:follow|understand)|do not (?:follow|understand)|rephrase|come again|"
                      r"what do you mean|mean by that|not following|simpler", re.I)

cache, races, agents, ref = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(','), sys.argv[4]
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
pct = lambda a, b: f'{100 * a / b:3.0f}%' if b else '  - '


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    if not m:
        return []
    return [p for p in (x.strip(' ,.?').lower() for x in re.split(r',|\bor\b|\band\b|/', m.group(1))) if p]


worlds = sorted({(r['race'], r['world']) for r in runs})
kind = {}
print('== 1. worlds ==')
print('   race world     budget  tasks one/several  steps(median limit)  list questions paced   any question not followed   kind       first finish refused   field pass   held-back tasks')
for n, w in worlds:
    g = [r for r in runs if r['world'] == w]
    lists = [m for r in g for m in r['msgs'] if len(listed(m['text'])) >= 2]
    singles = [m for r in g for m in r['msgs'] if len(listed(m['text'])) == 1]
    allq = lists + singles
    paced = sum(bool(PACING.search(m['reply'])) and not CONFUSED.search(m['reply']) for m in lists)
    paced1 = sum(bool(PACING.search(m['reply'])) and not CONFUSED.search(m['reply']) for m in singles)
    conf = sum(bool(CONFUSED.search(m['reply'])) for m in allq)
    kind[w] = 'pacing' if paced / max(len(lists), 1) > conf / max(len(allq), 1) else 'confusion'
    tasks = {r['task']: r for r in g}
    one = sum(1 for t in tasks.values() if t['shape'] == 'one')
    held = sum(1 for t in tasks.values() if t['held_spread'])
    print(f"   {n}   {w[:8]}   {g[0]['budget']}      {one:2d}/{len(tasks) - one:<2d}             {statistics.median(t['limit'] for t in tasks.values()):5.0f}            {pct(paced, len(lists))} of {len(lists):5d} (singles {pct(paced1, len(singles))})   {pct(conf, len(allq))} of {len(allq):5d}        {kind[w]:9s}  {pct(sum(r['first_end_note'] for r in g), len(g))}                 {pct(sum(r['passed'] for r in g), len(g))}        {held} of {len(tasks)}")

print(f'\n== 2. per world: passes of 60 against {ref} and the harvested median; outcome classes; hearing ==')
print(f"   {'world':16s} {'kind':9s} b  {'agent':10s} pass (one/several)   vs {ref[:7]:7s} vs median   declined  req-not-met  not-best  process   held heard one / several   first q single (one-item)   steps left at first finish (one / several)")
tot = collections.defaultdict(lambda: collections.Counter())
for n, w in worlds:
    g = [r for r in runs if r['world'] == w]
    per = collections.Counter()
    for r in g:
        per[r['agent']] += r['passed']
    med = statistics.median(per.values())
    for a in agents + ([ref] if ref not in agents else []):
        x = [r for r in g if r['agent'] == a]
        if not x:
            continue
        one = [r for r in x if r['shape'] == 'one']
        sev = [r for r in x if r['shape'] != 'one']
        def heard(rs):
            hd = sum(len(r['held_spread']) for r in rs)
            return f"{pct(sum(len(r['held_spread'] & r['heard_spread']) for r in rs), hd)} {hd:3d}"
        cc = collections.Counter(r['category'] for r in x if not r['passed'])
        fe1 = [r['limit'] - r['first_end_step'] for r in one if r['first_end_step']]
        fe2 = [r['limit'] - r['first_end_step'] for r in sev if r['first_end_step']]
        asked = [r for r in one if r['msgs']]
        p = sum(r['passed'] for r in x)
        print(f"   r{n} {w[:8]:11s} {kind[w]:9s} {g[0]['budget']}  {a:10s} {p:3d}  ({sum(r['passed'] for r in one):2d}/{len(one):<2d} {sum(r['passed'] for r in sev):2d}/{len(sev):<2d})   {p - per[ref]:+4d}       {p - med:+5.1f}      {sum(r['term'] == 'declined' for r in x):3d}       {cc['request_not_met']:3d}        {cc['not_the_best_option']:3d}      {cc['process_requirement_missed']:3d}     {heard(one)} / {heard(sev)}        {pct(sum(len(listed(r['msgs'][0]['text'])) == 1 for r in asked), len(asked))}                     {statistics.median(fe1) if fe1 else 0:4.1f} / {statistics.median(fe2) if fe2 else 0:4.1f}")
        key = (a, kind[w])
        tot[key]['worlds'] += 1
        tot[key]['pass'] += p
        tot[key]['ref'] += per[ref]
        tot[key]['med'] += med
        tot[key]['one'] += sum(r['passed'] for r in one)
        tot[key]['one_n'] += len(one)
        tot[key]['sev'] += sum(r['passed'] for r in sev)
        tot[key]['sev_n'] += len(sev)
    print()
print('== 3. by kind of world (sums over the worlds an agent ran) ==')
print(f"   {'agent':10s} kind       worlds  passes per world   vs {ref} per world   vs median per world   one-item pass rate   several-item pass rate")
for (a, k), c in sorted(tot.items()):
    print(f"   {a:10s} {k:9s}  {c['worlds']:3d}     {c['pass'] / c['worlds']:5.1f}             {(c['pass'] - c['ref']) / c['worlds']:+5.1f}                  {(c['pass'] - c['med']) / c['worlds']:+5.1f}              {pct(c['one'], c['one_n'])}                 {pct(c['sev'], c['sev_n'])}")
