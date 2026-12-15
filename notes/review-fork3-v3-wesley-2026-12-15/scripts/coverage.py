"""How many properties an agent's messages name in a replica run: the distinct properties named over the run, and
the commonest question sizes (properties per message, message by message).

usage: python3 -I -B coverage.py LABEL=RUN[,RUN...] [LABEL=RUN[,RUN...] ...]     (run folders; glob patterns allowed)
"""
import collections
import glob
import json
import os
import re
import statistics
import sys

norm = lambda t: ' '.join(re.sub(r'[^a-z0-9]+', ' ', str(t).lower()).split())


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    return [norm(p) for p in re.split(r',|\bor\b|\band\b|/', m.group(1)) if norm(p)] if m else []


for spec in sys.argv[1:]:
    label, patterns = spec.split('=', 1)
    runs = [r for p in patterns.split(',') for r in glob.glob(p)]
    distinct, forms = [], collections.Counter()
    for run in runs:
        for f in glob.glob(os.path.join(run, 'worlds', '*.json')):
            msgs = json.load(open(f)).get('messages') or []
            props = [listed(m) for m in msgs]
            distinct.append(len({p for ps in props for p in ps}))
            forms['-'.join(str(len(p)) for p in props)] += 1
    print(f"{label}: runs {len(distinct)}; distinct properties named in a run: median {statistics.median(distinct)}, mean {statistics.mean(distinct):.2f}; "
          f"commonest question sizes: {', '.join(f'{k} ({v})' for k, v in forms.most_common(5))}")
