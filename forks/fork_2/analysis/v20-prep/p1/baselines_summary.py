"""The repaired cells' baselines (P1 of the v20 plan): per cell and arm, goals met, whole baskets, declines, goals
failed by the race's asking rule, and the shopper's reply kinds. Reported, not judged. Offline; reads run folders.

Usage:  python3 -I -B baselines_summary.py RUN_DIR [RUN_DIR ...]   (folders named CELL-ARM-sSEED)
"""
import ast
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
table = collections.defaultdict(lambda: collections.Counter())
for run in sys.argv[1:]:
    m = re.match(r'(\w+)-(\w+)-s(\d+)$', os.path.basename(run.rstrip('/')))
    cell, arm = m.group(1), m.group(2)
    t = table[(cell, arm)]
    t['runs'] += 1
    for line in open(os.path.join(run, 'episodes.jsonl')):
        e = json.loads(line)
        v = e.get('verdict')
        v = ast.literal_eval(v) if isinstance(v, str) else v
        parts = [p for d in (v.get('details') or []) for p in (d.get('parts') or [])]
        t['baskets'] += 1
        t['goals'] += len(parts) or len(e['task'].split('+'))
        t['met'] += sum(p.get('category') == 'correct' for p in parts)
        t['whole'] += bool(v.get('correct'))
        t['declined'] += bool(e.get('declines'))
        t['point_not_asked'] += sum(p.get('category') == 'point_not_asked' for p in parts)
        t['points'] += sum(p.get('points', 0) for p in parts)
        t['asked'] += sum(p.get('asked', 0) for p in parts)
        t['led'] += sum(p.get('led', 0) for p in parts)
        t['heard'] += sum(p.get('heard', 0) for p in parts)
    for w in glob.glob(os.path.join(run, 'worlds', '*.json')):
        for row in json.load(open(w)).get('shopper_log') or []:
            t['reply ' + str(row.get('kind'))] += 1
for (cell, arm), t in sorted(table.items()):
    replies = {k[6:]: v for k, v in t.items() if k.startswith('reply ')}
    print(f"{cell:4} {arm:4} runs {t['runs']}, baskets {t['baskets']}: goals met {t['met']} of {t['goals']}, whole {t['whole']}, "
          f"declined {t['declined']}, failed for a point unasked {t['point_not_asked']}; points {t['points']}: asked {t['asked']}, "
          f"led {t['led']}, heard {t['heard']}; replies {dict(sorted(replies.items()))}")
