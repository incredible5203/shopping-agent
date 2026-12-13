"""Several-item tasks: does a question that names a held-back property draw it out only when it names the right item?

Uses field_divergence.py's loader and shopper_replies.py's reply classes. Nothing downloaded is executed.

**The shopper's item for a property.** Stated requirements in several-item tasks usually have the form "<property>
of the <category>" ("material of the fall/winter footwear"). For each task, every (property, category) pair stated to
at least two runs is kept; the category words are the shopper's name for the item that holds the property.

**Each question** ("what/which <properties> would you like for <item>?") that names at least one of the task's
held-back properties is put in one class:
- **right item:** its item words share a content word with the category the shopper used for that property;
- **other item:** its item words share a content word with the category of another held-back property of the task
  and none with this one's;
- **unmatched:** its item words share no content word with any known category (a product word the shopper never
  used, such as "knee boots" for "fall/winter footwear");
- **no item named:** neither "... for the <item>?" nor a leading "For the <item>, ..." names one.

The reply classes are reported for each, the classes' shares per agent, the reply to right and unmatched items on the
same task and held-back property, and per task the share of runs that heard every held-back property, by
whether every question naming a held-back property used the right item.

Usage: python3 -I item_match_probe.py RAW_DIR [RAW_DIR ...]
"""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

QUESTION = re.compile(r"(?:what|which) (.+?) (?:would you like|do you want|should|are you after|do you prefer)"
                      r"(?: (?:for|on|with) (?:the |your |each |these |those )?(.+?))?\?", re.I)
CATEGORY = re.compile(r"\b([a-z][a-z0-9 /&'-]{1,40}?) of the ([a-z][a-z0-9 /&',-]{1,60}?)(?=[.,;!?]| (?:is|are|stays|wants|"
                      r"comes|gets|simply|should|must|falls|has|to|as|when|matching|locked|pinned|landing|coming|sorted|"
                      r"goes|department|concerned|down|set|in|at|and nothing|i |that|which|because|so|like|or)\b|$)", re.I)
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


def main():
    for raw in sys.argv[1:]:
        runs = FD.load(raw)
        spread = S.reply_spread(runs)
        by = collections.defaultdict(list)
        for r in runs:
            by[r['task']].append(r)
        vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
                 for t, g in by.items()}
        several = {}
        for t, g in by.items():
            sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
            several[t] = bool(sizes) and sizes.most_common(1)[0][0] > 1
        for r in runs:
            r['heard'] = set()
            r['cats'] = set()
            for _, reply in r['pairs']:
                kind, props = S.reply_class(reply, spread, vocab[r['task']])
                if kind != 'requirement':
                    continue
                r['heard'] |= props
                for hit in CATEGORY.finditer(reply):
                    inside = S.named(hit.group(1), vocab[r['task']])
                    for prop in inside or props:
                        r['cats'].add((prop, hit.group(2).strip().lower()))
        table = collections.defaultdict(collections.Counter)
        by_agent = collections.defaultdict(collections.Counter)
        paired = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
        per_task = collections.defaultdict(lambda: [0, 0, 0, 0])
        for t, g in by.items():
            if not several[t]:
                continue
            held = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
            cats = collections.defaultdict(set)
            for pair, n in collections.Counter(c for r in g for c in r['cats']).items():
                if n >= 2 and pair[0] in held:
                    cats[pair[0]] |= words(pair[1])
            if not cats:
                continue
            for r in g:
                all_right = True
                asked_any = False
                for message, reply in r['pairs']:
                    kind = S.reply_class(reply, spread, vocab[t])[0]
                    for hit in QUESTION.finditer(message):
                        props = {p for p in re.split(r',\s*(?:or\s+)?|\s+or\s+|\s+and\s+', hit.group(1).lower()) if p}
                        props = {' '.join(re.sub(r'[^a-z0-9 ]+', ' ', p).split()) for p in props}
                        named = [p for p in props if p in cats]
                        if not named:
                            continue
                        asked_any = True
                        lead = LEAD.match(message.strip())
                        item = words(hit.group(2) or (lead.group(1) if lead else ''))
                        if not item:
                            match = 'no item named'
                            all_right = False
                        elif any(item & cats[p] for p in named):
                            match = 'right item'
                        elif any(item & cats[q] for q in cats):
                            match = 'other item'
                            all_right = False
                        else:
                            match = 'unmatched'
                            all_right = False
                        table[match][kind] += 1
                        by_agent[r['agent']][match] += 1
                        if len(named) == 1:
                            cell = paired[(t, named[0])][match]
                            cell[0] += 1
                            cell[1] += kind == 'requirement'
                if asked_any:
                    cell = per_task[t]
                    full = held <= r['heard']
                    if all_right:
                        cell[0] += 1
                        cell[1] += full
                    else:
                        cell[2] += 1
                        cell[3] += full
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        print('   several-item questions naming a held-back property whose category the shopper named:')
        for match in ('right item', 'other item', 'unmatched', 'no item named'):
            c = table[match]
            n = max(sum(c.values()), 1)
            print(f'     {match:11s} n={sum(c.values()):4d}  ' + ', '.join(f'{k} {v / n:.0%}' for k, v in c.most_common(5)))
        print('   per agent: such questions, and the share that named the right item / another item / an unmatched item / no item')
        for name, c in sorted(by_agent.items(), key=lambda kv: -kv[1]['right item'] / max(sum(kv[1].values()), 1)):
            n = sum(c.values())
            print(f'     {name[:20]:20s} {n:4d}  {c["right item"] / n:4.0%} {c["other item"] / n:4.0%} {c["unmatched"] / n:4.0%} {c["no item named"] / n:4.0%}')
        pairs = [(c['right item'][1] / c['right item'][0], c['unmatched'][1] / c['unmatched'][0])
                 for c in paired.values() if c['right item'][0] and c['unmatched'][0]]
        if pairs:
            print(f'   same task and same held-back property, questions naming one held-back property ({len(pairs)} pairs): '
                  f'requirement stated {sum(a for a, _ in pairs) / len(pairs):.0%} with the right item against '
                  f'{sum(b for _, b in pairs) / len(pairs):.0%} with an unmatched item')
        diffs = []
        for t, (n_right, full_right, n_other, full_other) in per_task.items():
            if n_right and n_other:
                diffs.append(full_right / n_right - full_other / n_other)
        if diffs:
            print(f'   within {len(diffs)} tasks: runs whose every such question named the right item heard every held-back '
                  f'property {sum(diffs) / len(diffs):+.0%} more often than runs with a mismatched one')


if __name__ == '__main__':
    main()
