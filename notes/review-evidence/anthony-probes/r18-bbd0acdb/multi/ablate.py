"""s6 ablate: leave-one-out over the normalisations that took a REAL recorded response to a correct purchase (chain.py).
Shows which steps are necessary on their own. Recorded REAL compile response + scripted relate/interpret."""
import copy, json, sys
sys.path.insert(0, '/tmp/oro-private-test-deps'); sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L  # noqa
import chain as C  # noqa
for engine, task, tag in (('M0', 't-0040fbe66b', 'haiku'), ('M0', 't-0040fbe66b', 'luna'), ('M0', 't-20fcb00ff0', 'haiku'), ('M0', 't-20fcb00ff0', 'luna')):
    row = [r for r in C.recorded()[(engine, task)] if tag in r['model']][0]
    base = json.loads(row['response']['choices'][0]['message']['content'])
    applied, c = [], copy.deepcopy(base)
    w = L.LiveWorld(task)
    for name in C.CHAINS[engine]:
        if C.NORMS[name](c, w, engine):
            applied.append(name)
            if C.run(engine, task, copy.deepcopy(c))['verdict'].get('category') == 'correct':
                break
    print('== %s %s %s: applied %s' % (engine, task, tag, ['%s[%s]' % (a, C.CLASS[a]) for a in applied]))
    for skip in applied:
        c = copy.deepcopy(base); w = L.LiveWorld(task)
        for name in applied:
            if name != skip:
                C.NORMS[name](c, w, engine)
        r = C.run(engine, task, c)
        why = r['detail'] or (r['stops'][-1][2] if r['stops'] else '')
        late = [x[:2] for x in r['late'][:2]]
        print('   without %-14s -> %-16s %s %s' % (skip, r['verdict']['category'], why[:110], late if r['verdict']['category'] != 'correct' and not r['detail'] else ''))
