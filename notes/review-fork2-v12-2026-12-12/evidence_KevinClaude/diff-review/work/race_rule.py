"""Race check of the source's question rule (what v12 now implements), from public race feedback (read-only).

Per agent and task shape, in the race interactions:
- width of each property question (asked_properties), by message index and by messages left in the run;
- after a pacing reply to a stacked question: is the next message single, and about the same item ("for the X")?
  Are all later messages single?
- questions naming 4+ properties (the wide mode, where v12's reorder_lane departs from the source's).
Reuses the fork_2 analysis loaders (copied to scratch); nothing downloaded is executed.

Usage: python3 -I -B race_rule.py RAW_DIR CACHE.pkl [--agents NAME ...]
"""
import argparse
import collections
import os
import pickle
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

FOR = re.compile(r'\bfor (?:the|your|my) ([^?,.;]+?)(?:\?|$|,| - | and what)', re.I)


def item_of(message):
    hit = FOR.search(message.split('?')[0] + '?')
    return ' '.join(hit.group(1).lower().split()) if hit else ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('cache')
    ap.add_argument('--agents', nargs='*', default=['sasu_v8', 'train'])
    a = ap.parse_args()
    if os.path.exists(a.cache):
        runs = pickle.load(open(a.cache, 'rb'))
    else:
        runs = FD.load(a.raw)
        for r in runs:
            r['seen'] = r['opened'] = r['carted'] = None
        pickle.dump(runs, open(a.cache, 'wb'))
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    size = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        size[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    for name in a.agents:
        mine = [r for r in runs if r['agent'] == name]
        if not mine:
            continue
        for shape in ('one', 'several'):
            rs = [r for r in mine if size[r['task']] == shape]
            c = collections.Counter()
            width_by_pos = collections.defaultdict(collections.Counter)
            for r in rs:
                qs = [(m, rep, len(P.asked_properties(m))) for m, rep in r['pairs']]
                qs_prop = [q for q in qs if q[2] > 0]
                c['runs'] += 1
                c['messages'] += len(qs)
                c['questions'] += len(qs_prop)
                for i, (m, rep, n) in enumerate(qs_prop):
                    last = i == len(qs_prop) - 1
                    width_by_pos['last' if last else ('first' if i == 0 else 'middle')][min(n, 4)] += 1
                    if n >= 4:
                        c['wide4+'] += 1
                paced_at = None
                for i, (m, rep, n) in enumerate(qs):
                    kind = S.reply_class(rep, spread, vocab[r['task']])[0]
                    if kind == 'pacing' and n >= 2 and paced_at is None:
                        paced_at = i
                if paced_at is not None:
                    c['paced runs'] += 1
                    rest = qs[paced_at + 1:]
                    rest_q = [q for q in rest if q[2] > 0]
                    if rest:
                        nxt = rest[0]
                        c['paced, next is a property question'] += nxt[2] > 0
                        c['paced, next single'] += nxt[2] == 1
                        same = item_of(nxt[0]) and item_of(nxt[0]) == item_of(qs[paced_at][0])
                        c['paced, next single same item'] += bool(nxt[2] == 1 and same)
                        first_label = sorted(P.asked_properties(qs[paced_at][0]))
                        # the source re-asks the paced question's first label: compare with the label order in the text
                        mm = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', qs[paced_at][0].split('?')[0].lower())
                        order = [p.strip() for p in re.split(r',| or ', mm.group(1)) if p.strip()] if mm else []
                        c['paced, next single = first label'] += bool(nxt[2] == 1 and order and P.asked_properties(nxt[0]) == {order[0]})
                    else:
                        c['paced, no message after'] += 1
                    if rest_q:
                        c['paced, later questions'] += len(rest_q)
                        c['paced, later stacked'] += sum(1 for q in rest_q if q[2] >= 2)
            print(f'== {name} / {shape}-item tasks: runs {c["runs"]}, messages {c["messages"]}, property questions {c["questions"]}, 4+ properties {c["wide4+"]}')
            for pos in ('first', 'middle', 'last'):
                w = width_by_pos[pos]
                tot = sum(w.values()) or 1
                print(f'   width at {pos:6s}: ' + ', '.join(f'{k if k < 4 else "4+"}:{w[k]} ({w[k] / tot:.0%})' for k in sorted(w)))
            keys = ['paced runs', 'paced, next is a property question', 'paced, next single', 'paced, next single same item',
                    'paced, next single = first label', 'paced, no message after', 'paced, later questions', 'paced, later stacked']
            print('   ' + '; '.join(f'{k}: {c[k]}' for k in keys))


if __name__ == '__main__':
    main()
