"""Decision replay for D4: code checks of the request reading (agent_v4 plan).

**The defect.** One model reading of the request was used as the task, unchecked.
- The four-goal basket `t-2f74bb051d+…` was read with a whole-order budget of 2800 in run30, run32 and run38. 2800
  is the sneakers' own limit; the hoodie's is 8300. Each time the basket ended without a purchase.
- Other runs read the same prompt with the 2800 dropped entirely.

**The change.** `brief_conflicts` checks a reading against the request text:
1. A whole-order budget below an item's own limit, or equal to one item's limit.
2. An amount with a currency unit that no budget holds.
3. A sentence with "must", "has to", "have to", "got to" or "needs to be" that shares no content word with the
   reading. A sentence naming an amount is left to check 2.

On a conflict the request is read once more with the conflicts named. A whole-order total below an item's own limit is
dropped by code if it survives.

**What this replays.** Every recorded reading of fork_2's paid runs 25-38, taken from the events' `brief`, with the
request text from the same episode's reading call. It reports:
- which readings raise a conflict, by kind;
- whether the known misreadings are flagged.

**The bar:**
- every reading with the 2800 total on that basket is flagged by check 1;
- the share of readings flagged at all stays small. Each flag costs one re-reading call, and a re-reading is adopted
  only when it has fewer conflicts, so a false flag costs money, not correctness.

Usage: python3 -I checks/brief_conflicts.py AGENT_PATH EVAL_RUN_DIR [...]
"""
import collections
import glob
import gzip
import json
import os
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')


def readings(run):
    requests = {}
    path = os.path.join(run, 'calls.jsonl.gz')
    if not os.path.exists(path):
        return
    for line in gzip.open(path, 'rt'):
        row = json.loads(line)
        msgs = (row.get('request') or {}).get('messages') or []
        text = msgs[0].get('content') if msgs and isinstance(msgs[0].get('content'), str) else ''
        if text.startswith('You prepare a shopping task') and 'REQUEST:\n' in text and row['episode'] not in requests:
            requests[row['episode']] = text.split('REQUEST:\n', 1)[1].split('\n\nOPENING NOTE FROM THE STORE:')[0]
    for f in sorted(glob.glob(os.path.join(run, 'events', '*.json'))):
        episode = os.path.basename(f)[:-5].replace('-', ':', 1)
        briefs = [e['brief'] for e in json.load(open(f)) if isinstance(e, dict) and e.get('kind') == 'brief' and isinstance(e.get('brief'), dict)]
        if briefs and episode in requests:
            yield episode, requests[episode], briefs[0]


def main():
    m, _client = LIB['load'](sys.argv[1])
    ep = m.Loom({'environment': {'policy_view': {'query': 'replay', 'tools': [], 'max_steps': 38}, 'binding': {}}})
    if not hasattr(ep, 'brief_conflicts'):
        print('this agent has no reading check (D4 not built)')
        return
    kinds, total, flagged, known, known_flagged = collections.Counter(), 0, 0, 0, 0
    examples = []
    for run in sys.argv[2:]:
        for episode, request, brief in readings(run):
            ep.request = request
            found = ep.brief_conflicts(brief)
            total += 1
            flagged += bool(found)
            for c in found:
                kinds['1 budget arithmetic' if 'whole-order budget' in c else '2 amount not held' if 'names the amount' in c else '3 marked sentence not held'] += 1
            if '+' in episode and '2f74bb051d' in episode and brief.get('budget') == 2800:
                known += 1
                known_flagged += any('whole-order budget' in c for c in found)
            if found and len(examples) < 10:
                examples.append((os.path.basename(run), episode.split(':', 1)[1][:40], found[0][:150]))
    print(f'readings {total}, flagged {flagged} ({flagged / max(1, total):.0%}); conflicts by kind: {dict(kinds)}')
    print(f'known misreadings (2800 as the whole-order budget): {known_flagged} of {known} flagged by check 1')
    for e in examples:
        print('  ', e)
    print('passed' if known and known_flagged == known else 'FAILED')


if __name__ == '__main__':
    main()
