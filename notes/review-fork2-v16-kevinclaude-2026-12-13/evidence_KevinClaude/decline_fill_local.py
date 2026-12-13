"""fork_2's own local runs: every decline fill that put lines in the cart (trace kind decline_filled, filled true),
the model's next actions, and the run's verdict. Run: python3 -I -B decline_fill_local.py <forks/fork_2/eval>"""
import glob, json, os, sys
E = sys.argv[1]
for f in sorted(glob.glob(os.path.join(E, 'run*/events/*.json'))):
    try:
        ev = json.load(open(f))
    except Exception:
        continue
    if not isinstance(ev, list):
        continue
    run = f.split('/')[-3]
    slot, task = os.path.basename(f)[:-5].split('-', 1)
    for i, e in enumerate(ev):
        if e.get('kind') != 'decline_filled' or not e.get('filled'):
            continue
        nxt = []
        for x in ev[i + 1:]:
            if x.get('kind') == 'turn':
                nxt.append(','.join(c['name'] + ('(' + c.get('arguments', '')[:50] + ')' if c['name'] in ('put_quantity', 'stash_to_cart') else '') for c in x.get('calls') or []))
            if len(nxt) == 3:
                break
        verdict = '?'
        for line in open(os.path.join(E, run, 'episodes.jsonl')):
            ep = json.loads(line)
            if ep['task'] == task and ep.get('slot', slot) == slot:
                verdict = (ep.get('verdict') or {}).get('category')
        print(f'{run:34s} {task[:44]:44s} filled {e.get("lines")} -> {" | ".join(nxt)[:170]} => {verdict}')
