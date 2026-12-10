"""Race 48: are all requested items asked about, and does it matter? Question width against shopper reveals.

1. For each multi-item episode (item count from the race's orders), the items a question names ("... for the <item>")
   against the item count. This is reported for the agents with full feedback, and within task over the 22-agent compact set.
2. Reveal rate of a question by the number of properties it lists, within task.
Usage: python3 -I coverage_probe.py RACE_JSON_GZ COMPACT_DIR NAME=FEEDBACK_DIR [...]
"""
import collections, glob, gzip, json, re, statistics as st, sys
FOR = re.compile(r"(?i)\bfor (?:the|your|a|an) ([a-z][a-z' &-]{2,40}?)(?:\?|,| do | would | is | are |$)")
REVEAL = re.compile(r"(?i)not open for bargaining|\bset [a-z' ]{2,40} (?:of the [a-z' &]+ )?to\b|\bI (?:require|need|insist)\b|\bmust (?:be|have)\b|\bexactly\b|\bnothing else will do\b|\bonly accept\b|\bfixed\b|\bstick to\b|\bruled out everything\b|\bfirm on\b|\blocked to\b|\bshould remain at\b|\bstrictly at\b")


def item_counts(path):
    race = json.load(gzip.open(path))
    passed, placed = collections.defaultdict(list), collections.defaultdict(list)
    for e in race['episodes']:
        if e['race_id'] != 'ce82f190-3a2c-406b-b201-ee7d6a6104d7' or not str(e.get('order_key') or '').startswith('['):
            continue
        (passed if e['passed'] else placed)[e['task_id']].append(len(json.loads(e['order_key'])))
    return {t: collections.Counter(passed.get(t) or placed.get(t)).most_common(1)[0][0] for t in set(passed) | set(placed)}


def within(rows, group, outcome):
    by = collections.defaultdict(lambda: ([], []))
    for r in rows:
        by[r['task']][0 if group(r) else 1].append(outcome(r))
    d = [st.mean(a) - st.mean(b) for a, b in by.values() if a and b]
    return {'tasks': len(d), 'effect': round(st.mean(d), 3) if d else None}


def questions(messages):
    return [m for m in messages if ' | ' not in m['reply'] and not re.match(r'^[a-z_ ]{2,30}: ', m['reply']) and '?' in m['text']]


def main():
    items = item_counts(sys.argv[1])
    rows, widths = [], collections.defaultdict(lambda: collections.defaultdict(list))
    for p in glob.glob(sys.argv[2] + '/*.json'):
        e = json.load(open(p))
        qs = questions(e.get('messages') or [])
        for q in qs:
            widths[e['task_id']][min(len(re.findall(r',| or | and ', q['text'])) + 1, 3)].append(bool(REVEAL.search(q['reply'])))
        n = items.get(e['task_id'])
        if n and n >= 2 and qs:
            named = {x.group(1).strip().lower() for q in qs for x in FOR.finditer(q['text'])}
            rows.append({'task': e['task_id'], 'all': len(named) >= n, 'passed': e['passed'], 'pm': e['failure_category'] == 'process_requirement_missed'})
    out = {'field_multi_item_episodes_with_questions': len(rows), 'every_item_named': sum(r['all'] for r in rows),
           'every_item_named__passed': within(rows, lambda r: r['all'], lambda r: r['passed']),
           'every_item_named__process_missed': within(rows, lambda r: r['all'], lambda r: r['pm'])}
    rates = {w: [] for w in (1, 2, 3)}
    for by in widths.values():
        for w in rates:
            if by.get(w):
                rates[w].append(st.mean(by[w]))
    out['reveal_rate_by_properties_listed_mean_over_tasks'] = {f'{w}{"+" if w == 3 else ""}': round(st.mean(v), 3) for w, v in rates.items() if v}
    for arg in sys.argv[3:]:
        name, folder = arg.split('=', 1)
        cov = []
        for f in glob.glob(folder + '/*.json'):
            fb = json.load(open(f))
            n = items.get(fb['task_id'])
            if not n or n < 2:
                continue
            texts = [' '.join(str(v) for v in (c.get('args') or {}).values()) for s in fb['interaction'] for c in s['calls']
                     if isinstance(c.get('observation'), dict) and isinstance(c['observation'].get('value'), str) and not str(c['observation']['value']).startswith(('product_id', 'sku', 'item_id'))]
            named = {x.group(1).strip().lower() for t in texts if '?' in t for x in FOR.finditer(t)}
            cov.append(len(named) >= n)
        out[name] = {'multi_item_episodes': len(cov), 'every_item_named': sum(cov)}
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
