"""Race exposure of reorder_lane's only non-wide entry: a pacing reply to a stacked question that also carries a requirement.

For sasu_v8 (whose question width and lead rules v12 now shares) in races 49-51:
 - stacked property questions (2-3 properties, source templates) and their replies;
 - replies matching the pacing phrase pool (regex copied from the repo's analysis/tools/shopper_replies.py PACING);
 - among them, replies whose text appears in few tasks (task-specific, so it may carry a requirement), and whether
   they name one of the asked properties or another one.
Also: how often a stacked question is followed later in the run by another question about the same item.
"""
import gzip
import json
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-a2-residue')
import race_questions as rq  # noqa: E402

PACING = re.compile(r"just the first|ask the first|the first of those|most pressing|apiece|leave the rest|one at a|in turn|"
                    r"one question|single (?:enquiry|query|question)|its own turn|slow the pace|pace it", re.I)


def labels_of(text):
    hit = rq.Q.match(text.strip())
    if not hit:
        return None, []
    body = hit.group(1)
    if ' or ' in body:
        head, last = body.rsplit(' or ', 1)
        return hit.group(2), [x.strip() for x in head.split(', ')] + [last.strip()]
    return hit.group(2), [body.strip()]


def main():
    runs = []
    for race, rdir in rq.RACES.items():
        for eid, _, _ in rq.episodes(rq.H / rdir, rq.AGENTS['sasu_v8']):
            b = json.load(gzip.open(rq.H / rdir / 'raw' / 'feedback' / eid[:2] / f'{eid}.json.gz'))['body']
            pairs = [(st.get('message'), st.get('shopper_message')) for st in b.get('interaction') or [] if st.get('message')]
            runs.append({'race': race, 'task': b.get('task_id'), 'pairs': pairs})
    spread = defaultdict(set)
    for r in runs:
        for _, rep in r['pairs']:
            if rep:
                spread[(r['race'], ' '.join(str(rep).lower().split()))].add(r['task'])
    c = Counter()
    examples = []
    for r in runs:
        qs = [(labels_of(msg), rep) for msg, rep in r['pairs']]
        for i, ((item, labels), rep) in enumerate(qs):
            if len(labels) < 2:
                continue
            c[f'stacked {len(labels)}'] += 1
            later_same = any(it == item for (it, ls), _ in qs[i + 1:] if ls)
            c[f'stacked {len(labels)}, later question same item'] += later_same
            text = str(rep or '')
            if not PACING.search(text):
                continue
            c[f'stacked {len(labels)}, pacing reply'] += 1
            n_tasks = len(spread[(r['race'], ' '.join(text.lower().split()))])
            if n_tasks >= 5:
                c[f'stacked {len(labels)}, pacing reply, generic (5+ tasks)'] += 1
                continue
            low = text.lower()
            asked = [l for l in labels if l.lower() in low]
            c[f'stacked {len(labels)}, pacing reply, task-specific'] += 1
            c[f'stacked {len(labels)}, pacing reply, task-specific, names an asked label'] += bool(asked)
            c[f'stacked {len(labels)}, pacing reply, task-specific, later question same item'] += later_same
            examples.append((r['race'], r['task'], labels, text[:220], asked, later_same))
    for k in sorted(c):
        print(k, c[k])
    print()
    for e in examples[:60]:
        print(e)
    print('task-specific pacing examples:', len(examples))


if __name__ == '__main__':
    main()
