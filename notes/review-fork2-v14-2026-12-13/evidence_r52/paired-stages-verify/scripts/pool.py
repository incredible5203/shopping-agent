"""Pool replies (>=25 occurrences in the field per world; exactly 30 per world) with a hand-checked label."""
import pickle, collections, re, sys, json
sys.dont_write_bytecode=True
PACE = re.compile(r"one (question|matter|topic|thing)|single (file|question|matter|item)|in turn|in sequence|separate your|space (out|them)|piling up|stack|crowded|first question|only the next|one at a|on its own|between questions|after I've (replied|answered)|after I have answered|first matter|first one for now|hold back the others|each as it comes|in order and|send them in turn|one handle|only one|one burner|one-burner|one question|just the one|the next after", re.I)
CONF = re.compile(r"confus|lost|again|another (way|try|attempt)|once more|afresh|simpl|put that differently|start that over|cannot tell|can't tell|make it out|at sea|Greek|jargon|missing|worked example|follow|meaning|understand|over me|tangled|fog|ordinary words|clear as", re.I)
def label(m):
    if PACE.search(m): return 'pacing'
    if CONF.search(m): return 'confused'
    return 'nopref'
if __name__=='__main__':
    runs = pickle.load(open('out/r52_all.pkl','rb'))
    c = collections.defaultdict(collections.Counter)
    for r in runs:
        for s in r['body']['interaction'] or []:
            if s.get('shopper_message'): c[r['family'][:6]][s['shopper_message']] += 1
    pool={}
    for f in sorted(c):
        for m,n in c[f].most_common():
            if n>=25:
                pool[m]=label(m); print(f, f'{n:4d}', pool[m].ljust(9), m)
    json.dump(pool, open('out/pool_labels.json','w'), indent=0)
