"""Race-48 outcome profile by basket size: one agent's public episode feedback against the field.

The item count of a task comes from the race's harvested orders (`race.json.gz` of the qualifying replica): the line
count of its passed orders, else the most common line count of its placed orders. Basket completeness of placed orders
is not reported: the item count is itself taken from placed orders where none passed, and line counts estimated from
cart calls matched the known orders in only about half the cases.

Usage: python3 -I race48_profile.py RACE_JSON_GZ NAME=FEEDBACK_DIR [NAME=FEEDBACK_DIR ...]
"""
import collections
import glob
import gzip
import json
import re
import statistics as st
import sys

RACE48 = 'ce82f190-3a2c-406b-b201-ee7d6a6104d7'
CONF = re.compile(r"(?i)(?:don'?t (?:follow|understand|get (?:it|that|what))|not following|what do you mean|lost me|in simpler|simpler (?:terms|form|words|version)|clearer version|plainly|plain (?:words|english|terms)|confus\w*|rephrase|say that again|come again|over my head|too technical|jargon|could not decode|did not land|flew past|pardon\?|not sure what you)")


def lines_of(order_key):
    try:
        return len(json.loads(order_key)) if order_key and order_key.startswith('[') else None
    except ValueError:
        return None


def task_items(episodes):
    passed, placed = collections.defaultdict(list), collections.defaultdict(list)
    for e in episodes:
        n = lines_of(e.get('order_key'))
        if n:
            (passed if e['passed'] else placed)[e['task_id']].append(n)
    items = {}
    for task in set(passed) | set(placed):
        pool = passed.get(task) or placed.get(task)
        items[task] = collections.Counter(pool).most_common(1)[0][0]
    return items


def from_feedback(folder):
    rows = []
    for path in glob.glob(folder + '/*.json'):
        fb = json.load(open(path))
        replies = [c['observation']['value'] for st_ in fb.get('interaction') or [] for c in st_.get('calls') or []
                   if isinstance(c.get('observation'), dict) and isinstance(c['observation'].get('value'), str)]
        rows.append({'episode_result_id': fb['episode_result_id'], 'task_id': fb['task_id'], 'passed': fb['passed'],
                     'failure_category': fb.get('failure_category'), 'termination_code': fb.get('termination_code'),
                     'end_reason': fb.get('end_reason'), 'step_count': fb.get('step_count') or 0,
                     'messages': len(replies), 'confused': any(CONF.search(r) for r in replies)})
    return rows


def profile(rows, items):
    out = {}
    for label, want in (('single', lambda n: n == 1), ('multi', lambda n: n >= 2), ('all', lambda n: True)):
        group = [r for r in rows if r['task_id'] in items and want(items[r['task_id']])]
        if not group:
            continue
        steps = sorted(r['step_count'] for r in group)
        out[label] = {
            'episodes': len(group), 'passed': sum(r['passed'] for r in group),
            'pass_rate': round(sum(r['passed'] for r in group) / len(group), 3),
            'declined': sum(r['termination_code'] == 'declined' for r in group),
            'placed': sum(r['termination_code'] == 'placed_order' for r in group),
            'no_order_no_decline': sum(r['termination_code'] not in ('placed_order', 'declined') for r in group),
            'failures': dict(collections.Counter(r['failure_category'] for r in group if not r['passed']).most_common()),
            'end_reason': dict(collections.Counter(r['end_reason'] for r in group).most_common()),
            'steps_median_p90': [st.median(steps), steps[int(0.9 * (len(steps) - 1))]],
        }
        conf = [r for r in group if r.get('confused') is not None]
        if conf and any(r['confused'] for r in conf):
            out[label]['confused_episodes'] = sum(r['confused'] for r in conf)
            out[label]['confused_passed'] = sum(r['passed'] for r in conf if r['confused'])
    return out


def main():
    race = json.load(gzip.open(sys.argv[1]))
    episodes = [e for e in race['episodes'] if e['race_id'] == RACE48]
    items = task_items(episodes)
    by_agent = collections.defaultdict(list)
    for e in episodes:
        by_agent[e['agent_version_id']].append(e)
    report = {'tasks': dict(collections.Counter('multi' if n >= 2 else 'single' for n in items.values())),
              'field_22_agents': profile([r for rows in by_agent.values() for r in rows], items)}
    for arg in sys.argv[2:]:
        name, folder = arg.split('=', 1)
        report[name] = profile(from_feedback(folder), items)
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
