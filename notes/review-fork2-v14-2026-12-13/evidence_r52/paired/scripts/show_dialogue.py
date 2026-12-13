"""For the paired rows of a stage, print both runs' questions and reply classes. Usage: show_dialogue.py RAW ROWS.jsonl STAGE"""
import json, sys, os, collections
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402
raw, rows_path, stage = sys.argv[1], sys.argv[2], sys.argv[3]
rows = [json.loads(l) for l in open(rows_path) if json.loads(l)['stage'] == stage]
runs = R.load(raw)
by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
idx = {(r['agent'], r['task'], r['validator'][:6]): r for r in runs}
for row in rows:
    print(f"\n#### {row['task']} {row['family']} {row['shape']} pair={row['pair']} winner={row['winner']} stage={row['stage']} / {row['detail']}  held={row['held']} budget={row['budget']}")
    for ag, v in (('train', row['validator_a']), ('sasu_v8', row['validator_b'])):
        r = idx[(ag, row['task'], v)]
        print(f"  [{ag} {v}] passed={r['passed']} cat={r['category']} heard_held={sorted(r['heard'] & held[row['task']])} order={dict(r['cart'])} events={r['events']}")
        for (m, rep), k in zip(r['pairs'], r['classes']):
            print(f"     Q: {m[:150]}")
            print(f"     A[{k}]: {rep[:150]}")
