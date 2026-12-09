"""H3: which actions, and in which order, separate passed episodes from process misses on the same task.

Input: notes/qualifying-replica/data/race.json.gz (race 48, 22 agents, two runs, tool sequences).
Each feature is compared within each task that has both a passed and a process-missed episode;
the reported effect is the mean over those tasks of rate(passed) - rate(process missed).
Usage: python3 -I h3_order.py
"""
import collections, gzip, json, statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RACE = 'ce82f190-3a2c-406b-b201-ee7d6a6104d7'
ROLE = {'sift_listings': 'search', 'locate_listings': 'search', 'LookupItems': 'search',
        'line_up_options': 'read', 'open': 'read', 'MatchUpOptions': 'read', 'ReadOffer': 'read',
        'stash_to_cart': 'cart', 'SetToCart': 'cart', 'ask_buyer': 'ask', 'MessageUser': 'ask',
        'order_item': 'finish', 'ConcludeTask': 'finish', 'pass_request': 'finish', 'balance_report': 'view', 'StatusNow': 'view'}


def features(tools):
    roles = [ROLE.get(t, 'other') for t in tools]
    first = lambda r: roles.index(r) if r in roles else None
    fc, fs, ff = first('cart'), first('search'), first('finish')
    asks = [i for i, r in enumerate(roles) if r == 'ask']
    last_cart = max((i for i, r in enumerate(roles) if r == 'cart'), default=None)
    return {
        'ask_before_any_search': bool(asks) and fs is not None and asks[0] < fs,
        'ask_after_first_cart': fc is not None and any(i > fc for i in asks),
        'ask_after_last_cart': last_cart is not None and any(i > last_cart for i in asks),
        'ask_right_before_finish': ff is not None and ff > 0 and roles[ff - 1] == 'ask',
        'cart_view_before_finish': ff is not None and 'view' in roles[:ff],
        'no_question_at_all': not asks,
        'three_or_more_questions': len(asks) >= 3,
        'reads_before_first_cart_ge_3': fc is not None and sum(1 for r in roles[:fc] if r == 'read') >= 3,
    }


def main():
    race = json.load(gzip.open(ROOT / 'notes/qualifying-replica/data/race.json.gz'))
    eps = [e for e in race['episodes'] if e.get('race_id') == RACE]
    lines = collections.defaultdict(collections.Counter)
    is_order = lambda e: str(e.get('order_key') or '').startswith('[')
    for e in eps:
        if is_order(e):
            lines[e['task_id']][len(json.loads(e['order_key']))] += 1
    passed_lines = {e['task_id']: len(json.loads(e['order_key'])) for e in eps if e['passed'] and is_order(e)}
    items = {t: passed_lines.get(t) or c.most_common(1)[0][0] for t, c in lines.items()}
    by_task = collections.defaultdict(list)
    for e in eps:
        by_task[e['task_id']].append(e)
    out = {}
    for group in ('all', 'single', 'multi'):
        effects = collections.defaultdict(list)
        tasks = 0
        for task, rows in by_task.items():
            kind = 'single' if items.get(task, 1) == 1 else 'multi'
            if group != 'all' and kind != group:
                continue
            good = [features(e['tools']) for e in rows if e['passed']]
            bad = [features(e['tools']) for e in rows if e.get('failure_category') == 'process_requirement_missed']
            if not good or not bad:
                continue
            tasks += 1
            for name in good[0]:
                effects[name].append(sum(f[name] for f in good) / len(good) - sum(f[name] for f in bad) / len(bad))
        out[group] = {'tasks_with_both': tasks, 'effects': {k: round(st.mean(v), 3) for k, v in sorted(effects.items(), key=lambda kv: -abs(st.mean(kv[1])))}}
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
