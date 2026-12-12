"""Catalogue-level category overlap across races: every category value attached to a listing id in any observation
of any run (all agents), per race and world; plus shopper category phrases; plus coverage of task items."""
import collections, glob, gzip, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import load_races as L  # noqa: E402
import common as C  # noqa: E402
import r4_categories as R4  # noqa: E402

RAW = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}


def catalogue(raw, limit=None):
    cats = collections.defaultdict(collections.Counter)
    files = sorted(glob.glob(raw + '/feedback/*/*.json.gz'))
    for f in files[:limit]:
        b = json.load(gzip.open(f))['body']
        cat = {}
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                L.walk(c.get('observation'), cat)
        for pid, c in cat.items():
            cats[b.get('family')][R4.norm_cat(c)] += 1
    return cats


def main():
    allc = {}
    for race, raw in RAW.items():
        cats = catalogue(raw)
        allc[race] = set().union(*[set(c) for c in cats.values()]) if cats else set()
        print(f'race {race}: worlds with category values {len(cats)}: ' + '; '.join(f'{w} {len(c)} categories' for w, c in cats.items())
              + f'; total distinct {len(allc[race])}')
    for a, b in ((49, 50), (49, 51), (50, 51)):
        inter = allc[a] & allc[b]
        print(f'   catalogue category overlap race {a} vs {b}: {len(inter)} shared (Jaccard {len(inter) / max(1, len(allc[a] | allc[b])):.3f}): {sorted(inter)[:15]}')
    items = {race: R4.task_items(race) for race in (49, 50, 51)}
    for race, tasks in items.items():
        n = len(tasks)
        with_lc = sum(bool(v['listing_cats']) for v in tasks.values())
        with_assign = sum(bool(v['assign']) for v in tasks.values())
        print(f'race {race}: tasks with ordered-listing categories {with_lc}/{n}; with held-back properties assigned to a category {with_assign}')
    ph = {race: set().union(*[v['phrases'] for v in tasks.values()]) for race, tasks in items.items()}
    for a, b in ((49, 50), (49, 51), (50, 51)):
        print(f'   shopper category-phrase overlap race {a} vs {b}: {sorted(ph[a] & ph[b])}')
    # property-name overlap of held-back properties
    props = {race: collections.Counter(p for v in tasks.values() for p in v['held']) for race, tasks in items.items()}
    for race in props:
        print(f'race {race}: distinct held-back property names {len(props[race])}; top {props[race].most_common(10)}')
    for a, b in ((49, 50), (49, 51), (50, 51)):
        inter = set(props[a]) & set(props[b])
        print(f'   held-back property-name overlap race {a} vs {b}: {len(inter)} of {len(props[a])}/{len(props[b])}: {sorted(inter)[:25]}')


if __name__ == '__main__':
    main()
