"""Reproduce the reviewer's R2 run classification (their item-word regexes, re-typed from their common.py) with my own
loader and estimators, to check the cited numbers (race 51: pass 12.1% vs 38.2%; agent+task FE -7.1% SE 5.0%) and to
add the task-only (within-task) estimate they did not print."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F5')
import common as C  # noqa: E402

QUESTION = re.compile(r"(?:what|which) (.+?) (?:would you like|do you want|should|are you after|do you prefer)"
                      r"(?: (?:for|on|with) (?:the |your |each |these |those )?(.+?))?\?", re.I)
LEAD = re.compile(r"(?:for|regarding|about|on) (?:the |your |each )?([^,?]{2,60}),", re.I)
STOP = {'the', 'a', 'an', 'and', 'or', 'of', 'for', 'your', 'my', 's', 'set', 'sets', 'pair', 'pairs', 'item', 'items',
        'one', 'each', 'these', 'those', 'new', 'some'}


def words(text):
    out = set()
    for w in re.findall(r'[a-z]+', str(text or '').lower()):
        if w in STOP or len(w) < 3:
            continue
        out.add(w[:-1] if w.endswith('s') and len(w) > 4 else w)
    return out


def item_words(message):
    out = set()
    for hit in QUESTION.finditer(message):
        out |= words(hit.group(2) or '')
    if not out:
        lead = LEAD.match(message.strip())
        if lead:
            out = words(lead.group(1))
    return out


def main():
    for race in (49, 50, 51):
        runs, by, several, held = C.prepare(race)
        rows = []
        for r in runs:
            t = r['task']
            if not several[t] or not held[t]:
                continue
            qs = [m for (m, _), a in zip(r['pairs'], r['asked']) if a]
            if len(qs) < 2:
                continue
            w0, w1 = item_words(qs[0]), item_words(qs[1])
            if not w0 or not w1:
                continue
            rows.append({'agent': r['agent'], 'task': t, 'run': id(r), 'breadth': 0 if (w0 & w1) else 1,
                         'share': len(r['heard'] & held[t]) / len(held[t]), 'pass': int(r['passed'])})
        b = [x for x in rows if x['breadth']]
        d = [x for x in rows if not x['breadth']]
        print(f'== race {race}: breadth {len(b)}, depth {len(d)}; pass {sum(x["pass"] for x in b) / len(b):.1%} vs '
              f'{sum(x["pass"] for x in d) / len(d):.1%}; share {sum(x["share"] for x in b) / len(b):.1%} vs {sum(x["share"] for x in d) / len(d):.1%}')
        for k in ('share', 'pass'):
            out = []
            for name in ('pooled', 'task', 'agent', 'agent+task', 'agent x task'):
                bb, se, nid = C.fe(rows, 'breadth', k, C.FK[name], C.CL)
                out.append(f'{name} {bb:+.1%} (SE task {se.get("task", float("nan")):.1%}, agent {se.get("agent", float("nan")):.1%}, 2way {se.get("twoway", float("nan")):.1%})')
            print(f'   {k}: ' + '; '.join(out))


if __name__ == '__main__':
    main()
