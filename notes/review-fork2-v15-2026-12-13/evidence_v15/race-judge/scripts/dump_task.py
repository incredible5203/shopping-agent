"""Dump the dialogues of named agents on given tasks. Usage: python3 -I -B dump_task.py PKL AGENTS(comma) TASK [TASK ...]"""
import sys, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
agents = sys.argv[2].split(',')
for t in sys.argv[3:]:
    print('=' * 20, t)
    for r in runs:
        if r['task'] != t or r['agent'] not in agents:
            continue
        fw = r['writes'][0][:2] if r['writes'] else None
        print(f"-- {r['agent']} {r['validator']} {'PASS' if r['passed'] else 'fail'} fc={r.get('fc')} term={r.get('term')} steps={r.get('steps')} first_write={fw} writes={len(r['writes'])}")
        for i, m in enumerate(r['msgs']):
            pos = 'pre ' if (fw is None or (m['step'], m['ci']) < tuple(fw)) else 'post'
            print(f"   m{i+1} s{m['step']} {pos} > {m['text']}")
            print(f"            < {m['reply']}")
