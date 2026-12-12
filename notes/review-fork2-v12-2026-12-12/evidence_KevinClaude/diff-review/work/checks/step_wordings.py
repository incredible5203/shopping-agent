"""Every procedure step wording fork_2's runs have read, through the agent's own step classifiers (Wesley's v10
review, 3.2; agent_v11 plan, G6).

The agent recognises a shelf-offer step (the choose-stage rewrite, G2a) and an approval step (G2b, R-A) from a
step's wording. A new wording can be missed or placed twice, and until now that showed only in a paid smoke. This
check reads the briefs recorded in forks/fork_2/eval/run*/events, and for each distinct step wording reports:
- **offer:** the agent's own `_offer_step`: a telling step about the item's products (`SHOW_STEP` or `OFFER_STEP`,
  with `PRODUCT_STEP` or the item's own words);
- **approval:** `APPROVAL_STEP`;
- **telling, not placed:** a telling step that is neither. It is listed so that a new offer wording is a reported
  case, not a smoke surprise.

It fails when a wording is placed as both an offer and an approval.

Usage: python3 -I checks/step_wordings.py AGENT_PATH
"""
import collections
import glob
import json
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
LIB = runpy.run_path(str(HERE.with_name('finish.py')), run_name='lib')


def main():
    m, _ = LIB['load'](sys.argv[1])
    seen = collections.Counter()
    items = {}
    for path in glob.glob(str(HERE.parents[1] / 'eval' / 'run*' / 'events' / '*.json')):
        try:
            events = json.load(open(path))
        except Exception:
            continue
        brief = next((e.get('brief') for e in events if isinstance(e, dict) and e.get('kind') == 'brief'), None) or {}
        names = [str(i.get('name') or '') for i in brief.get('items') or [] if isinstance(i, dict)]
        for step in brief.get('process') or []:
            if isinstance(step, dict) and step.get('step'):
                key = (str(step.get('when')), ' '.join(str(step['step']).split()))
                seen[key] += 1
                items.setdefault(key, names)
    rows = collections.defaultdict(list)
    both = []
    for (when, text), count in sorted(seen.items(), key=lambda kv: -kv[1]):
        telling = bool(re.match(m.SHOW_STEP, text, re.I) or re.match(m.OFFER_STEP, text, re.I))
        offer = m._offer_step(text, items[(when, text)])
        approval = bool(re.search(m.APPROVAL_STEP, text, re.I))
        if offer and approval:
            both.append(text)
        kind = 'offer' if offer else 'approval' if approval else 'telling, not placed' if telling else 'other'
        rows[kind].append((count, when, text))
    for kind in ('offer', 'approval', 'telling, not placed', 'other'):
        print(f'{kind}: {len(rows[kind])} wordings, {sum(c for c, _, _ in rows[kind])} readings')
        for count, when, text in rows[kind][:12]:
            print(f'  {count:4d}  {when:7s} {text[:110]}')
    print('placed as both offer and approval:', both)
    print('passed' if not both else 'FAILED')


if __name__ == '__main__':
    main()
