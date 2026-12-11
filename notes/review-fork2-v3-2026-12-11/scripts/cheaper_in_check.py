"""For every not-the-best-option loss in fork_2's replica runs: did the code name a listing the replica labels correct
as cheaper in the checkout check's prompt, and what did the check model answer?
Usage: python3 -I cheaper_in_check.py FORK2_DIR"""
import ast, glob, gzip, json, os, sys
sys.path.insert(0, os.path.join(sys.argv[1], '..', '..', 'tests'))
import r20_replica_world as RW
st = RW.Store.get()
def row(i):
    e = st.catalogue.get(i) or {}; return e.get('row') or e.get('row_from_detail') or e.get('detail') or {}
for d in sorted(glob.glob(os.path.join(sys.argv[1], 'eval', 'run*-replica'))):
    if not os.path.exists(os.path.join(d, 'calls.jsonl.gz')): continue
    plan = json.load(open(os.path.join(d, 'plan.json')))
    slots = {s for s, (p, _) in plan['artifacts'].items() if 'fork_2' in p and 'control' not in p}
    lost = {}
    for line in open(os.path.join(d, 'episodes.jsonl')):
        e = json.loads(line)
        if e['slot'] in slots and e['verdict']['category'] == 'not_the_best_option':
            lost[f"{e['slot']}:{e['task']}"] = e
    if not lost: continue
    checks = {}
    for line in gzip.open(os.path.join(d, 'calls.jsonl.gz'), 'rt'):
        x = json.loads(line)
        if x['episode'] in lost and 'OTHER LISTINGS THAT COULD CHANGE THE VERDICT' in json.dumps(x.get('request')):
            checks[x['episode']] = x
    for ep, e in lost.items():
        t = e['task']
        correct = [json.loads(k)[0][0] for k, v in st.tasks[t]['labels']['orders'].items() if v.get('category') == 'correct']
        ordered = [l['id'] for l in ((e.get('orders') or [{}])[-1].get('lines') or [])]
        x = checks.get(ep)
        prompt = json.dumps(x.get('request')) if x else ''
        named = [c for c in correct if f'{c} (cheaper' in prompt]
        answer = ''
        if x:
            resp = x.get('response')
            resp = ast.literal_eval(resp) if isinstance(resp, str) else resp
            answer = ((resp or {}).get('choices') or [{}])[0].get('message', {}).get('content', '')
        print(os.path.basename(d), t, 'ordered', [(o, row(o).get('price')) for o in ordered], '| correct named as cheaper in the check prompt:',
              [(c, row(c).get('price')) for c in named], '| check answered:', (answer or 'no check call')[:110].replace('\n', ' '))
