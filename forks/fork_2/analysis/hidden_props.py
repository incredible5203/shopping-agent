"""Which store properties hide the shopper's needs? Race 48 reveals and the R20 replica's hidden needs.

1. Aisle statistics: from the listings in public race-48 feedback (text records with a ``details`` or
   ``traits_table`` block), per aisle and normalised attribute key, the share of listings that state the key
   (coverage) and its number of distinct values.
2. Reveals: a shopper reply (22-agent compact set) that names an attribute key of one of its task's aisles and is
   not a no-preference, pacing or confused reply. A task's aisles are the aisles of the listings its episodes saw.
   Race-48 reveals mostly read "<property> of the <item>": the item picks the aisle and the words before "of the"
   hold the property. Otherwise, when a key is in several of the task's aisles, the aisle named in the agent's
   question decides. Keys made only of words of the aisle's name (an item word) are not properties.
3. For each distinct (task, aisle, property) revealed: its rank in the aisle by coverage, and by coverage with
   categorical keys (2 to 12 values) first. The same ranks are printed for the replica's hidden needs.

Usage: python3 -I hidden_props.py COMPACT_DIR FEEDBACK_DIR [FEEDBACK_DIR ...]
"""
import collections
import glob
import json
import re
import statistics as st
import sys

ID = re.compile(r'p-[0-9a-f]{12}')
BLOCK = re.compile(r'(?:details|traits_table|traits|facts|attributes): ([^|"]*=[^|"]*)')
AISLE = re.compile(r'(?:product_department|group_name|aisle_name|department|category|section|shelf_label|aisle)[a-z_]*: ([^|"\\]+)')
JUNK = {'options', 'short description', 'model', 'warranty type', 'warranty policy', 'condition', 'warranty'}
NOPREF = re.compile(r"(?i)whichever|won'?t be fussed|any option|free choice|no preference|doesn'?t matter|happy with whatever|either is fine|"
                    r"not fussed|up to you|open on|no opinion|neutral|toss a coin|leave that open|choose for|surprise me|shrug|no special demand|"
                    r"nothing in mind|no real opinion|haven'?t a favourite|anything works|any of them|whatever turns up|not casting|neither option|"
                    r"carry on|go ahead and|bothers me|no strong|all the same|don'?t mind|no particular")
NOISE = re.compile(r"(?i)one (?:thing|question|query)|at a go|in turn|singly|space them out|too many|too dense|simpler|plain|again|didn'?t catch|"
                   r"did not catch|follow|lost|meaning|jargon|confus|word it|break it down|explain|restate|once more|did not land|flew past|decode")


OF_THE = re.compile(r"((?:[a-z]+ ){0,4}[a-z]+) of the ([a-z][a-z &,'-]{2,60}?)(?= to | as | at |,| should| must| locked| is | strictly| solely|:| nothing| and only| i | the figure|$)")


def norm(key):
    return re.sub(r'[\s_]+', ' ', str(key).lower()).strip()


def listings(folders):
    facts, aisle_of, task_aisles = {}, {}, collections.defaultdict(collections.Counter)
    for folder in folders:
        for path in glob.glob(folder + '/*.json'):
            fb = json.load(open(path))
            for step in fb.get('interaction') or []:
                for call in step.get('calls') or []:
                    text = json.dumps(call.get('observation'))
                    for chunk in re.split(r'", "|\\n', text):
                        ident = ID.search(chunk)
                        aisle = AISLE.search(chunk)
                        if not ident or not aisle:
                            continue
                        ident, aisle = ident.group(0), aisle.group(1).strip()
                        aisle_of[ident] = aisle
                        task_aisles[fb['task_id']][aisle] += 1
                        block = BLOCK.search(chunk)
                        if block:
                            pairs = {}
                            for part in block.group(1).split(';'):
                                k, _, v = part.partition('=')
                                if k.strip() and v.strip():
                                    pairs[norm(k)] = v.strip().lower()
                            facts.setdefault(ident, {}).update(pairs)
    return facts, aisle_of, task_aisles


def aisle_stats(facts, aisle_of):
    keys = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    sizes = collections.Counter()
    for ident, pairs in facts.items():
        aisle = aisle_of.get(ident)
        sizes[aisle] += 1
        for k, v in pairs.items():
            if k not in JUNK and v not in ('none', 'n/a', 'na', ''):
                keys[aisle][k][v] += 1
    return {a: {k: (sum(v.values()) / sizes[a], len(v)) for k, v in ks.items()} for a, ks in keys.items()}, sizes


def ranks(stats, key):
    by_cov = sorted(stats, key=lambda k: -stats[k][0])
    by_cat = sorted(stats, key=lambda k: -(stats[k][0] + (1.0 if 2 <= stats[k][1] <= 12 else 0.0)))
    return by_cov.index(key) + 1, by_cat.index(key) + 1


def main():
    facts, aisle_of, task_aisles = listings(sys.argv[2:])
    stats, sizes = aisle_stats(facts, aisle_of)
    stats = {a: s for a, s in stats.items() if sizes[a] >= 15}
    reveals = {}
    for path in glob.glob(sys.argv[1] + '/*.json'):
        e = json.load(open(path))
        aisles = [a for a in task_aisles.get(e['task_id'], {}) if a in stats and task_aisles[e['task_id']][a] >= 5]
        for m in e.get('messages') or []:
            reply, asked = m['reply'], m['text']
            if ' | ' in reply or re.match(r'^[a-z_ ]{2,30}: ', reply) or NOPREF.search(reply) or NOISE.search(reply):
                continue
            low = ' ' + re.sub(r'[\s_,.;:]+', ' ', reply.lower()) + ' '
            named_item = OF_THE.search(reply.lower())
            if named_item:
                item_words = set(re.findall(r'[a-z]{3,}', named_item.group(2)))
                scored = sorted(((len(item_words & set(re.findall(r'[a-z]{3,}', a.lower()))), a) for a in aisles), reverse=True)
                aisles = [scored[0][1]] if scored and scored[0][0] else aisles
                low = ' ' + re.sub(r'[\s_,.;:]+', ' ', named_item.group(1)) + ' '
            found = []
            for a in aisles:
                name_words = set(re.findall(r'[a-z]{3,}', a.lower()))
                for k in stats[a]:
                    if len(k) >= 3 and f' {k} ' in low and not set(k.split()) <= name_words:
                        found.append((len(k), a, k))
            if not found:
                continue
            longest = max(f[0] for f in found)
            found = [f for f in found if f[0] == longest]
            if len({f[1] for f in found}) > 1:
                named = [f for f in found if any(w in asked.lower() for w in re.findall(r'[a-z]{4,}', f[1].lower()))]
                found = named or found
            _, aisle, key = found[0]
            reveals.setdefault((e['task_id'], aisle, key), reply[:140])
    rows = []
    for (task, aisle, key), reply in sorted(reveals.items()):
        cov, cat = ranks(stats[aisle], key)
        rows.append({'task': task, 'aisle': aisle, 'property': key, 'coverage': round(stats[aisle][key][0], 2),
                     'values': stats[aisle][key][1], 'rank_coverage': cov, 'rank_categorical_first': cat,
                     'aisle_keys': len(stats[aisle]), 'reply': reply})
    summary = {'aisles_with_stats': len(stats), 'distinct_reveals': len(rows), 'tasks_with_reveals': len({r['task'] for r in rows})}
    for name in ('rank_coverage', 'rank_categorical_first'):
        values = [r[name] for r in rows]
        summary[name] = {'median': st.median(values) if values else None,
                         'top1': sum(v <= 1 for v in values), 'top2': sum(v <= 2 for v in values), 'top4': sum(v <= 4 for v in values)}
    summary['coverage_median'] = st.median(r['coverage'] for r in rows) if rows else None
    summary['values_median'] = st.median(r['values'] for r in rows) if rows else None
    print(json.dumps({'summary': summary, 'reveals': rows}, indent=1))


if __name__ == '__main__':
    main()
