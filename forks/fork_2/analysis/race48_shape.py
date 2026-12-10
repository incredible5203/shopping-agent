"""Race 48: how long episodes are by basket size (the target shape for the long basket world).

Per agent with full public feedback and per item count (from the race's orders): median steps, result pages (calls
whose observation lists three or more listings), detail reads, distinct listings seen and the result count a search
reports.
Usage: python3 -I race48_shape.py RACE_JSON_GZ NAME=FEEDBACK_DIR [...]
"""
import collections, glob, gzip, json, re, statistics as st, sys
ID = re.compile(r'p-[0-9a-f]{12}')
COUNT = re.compile(r'"(?:[a-z_]*count[a-z_]*|total[a-z_]*|matches_total|hits)": ?(\d+)')


def main():
    race = json.load(gzip.open(sys.argv[1]))
    passed, placed = collections.defaultdict(list), collections.defaultdict(list)
    for e in race['episodes']:
        if e['race_id'] == 'ce82f190-3a2c-406b-b201-ee7d6a6104d7' and str(e.get('order_key') or '').startswith('['):
            (passed if e['passed'] else placed)[e['task_id']].append(len(json.loads(e['order_key'])))
    items = {t: collections.Counter(passed.get(t) or placed.get(t)).most_common(1)[0][0] for t in set(passed) | set(placed)}
    out = {}
    for arg in sys.argv[2:]:
        name, folder = arg.split('=', 1)
        per = collections.defaultdict(list)
        for f in glob.glob(folder + '/*.json'):
            fb = json.load(open(f))
            calls = [c for s in fb['interaction'] for c in s['calls']]
            pages = details = 0
            seen, counts = set(), []
            for c in calls:
                text = json.dumps(c.get('observation'))
                ids = set(ID.findall(text))
                seen |= ids
                pages += len(ids) >= 3
                details += len(ids) == 1 and any(k in text for k in ('details', 'traits', 'attributes', 'facts', ' | '))
                m = COUNT.search(text)
                if m:
                    counts.append(int(m.group(1)))
            per[items.get(fb['task_id'], 1)].append((len(calls), pages, details, len(seen), st.median(counts) if counts else None))
        out[name] = {n: {'episodes': len(g), 'steps': st.median(x[0] for x in g), 'result_pages': st.median(x[1] for x in g),
                         'details': st.median(x[2] for x in g), 'listings_seen': st.median(x[3] for x in g),
                         'result_count': st.median([x[4] for x in g if x[4] is not None] or [0])} for n, g in sorted(per.items())}
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
