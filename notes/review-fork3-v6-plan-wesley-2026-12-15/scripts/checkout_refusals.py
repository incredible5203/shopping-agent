"""Refused checkouts in a harvested race, per agent: how often each agent's checkout was refused, on what grounds, and
what the run did next.

A refused checkout is a call to the world's checkout tool whose answer holds a non-empty `refusal` list of shopper
messages (fork_2 v21's r3_checkout_events.py). Decline tools carry such lists too (`stand_down`, `refuse_order`, ...),
so the checkout tool is taken from the data: in each world, the tool of the last call of every run that ended with a
placed order (`termination_code` `placed_order`), over all harvested agents of the race.

Grounds, one per message: r3_checkout_events.py's own classifier, copied (budget down or up, price, stock, drop,
other; tested in that order).

After the first refusal of a run: another call of the checkout tool later in the run, whether such a call's answer
carries no refusal (accepted), whether the run ordered, and whether it passed; per agent, and per ground.

usage: python3 -I -B checkout_refusals.py RAW_DIR AGENT[,AGENT...]
"""
import collections
import gzip
import json
import os
import re
import sys

raw, agents = sys.argv[1], sys.argv[2].split(',')

# copied from forks/fork_2/analysis/v21-instruments/r3_checkout_events.py
GROUNDS = [
    ('budget', re.compile(r"\b\d{2,}[\d,.]*\b", re.I)),
    ('price', re.compile(r"gone up|dearer|more expensive|pricier|hike|raised|crept upward|marked higher|asks more money|"
                         r"(?:amount|money|price|sticker|dollar|cost|charge)\b.{0,40}\b(?:altered|not the same|moved|tweaked|different|"
                         r"changed|risen|rose|jumped|climbed|went up|up since|gone up)|costs different money|marked differently", re.I)),
    ('stock', re.compile(r"none left|no more|sold out|out of stock|\bgone\b|bare|bought the last|the last of|taken the final|zero left|"
                         r"run dry|nothing left|vanished|snapped up|all out|stockroom|warehouse|unobtainable|unavailable|"
                         r"disappeared|grabbed the lot", re.I)),
    ('drop', re.compile(r"no need to worry about|can go in the bin|let (?:it )?go|let go of|no longer (?:a requirement|matters|need)|"
                        r"forget (?:about )?the|drop \w+ from|drop the|not fussed|doesn'?t matter|was being (?:a bit )?precious|"
                        r"\baside\b|to one side|release \w+|leave \w+(?: \w+)? off|\bcan go\b|stop filtering|fuss(?:ed)? over|"
                        r"don'?t trouble yourself|loosen(?:ed)? up|off the (?:list|checklist)|widen the net|further afield", re.I)),
]
UP = re.compile(r"good news|topped up|more room|refund|raise|bonus|extra|up to|can now spend more|increased", re.I)


def ground(text):
    for name, rx in GROUNDS:
        if rx.search(text):
            if name == 'budget':
                return 'budget up' if UP.search(text) else 'budget down'
            return name
    return 'other'


def episodes(who=None):
    sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
    for a in sel:
        if who is not None and a.get('agent_name') != who and not str(a.get('agent_version_id', '')).startswith(who):
            continue
        path = os.path.join(raw, 'race', a['race_id'], a['agent_version_id'], 'problems.json.gz')
        if not os.path.exists(path):
            continue
        for g in json.load(gzip.open(path))['body'].get('generated_results') or []:
            for it in g['items']['items']:
                e = it.get('episode_result_id')
                f = os.path.join(raw, 'feedback', e[:2], f'{e}.json.gz') if e else ''
                if e and os.path.exists(f):
                    yield json.load(gzip.open(f))['body']


checkout = collections.defaultdict(set)
for body in episodes():
    calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
    if body.get('termination_code') == 'placed_order' and calls:
        checkout[body.get('family')].add(calls[-1].get('tool_name'))
print(f'refused checkouts in {raw}; checkout tools by world: { {w[:12]: sorted(t) for w, t in checkout.items()} }')
for who in agents:
    runs = refused = 0
    grounds = collections.Counter()
    after = collections.Counter()
    by_ground = collections.defaultdict(collections.Counter)
    for body in episodes(who):
        runs += 1
        tools = checkout.get(body.get('family'), set())
        calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
        first = next((i for i, c in enumerate(calls) if c.get('tool_name') in tools and isinstance(c.get('observation'), dict) and c['observation'].get('refusal')), None)
        if first is None:
            continue
        refused += 1
        kinds = {ground(str(m)) for m in calls[first]['observation']['refusal']}
        grounds.update(kinds)
        later = [c for c in calls[first + 1:] if c.get('tool_name') in tools]
        row = {'checked out again': bool(later),
               'accepted after': any(isinstance(c.get('observation'), dict) and not c['observation'].get('refusal') for c in later),
               'ordered': body.get('termination_code') == 'placed_order',
               'passed': bool(body.get('passed'))}
        for k, v in row.items():
            after[k] += v
        for k in kinds:
            by_ground[k]['runs'] += 1
            for name, v in row.items():
                by_ground[k][name] += v
    print(f'\n{who}: {runs} runs; first checkout refused in {refused} ({refused / runs:.1%})' if runs else f'\n{who}: no runs')
    if refused:
        print(f'   grounds (a run counts once per ground): {dict(grounds)}')
        print(f"   after the refusal: checked out again {after['checked out again']}, accepted {after['accepted after']}, ordered {after['ordered']}, passed {after['passed']}")
        for k, row in sorted(by_ground.items()):
            print(f"      {k:11s}: runs {row['runs']:3d}; checked out again {row['checked out again']:3d}; accepted {row['accepted after']:3d}; ordered {row['ordered']:3d}; passed {row['passed']:3d}")
