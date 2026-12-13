import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Search and reach: on tasks where some run of ANOTHER agent passed with an order, how far each run got with one of
those accepted listings (shown in a result, opened, carted, ordered), and search habits (department filters, pages,
stated values used as query words).
Usage: python3 -I -B reach.py RUNS.pkl [...]"""
import collections, re
from common import *
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    for part in ('one', 'several', 'all'):
        for a in AG:
            c = collections.Counter(); n = 0
            for r in runs:
                if r['agent'] != a or (part != 'all' and shape[r['task']] != part): continue
                acc = set().union(set(), *[x['order'] for x in by_task[r['task']] if x['agent'] != a and x['passed'] and x['placed']])
                if not acc: continue
                n += 1
                lvl = ('ordered' if r['order'] & acc and r['placed'] else 'carted' if r['carted'] & acc else 'opened' if r['opened'] & acc else 'shown' if r['seen'] & acc else 'never shown')
                c[lvl] += 1
                c['pass|' + lvl] += r['passed']
                c['declined|' + lvl] += not r['placed']
            print(f'  {part:7s} {a:8s} runs on tasks another agent passed with an order: {n}; ' + ', '.join(f'{k} {c[k]} (passed {c["pass|" + k]}, declined {c["declined|" + k]})' for k in ('ordered', 'carted', 'opened', 'shown', 'never shown')))
    print('  search habits')
    for a in AG:
        mine = [r for r in runs if r['agent'] == a]
        q = [x for r in mine for x in r['queries']]
        dept = sum(1 for _, d, _ in q if d); paged = sum(1 for _, _, p in q if p); free = sum(1 for w, _, _ in q if w)
        # stated values in queries: words of requirement replies (heard) that appear in later queries
        used = 0; heardruns = 0
        for r in mine:
            if not r['heard']: continue
            heardruns += 1
            words = set()
            for (m, rep), k in zip(r['pairs'], r['classes']):
                if k == 'requirement':
                    words |= {w for w in re.findall(r'[a-z0-9]+', rep.lower()) if len(w) > 3}
            if any(wq & words for wq, _, _ in r['queries']):
                used += 1
        print(f'    {a:8s} search calls {len(q)}: with a department/category argument {dept / len(q):.0%}, paged {paged / len(q):.0%}, with free words {free / len(q):.0%}; runs with a stated requirement whose queries reuse its words {used}/{heardruns}')
