"""Can finishing calls be read without the role table? Rule: the last call of a placed_order run is a buy, of a declined
run a refuse; a tool (with its string arguments' value set for mode tools) is labelled by the majority of terminal uses.
Mode key = an argument whose value set over terminal calls has <= 3 values and splits buy/refuse. Compared with the
replay engine's role table on every call of races 49-52; and which finishing tool names were new in each race.
Usage: python3 -I -B derive_finish_roles.py"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
import collections, glob, gzip, json
import g1_race_measures as G
E = G.E
H = '/work/_tensor/oro/harvest'
RAWS = {49: f'{H}/race49-2026-12-10/raw', 50: f'{H}/race50-2026-12-11/raw', 51: f'{H}/race51-2026-12-12/raw',
        52: f'{H}/race52-2026-12-13/raw2'}
seen_before = set()
for race, raw in RAWS.items():
    bodies = [json.load(gzip.open(f))['body'] for f in glob.glob(f'{raw}/feedback/*/*.json.gz')]
    term = collections.defaultdict(collections.Counter)      # (world, tool) -> role counts at terminal calls
    modeval = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for b in bodies:
        t = b['termination_code']
        if t not in ('placed_order', 'declined') or not b['interaction']:
            continue
        c = b['interaction'][-1]['calls'][-1]
        role = 'buy' if t == 'placed_order' else 'refuse'
        w = (b.get('family') or '')[:8]
        term[(w, c['tool_name'])][role] += 1
        for k, v in (c.get('args') or {}).items():
            if isinstance(v, str):
                modeval[(w, c['tool_name'])][k][(v, role)] += 1
    derived = {}
    for key, cnt in term.items():
        if len(cnt) == 1 or min(cnt.values()) <= 0.02 * sum(cnt.values()):
            derived[key] = ('plain', cnt.most_common(1)[0][0])
        else:
            best = None
            for k, vr in modeval[key].items():
                vals = {v for v, r in vr}
                if len(vals) <= 3:
                    m = {v: collections.Counter({r: n for (vv, r), n in vr.items() if vv == v}).most_common(1)[0][0] for v in vals}
                    if len(set(m.values())) == 2:
                        best = (k, m)
            derived[key] = ('mode', best) if best else ('mixed', dict(cnt))
    agree = collections.Counter(); bad = collections.Counter()
    for b in bodies:
        w = (b.get('family') or '')[:8]
        for s in b['interaction']:
            for c in s['calls']:
                table = G.role_of(c)
                d = derived.get((w, c['tool_name']))
                if d is None:
                    mine = None
                elif d[0] == 'plain':
                    mine = d[1]
                elif d[0] == 'mode':
                    mine = d[1][1].get(str((c.get('args') or {}).get(d[1][0])))
                else:
                    mine = '?'
                tb = table if table in ('buy', 'refuse') else None
                if tb == mine:
                    agree[tb] += 1
                else:
                    bad[(w, c['tool_name'], tb, mine)] += 1
    names = {k[1] for k in term}
    print(f'== race {race}: finishing tools by terminal calls {sorted(derived.items())}')
    print(f'   calls where derived role == role table: {dict(agree)}; disagreements: {dict(bad) or "none"}')
    print(f'   finishing tool names not seen in an earlier race: {sorted(names - seen_before)}')
    seen_before |= names
