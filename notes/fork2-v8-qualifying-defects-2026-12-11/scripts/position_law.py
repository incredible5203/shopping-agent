"""How the qualifying shopper answers a question that lists several properties.

Input: the qualifying replica's tasks (`notes/qualifying-replica/data/tasks.json.gz`). For each task with held-back
properties, `shopper.qa` holds the questions agents sent on the qualifying suite and the shopper's recorded answers,
with counts (`n`).

For each question and each held-back property of its task:
- the question's property list is split on commas, "or", "and" and "/";
- a listed property names the held-back one when it contains the held-back property's distinguishing word: its name's
  words without words that many property names share ("type", "size", "speed", "table", "maximum", "max"). So "pack"
  for pack type, "base" for table base, "download" for maximum download speed. Semantic names the shopper also
  accepts ("serving format", "connectivity type") are not counted;
- the answer reveals it when it is one of the task's recorded reveal texts or names the property.

Part 1: reveal rate by where the held-back property stands: not named, alone, first of several, after others.
Part 2: for "first of several", the rate by the exact first listed name (is the name the shopper's own word?).
Part 3: for "after others", the rate by the property listed first: a name the shopper keeps as its own subject (a
decoy) takes the message; a name it does not keep lets the message through to the held-back property.

Usage: python3 -I position_law.py TASKS_JSON_GZ
"""
import gzip
import json
import re
import sys
from collections import Counter, defaultdict

SHARED = {'type', 'size', 'speed', 'table', 'maximum', 'minimum', 'max', 'min', 'the', 'of', 'a'}
tasks = json.load(gzip.open(sys.argv[1]))


def parts(question):
    q = question.lower()
    m = (re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is)\b', q) or re.search(r'preference (?:on|for)\s+(.*?)(?:\?|$| for )', q)
         or re.search(r'particular\s+(.*?)(?:\?|$| for |\. )', q))
    if not m:
        return None
    return [p.strip(' ,.?') for p in re.split(r',|\bor\b|\band\b|/', m.group(1)) if p.strip(' ,.?')]


table = defaultdict(Counter)
first_name = defaultdict(Counter)
before = defaultdict(Counter)
for tid, t in sorted(tasks.items()):
    for need in t.get('hidden_needs') or []:
        field = need['field']
        keys = [w for w in re.findall(r'[a-z]+', field.lower()) if w not in SHARED]
        reveals = set(need.get('reveals') or {}) | {need.get('reveal') or ''}
        for row in t['shopper'].get('qa') or []:
            listed = parts(row['q'])
            if not listed:
                continue
            hit = [i for i, p in enumerate(listed) if any(re.search(rf'\b{k}\b', p) for k in keys)]
            said = row['a'] in reveals or field.lower() in row['a'].lower()
            if not hit:
                kind = 'not named'
            elif len(listed) == 1:
                kind = 'named alone'
            elif hit[0] == 0:
                kind = 'named first of several'
                first_name[(field, listed[0])]['asked'] += row['n']
                first_name[(field, listed[0])]['revealed'] += row['n'] * said
            else:
                kind = 'named after others'
                before[(field, listed[0])]['asked'] += row['n']
                before[(field, listed[0])]['revealed'] += row['n'] * said
            for key in (kind, (field, kind)):
                table[key]['asked'] += row['n']
                table[key]['revealed'] += row['n'] * said


def pct(c):
    return f'{100 * c["revealed"] / max(c["asked"], 1):5.1f}%'


print('Part 1. All seven held-back properties (weighted by the recorded n):')
for kind in ('not named', 'named alone', 'named first of several', 'named after others'):
    c = table[kind]
    print(f'  {kind:24} asked {c["asked"]:5}  revealed {c["revealed"]:5}  ({pct(c)})')
print('\n  By property:')
for key in sorted(k for k in table if isinstance(k, tuple)):
    c = table[key]
    print(f'  {key[0]:24} {key[1]:24} asked {c["asked"]:4}  revealed {c["revealed"]:4}  ({pct(c)})')
print('\nPart 2. Named first of several, by the first listed name (asked >= 3):')
for key, c in sorted(first_name.items(), key=lambda kv: (kv[0][0], -kv[1]['asked'])):
    if c['asked'] >= 3:
        print(f'  {key[0]:24} first "{key[1]}"'.ljust(70) + f' asked {c["asked"]:4}  revealed {c["revealed"]:4}  ({pct(c)})')
print('\nPart 3. Named after others, by the property listed first (asked >= 3):')
for key, c in sorted(before.items(), key=lambda kv: (kv[0][0], -kv[1]['asked'])):
    if c['asked'] >= 3:
        print(f'  {key[0]:24} after "{key[1]}"'.ljust(70) + f' asked {c["asked"]:4}  revealed {c["revealed"]:4}  ({pct(c)})')
