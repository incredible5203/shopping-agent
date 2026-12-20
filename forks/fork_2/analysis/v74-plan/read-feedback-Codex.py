"""Reconcile per-turn shopper text with the handoff. Keep intermediate turn files in scratch only."""
import sys,json,lzma
from pathlib import Path
from collections import Counter,defaultdict
w=Path(sys.argv[1])
def records(r):
    if r==59:
        for p in sorted((w/'official/r59/feedback').glob('*.json')):
            yield json.loads(p.read_bytes())
        return
    f='notes/race52-57-main-Codex/source/race57.jsonl.xz' if r==57 else 'winners/research/race58-2026-12-19/feedback.jsonl.xz'
    with lzma.open(f) as stream:
        for line in stream:
            doc=json.loads(line)
            yield doc.get('body',doc)
for r in (57,58,59):
    seen=set()
    by=defaultdict(Counter)
    with (w.parent/f'turns{r}.jsonl').open('w') as stream:
        for doc in records(r):
            key=doc['episode_result_id']
            assert key not in seen and doc['phase']=='RACE'
            seen.add(key)
            task=doc['task_id']
            turns=[[s['step_index'],s.get('message'),s['shopper_message'].strip()]for s in doc['interaction'] if s.get('shopper_message')]
            by[task].update(t[2] for t in turns)
            print(json.dumps([key,task,doc['family'],doc['passed'],turns]),file=stream)
    hand=[json.loads(l)for l in (w/f'neutral/race{r}-tasks.jsonl').read_text().splitlines()]
    assert len(by)==len(hand)==90
    assert all(by[o['task_id']]==o['shopper_replies']for o in hand)
    print(r,len(seen),sum(sum(c.values())for c in by.values()),flush=True)
