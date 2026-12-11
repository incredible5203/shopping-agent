"""The R20 replica's rule for a new question, against the qualifying shopper's recorded answers, by position.

The replica (`tests/r20_replica_world.py`, `Shopper.reply`) answers a question it has a record for with the recorded
reply. Any other question that "touches" a held-back property's words reveals it at a rate set by its band, wherever
the property stands in the message:
- `full_few`: every word, at most two properties listed;
- `full_many`: every word, more listed;
- `partial`: one 4+ letter word.

Here every recorded qualifying question is put to the replica's rule for a new question (the recorded lookup is
skipped), and the replica's reveal / no reveal is compared with the recorded answer. The rows are split by where the
held-back property stands, as in `position_law.py`.

Usage: python3 -I replica_vs_record.py REPO_ROOT
"""
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

root = Path(sys.argv[1])
sys.path.insert(0, str(root / 'tests'))
import r20_replica_world as RW  # noqa: E402

tasks = json.load(gzip.open(root / 'notes/qualifying-replica/data/tasks.json.gz'))
model = json.load(gzip.open(root / 'notes/qualifying-replica/data/shopper_model.json.gz'))
SHARED = {'type', 'size', 'speed', 'table', 'maximum', 'minimum', 'max', 'min', 'the', 'of', 'a'}


def parts(question):
    q = question.lower()
    m = (re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is)\b', q) or re.search(r'preference (?:on|for)\s+(.*?)(?:\?|$| for )', q)
         or re.search(r'particular\s+(.*?)(?:\?|$| for |\. )', q))
    if not m:
        return None
    return [p.strip(' ,.?') for p in re.split(r',|\bor\b|\band\b|/', m.group(1)) if p.strip(' ,.?')]


table = defaultdict(Counter)
for tid, t in sorted(tasks.items()):
    needs = t.get('hidden_needs') or []
    if not needs:
        continue
    shopper = RW.Shopper(t, model)
    for need in needs:
        field = need['field']
        keys = [w for w in re.findall(r'[a-z]+', field.lower()) if w not in SHARED]
        reveals = set(need.get('reveals') or {}) | {need.get('reveal') or ''}
        for row in t['shopper'].get('qa') or []:
            listed = parts(row['q'])
            if not listed:
                continue
            hit = [i for i, p in enumerate(listed) if any(re.search(rf'\b{k}\b', p) for k in keys)]
            kind = 'not named' if not hit else 'named alone' if len(listed) == 1 else 'named first of several' if hit[0] == 0 else 'named after others'
            said = row['a'] in reveals or field.lower() in row['a'].lower()
            got, band = shopper.need_touched(row['q'])
            replica = bool(got is not None and got['field'] == field and shopper._draw(row['q']) < (model['reveal_rate'].get(band, 0.0)))
            c = table[kind]
            c['asked'] += row['n']
            c['recorded reveal'] += row['n'] * said
            c['replica reveal'] += row['n'] * replica
            c['replica reveals, record does not'] += row['n'] * (replica and not said)
            c['record reveals, replica does not'] += row['n'] * (said and not replica)

print('Recorded qualifying questions (weighted by n), held-back property by position:')
for kind in ('not named', 'named alone', 'named first of several', 'named after others'):
    c = table[kind]
    print(f'  {kind:24} asked {c["asked"]:5} | recorded reveal {c["recorded reveal"]:4} ({100 * c["recorded reveal"] / max(c["asked"], 1):5.1f}%) '
          f'| replica reveal {c["replica reveal"]:4} ({100 * c["replica reveal"] / max(c["asked"], 1):5.1f}%) '
          f'| replica only {c["replica reveals, record does not"]:4} | record only {c["record reveals, replica does not"]:4}')
