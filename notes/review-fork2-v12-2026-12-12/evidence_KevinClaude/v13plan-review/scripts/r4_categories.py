"""R4: do race categories recur across races 49, 50, 51, and does a category -> held-back property prior learned on
49-50 predict race 51's held-back properties better than a category-free prior?

Task items and their categories:
- listing categories: the 'category'-like field of the listings in passing orders (or, if no run passed, of the most
  common placed order), lower-cased;
- shopper phrases: '<property> of the <category>' in stated requirements (several-item tasks), stated to >= 2 runs.
Held-back properties per task: field definition (stated to >= 2 runs; shopper_replies classes).
Category -> property assignment: several-item tasks by the shopper's phrase (matched to the task's listing categories by
content words); one-item tasks: every held-back property belongs to the single item.
"""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import common as C  # noqa: E402


def norm_cat(c):
    return ' '.join(str(c or '').lower().replace('&', 'and').split())


def task_items(race):
    runs, by, vocab, size, held, spread = C.prepare(race)
    out = {}
    families = {}
    for t, g in by.items():
        families[t] = collections.Counter(r['family'] for r in g).most_common(1)[0][0]
        passed = [r for r in g if r['passed'] and r['placed'] and r['order']]
        src = passed
        if not src:
            orders = collections.Counter(r['order'] for r in g if r['placed'] and r['order'])
            if orders:
                top = orders.most_common(1)[0][0]
                src = [r for r in g if r['order'] == top]
        cats = collections.Counter()
        for r in src:
            for pid, c in r['order_cats'].items():
                if c:
                    cats[norm_cat(c)] += 1
        n_src = max(len(src), 1)
        listing_cats = {c for c, n in cats.items() if n >= max(1, n_src // 2)}
        phrase = collections.Counter(pc for r in g for pc in r['cats'])
        phrases = {(p, norm_cat(c)) for (p, c), n in phrase.items() if n >= 2 and p in held[t]}
        # assign held-back properties to categories
        assign = collections.defaultdict(set)
        if size[t] == 'one' and len(listing_cats) == 1:
            (lc,) = tuple(listing_cats)
            assign[lc] |= held[t]
        else:
            for p, pc in phrases:
                w = C.words(pc)
                match = [lc for lc in listing_cats if C.words(lc) & w]
                target = match[0] if len(match) == 1 else ('phrase:' + pc)
                assign[target].add(p)
        out[t] = {'size': size[t], 'family': families[t], 'listing_cats': listing_cats,
                  'phrases': {pc for _, pc in phrases}, 'held': held[t], 'assign': dict(assign)}
    return out


def main():
    items = {race: task_items(race) for race in (49, 50, 51)}
    cats = {}
    for race, tasks in items.items():
        lc = set().union(*[v['listing_cats'] for v in tasks.values()])
        ph = set().union(*[v['phrases'] for v in tasks.values()])
        fams = collections.Counter(v['family'] for v in tasks.values())
        cats[race] = lc
        sev = sum(v['size'] == 'several' for v in tasks.values())
        print(f'race {race}: tasks {len(tasks)} (several-item {sev}), worlds {dict(fams)}; distinct listing categories in orders {len(lc)}; '
              f'shopper category phrases {len(ph)}; tasks with a held-back property {sum(bool(v["held"]) for v in tasks.values())}')
    for a, b in ((49, 50), (49, 51), (50, 51)):
        inter = cats[a] & cats[b]
        print(f'   listing-category overlap race {a} vs {b}: {len(inter)} shared of {len(cats[a])} / {len(cats[b])} '
              f'(Jaccard {len(inter) / max(1, len(cats[a] | cats[b])):.2f}): {sorted(inter)[:12]}')
    prior_cats = cats[49] | cats[50]
    t51 = items[51]
    item_rows = [(t, c) for t, v in t51.items() for c in v['listing_cats']]
    hit = sum(c in prior_cats for _, c in item_rows)
    print(f'   race-51 task items (task, listing category): {len(item_rows)}; category seen in races 49-50: {hit} ({hit / max(1, len(item_rows)):.0%})')
    tasks_hit = sum(any(c in prior_cats for c in v['listing_cats']) for v in t51.values())
    print(f'   race-51 tasks with at least one item category seen in races 49-50: {tasks_hit} of {len(t51)}')
    # word-level overlap (looser): a race-51 category shares a content word with a 49-50 category
    pw = set().union(*[C.words(c) for c in prior_cats])
    loose = sum(bool(C.words(c) & pw) for _, c in item_rows)
    print(f'   looser match (shares a content word with any 49-50 category): {loose} of {len(item_rows)}')
    # property prior: category -> property counts from 49-50; global property counts from 49-50
    cat_prior = collections.defaultdict(collections.Counter)
    glob_prior = collections.Counter()
    for race in (49, 50):
        for v in items[race].values():
            for c, props in v['assign'].items():
                for p in props:
                    cat_prior[c][p] += 1
                    glob_prior[p] += 1
    print(f'   49-50 global held-back property prior (top 12): {glob_prior.most_common(12)}')
    # judge on 51: per (task item with assigned held-back properties), top-k hit for category prior vs global prior
    for k in (1, 2, 3):
        n = hc = hg = 0
        for t, v in t51.items():
            for c, props in v['assign'].items():
                for p in props:
                    n += 1
                    hg += p in [q for q, _ in glob_prior.most_common(k)]
                    if c in cat_prior:
                        hc += p in [q for q, _ in cat_prior[c].most_common(k)]
                    else:
                        hc += p in [q for q, _ in glob_prior.most_common(k)]
        print(f'   race-51 held-back (item, property) pairs {n}: in the top-{k} of the category prior (global when unseen) {hc} ({hc / max(1, n):.0%}); '
              f'in the top-{k} of the global prior {hg} ({hg / max(1, n):.0%})')
    seen_pairs = [(c, p) for v in t51.values() for c, props in v['assign'].items() for p in props if c in cat_prior]
    print(f'   race-51 held-back pairs whose category has a 49-50 prior: {len(seen_pairs)}; of those, property also held back for that category in 49-50: '
          f'{sum(p in cat_prior[c] for c, p in seen_pairs)}')
    for c, p in seen_pairs[:20]:
        print(f'      {c!r}: race-51 held-back {p!r}; 49-50 prior {cat_prior[c].most_common(4)}')


if __name__ == '__main__':
    main()
