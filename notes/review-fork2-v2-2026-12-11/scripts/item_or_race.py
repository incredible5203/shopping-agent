"""Shopper replies to questions whose item name holds "or" (for example "the sweatshirt or hoodie"), in real race
episodes, overall and within tasks.

Input: the per-message table written by forks/fork_1/analysis/race48/pacing_forms.py (race-phase messages of the
harvested public episode feedback, races 47-48). A question of the form "What/Which P would you like for the I?" is
split into its property part P and item part I. A reply counts as confused or pacing by that tool's patterns.
Usage: python3 -I item_or_race.py RACE_MESSAGES_JSON
"""
import collections
import json
import re
import statistics as st
import sys

rows = json.load(open(sys.argv[1]))
FORM = re.compile(r"(?i)^(what|which) (.+?) (would you like|do you want|do you prefer|are you looking for|should .+?) (for|in|on) (?:the |your |a )?(.+?)\?$")


def kind(message):
    match = FORM.match(message.strip())
    if not match:
        return None
    return bool(re.search(r'\bor\b|/', match.group(5))), bool(re.search(r',|\bor\b|\band\b', match.group(2)))


overall = collections.defaultdict(collections.Counter)
for r in rows:
    k = kind(r['msg'])
    if k:
        key = ('stacked' if k[1] else 'one property') + (' + item name with or' if k[0] else '')
        overall[key]['messages'] += 1
        overall[key]['confused'] += r['conf']
        overall[key]['pacing'] += r['pace']
for key, c in sorted(overall.items()):
    print(f"{key}: {c['messages']} messages, confused {c['confused'] / c['messages']:.3f}, pacing {c['pacing'] / c['messages']:.3f}")
for stacked in (False, True):
    by = collections.defaultdict(lambda: ([], []))
    for r in rows:
        k = kind(r['msg'])
        if k and k[1] == stacked:
            by[r['task']][0 if k[0] else 1].append(bool(r['conf'] or r['pace']))
    diffs = [st.mean(a) - st.mean(b) for a, b in by.values() if a and b]
    print(f"within tasks, {'stacked' if stacked else 'one property'}: {len(diffs)} tasks with both forms; an item name with or "
          f"changes confused-or-pacing replies by {st.mean(diffs):+.3f}")
