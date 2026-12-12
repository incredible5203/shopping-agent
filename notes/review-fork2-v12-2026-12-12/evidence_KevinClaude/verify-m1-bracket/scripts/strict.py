"""Strict held-back sets: a property counts for a run only if the requirement reply names exactly one of the
properties the message asked, and that property is not a word of the item phrase. Then the 1 vs 2+ table again."""
import sys, collections, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/scripts')
import core

def item_phrase(m):
    q = str(m).split('?')[0].lower()
    hits = re.findall(r'\bfor (?:the|your) ([^,?]+)', q) + re.findall(r'\bshould (?:the|your) (.+?) have\b', q)
    return ' '.join(hits)

def strict_load(race):
    runs, shape, held_broad, vocab = core.load(race)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    held = {}
    for t, g in by.items():
        c = collections.Counter()
        for r in g:
            got = set()
            for x in r['msgs']:
                if x['cls'] != 'requirement':
                    continue
                inter = [p for p in x['asked'] if p in x['said']]
                ip = item_phrase(x['m'])
                inter = [p for p in inter if not re.search(r'(?<![a-z])' + re.escape(p) + r'(?![a-z])', ip)]
                if len(inter) == 1:
                    got.add(inter[0])
            c.update(got)
        held[t] = {p for p, n in c.items() if n >= 2}
    return runs, shape, held

def fmt(c):
    n = sum(c.values())
    return f'n={n:5d}  ' + ', '.join(f'{a} {b/n:.0%}' for a, b in c.most_common(6)) if n else 'n=0'

if __name__ == '__main__':
    for race in (49, 50, 51):
        runs, shape, held = strict_load(race)
        out = collections.defaultdict(collections.Counter)
        for r in runs:
            sh = 'several' if shape[r['task']] > 1 else 'one-item'
            for x in r['msgs']:
                named = [p for p in x['asked'] if p in held[r['task']]]
                if not named:
                    continue
                c = x['cls']
                if c == 'requirement':
                    c = 'revealed one of them' if x['said'] & set(named) else 'revealed another'
                k = 'one named' if len(named) == 1 else '2+ named'
                out[(sh, k)][c] += 1
                out[('all', k)][c] += 1
        print(f'== race {race} strict held: {sum(len(v) for v in held.values())} properties')
        for k in [('all', 'one named'), ('all', '2+ named'), ('one-item', '2+ named'), ('several', '2+ named')]:
            print(f'   {k[0]:8s} {k[1]:10s} ' + fmt(out[k]))
