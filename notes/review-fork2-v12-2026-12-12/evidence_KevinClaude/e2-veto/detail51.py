import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = [json.loads(l) for l in open('replay51.jsonl')]
NE = pickle.load(open('needs51.pkl', 'rb'))
def req(reason): return bool(reason) and not reason.startswith('not read') and not reason.startswith('ERR')
for rs in ('RS1', 'RS2'):
    print('=====', rs, 'v12: accepted listings ruled out (requirement)')
    per = collections.defaultdict(lambda: {'eps': set(), 'agents': collections.Counter(), 'reasons': collections.Counter(), 'read_true': 0, 'gate': 0, 'n': 0, 'late': collections.Counter()})
    for r in R:
        if r['rs'] != rs or r['ver'] != 'v12': continue
        rl = r['res']['ruled_lines_read'] if isinstance(r['res']['ruled_lines_read'], list) else []
        rl_ids = {x[0] for x in rl}
        for line, d in r['res']['lines'].items():
            if req(d['ruled_out']):
                p = per[(r['task'], line)]
                p['n'] += 1; p['eps'].add(r['eid']); p['agents'][r['agent']] += 1; p['reasons'][d['ruled_out']] += 1
                p['gate'] += line in rl_ids
                if r['res'].get('late_branch'):
                    pb = r['res'].get('proven_basket')
                    p['late']['proven basket' if pb and not str(pb).startswith('ERR') and pb != 'None' else 'decline'] += 1
    tot = collections.Counter()
    for r in R:
        if r['rs'] == rs and r['ver'] == 'v12':
            for line in r['cart']: tot[(r['task'], line)] += 1
    for (t, l), p in sorted(per.items()):
        print(f"  {t} {l}: ruled in {p['n']}/{tot[(t,l)]} accepted episodes; gate holds {p['gate']}; reasons {dict(p['reasons'])}; late {dict(p['late'])}; agents {dict(p['agents'])}")
        print(f"      task needs {rs}: {NE[t][rs]}")
