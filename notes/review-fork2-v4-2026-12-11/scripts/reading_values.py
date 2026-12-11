"""Can the request reading's requirement values be proven, word for word, on the listings the replica labels correct?

For every requirement ("property: value") in the recorded readings (events 'brief', items' 'musts') of fork_2's
replica runs, the correct listings of the task are looked up in the replica catalogue. A requirement counts as
provable when some correct listing has a key containing the property's words and every content word of the value
(not a property word, not a function word) appears as a whole word in that key's value. This approximates the strict
proof of v3's E' and v4's D1-D3 (exact key, whole words). Negated and numeric requirements are reported separately.
Usage: python3 -I reading_values.py FORK2_DIR"""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.join(sys.argv[1], '..', '..', 'tests'))
import r20_replica_world as RW
st = RW.Store.get()
STOP = {'a', 'an', 'the', 'of', 'or', 'and', 'with', 'in', 'on', 'for', 'to', 'be', 'is', 'type', 'one'}
def words(text): return [w for w in re.findall(r'[a-z0-9]+', str(text).lower())]
def facts(i): return ((st.catalogue.get(i) or {}).get('detail') or {}).get('facts') or {}
out = collections.Counter(); examples = collections.defaultdict(collections.Counter)
for d in sorted(glob.glob(os.path.join(sys.argv[1], 'eval', 'run*-replica'))):
    plan = json.load(open(os.path.join(d, 'plan.json')))
    slots = {s for s, (p, _) in plan['artifacts'].items() if 'fork_2' in p and 'control' not in p}
    for f in glob.glob(os.path.join(d, 'events', '*.json')):
        slot, task = os.path.basename(f)[:-5].split('-', 1)
        if slot not in slots or task not in st.tasks: continue
        brief = next((e for e in json.load(open(f)) if e.get('kind') == 'brief'), {}).get('brief') or {}
        correct = [json.loads(k)[0][0] for k, v in st.tasks[task]['labels']['orders'].items() if v.get('category') == 'correct']
        if not correct: continue
        for item in brief.get('items') or []:
            for must in item.get('musts') or []:
                prop, _, value = str(must).partition(':')
                pw = set(words(prop))
                vw = [w for w in words(value) if w not in pw and w not in STOP]
                if re.search(r'\b(not|no|without|except|other than)\b', value.lower()) or re.search(r'\d', value):
                    out['negated or numeric'] += 1; continue
                if not vw: out['no value words'] += 1; continue
                provable = False
                for c in correct:
                    for key, val in facts(c).items():
                        if pw and pw <= set(words(key)) and set(vw) <= set(words(val)):
                            provable = True
                out['provable' if provable else 'NOT provable'] += 1
                if not provable: examples[task][must.strip()] += 1
print(dict(out))
for task, c in sorted(examples.items(), key=lambda kv: -sum(kv[1].values())):
    vals = {}
    for i in [json.loads(k)[0][0] for k, v in st.tasks[task]['labels']['orders'].items() if v.get('category') == 'correct'][:2]:
        vals.update({k: v for k, v in facts(i).items() if not k.endswith('_gr')})
    print(' ', task, dict(c.most_common(4)), '| a correct record:', json.dumps(vals)[:220])
