"""Per race: world families, their task counts, and a sample observation structure for one run of each family."""
import collections, glob, gzip, json, os, sys
raw = sys.argv[1]
fam_tasks = collections.defaultdict(set)
sample = {}
for f in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
    b = json.load(gzip.open(f))['body']
    fam = b.get('family')
    fam_tasks[fam].add(b.get('task_id'))
    if fam not in sample and b.get('interaction'):
        sample[fam] = b['interaction']
for fam, ts in sorted(fam_tasks.items()):
    print(fam, 'tasks', len(ts))
    it = sample.get(fam) or []
    for s in it[:2]:
        print('    ', json.dumps(s)[:500])
