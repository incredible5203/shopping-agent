import pickle, re, collections, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
PROP = re.compile(r'^\s*What (.+?) would you like for (?:the|your) (.+?)(?:, for example .*)?\?\s*$', re.S)
CACHE = {49: '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/race49.pkl',
         50: '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/race50.pkl',
         51: '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/r51.pkl'}
agent = sys.argv[1] if len(sys.argv) > 1 else 'sasu_v8'
for race in (49, 50, 51):
    runs = pickle.load(open(os.path.join(HERE, f'msgs{race}.pkl'), 'rb'))
    # task size (b): modal placed-order size across all agents, from the earlier loader's cache (order sets only)
    old = pickle.load(open(CACHE[race], 'rb'))
    sizes = collections.defaultdict(collections.Counter)
    for r in old:
        if str(r.get('placed')) == 'True' and r.get('order'):
            sizes[r['task']][len(r['order'])] += 1
    several_b = {t for t, c in sizes.items() if c.most_common(1)[0][0] > 1}
    mine = [r for r in runs if r['agent'] == agent]
    out = collections.Counter()
    examples = collections.Counter()
    for r in mine:
        props = [m for m in r['msgs'] if PROP.match(m['text'] or '')]
        items = {' '.join(PROP.match(m['text']).group(2).lower().split()) for m in props}
        sev_a = len(items) >= 2
        sev_b = r['task'] in several_b
        nonp = [m for m in r['msgs'] if not PROP.match(m['text'] or '')]
        for lab, sev in (('runlevel', sev_a), ('tasklevel', sev_b)):
            if sev:
                out[(lab, 'runs')] += 1
                out[(lab, 'msgs')] += len(r['msgs'])
                out[(lab, 'nonprop')] += len(nonp)
                out[(lab, 'runs_with_nonprop')] += bool(nonp)
        for m in nonp:
            examples[(m['text'] or '')[:110]] += 1
    print(f'race {race} {agent}: runs {len(mine)}, tasks several(b) {len(several_b)}/{len(sizes)}')
    for lab in ('runlevel', 'tasklevel'):
        print(f'   {lab}: runs {out[(lab,"runs")]}, messages {out[(lab,"msgs")]}, non-property {out[(lab,"nonprop")]}, runs with one {out[(lab,"runs_with_nonprop")]}')
    allm = sum(len(r['msgs']) for r in mine); alln = sum(1 for r in mine for m in r['msgs'] if not PROP.match(m['text'] or ''))
    print(f'   all runs: messages {allm}, non-property {alln}')
    for t, n in examples.most_common(6):
        print('     ', n, repr(t))
