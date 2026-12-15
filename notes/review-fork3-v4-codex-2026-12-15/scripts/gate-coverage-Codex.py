"""Count process requirements and gate calls in the saved J3 + J4 records.

Run with the paths to f3v3 and f3v4, in that order. This script reads data only.
"""
from collections import Counter
import json
from pathlib import Path
import sys


def content(row):
    raw = row['request']['messages'][0]['content']
    return raw if isinstance(raw, str) else ' '.join(x.get('text', '') for x in raw)


for version, base in zip(('f3v3', 'f3v4'), sys.argv[1:]):
    total = gates = 0
    episodes = set()
    briefs = set()
    due = set()
    stages = Counter()
    for cell in ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5'):
        path = Path(base) / f'{cell}-{version}-s0'
        with (path / 'calls.jsonl').open() as source:
            for row in map(json.loads, source):
                total += 1
                episode = cell, row['episode']
                episodes.add(episode)
                prompt = content(row)
                gates += int('A shopping agent is about to' in prompt[:200] or 'STEPS DUE NOW' in prompt)
                if not prompt.startswith('You prepare a shopping task'):
                    continue
                reply = row['response']['choices'][0]['message']['content'] or ''
                try:
                    parsed = json.loads(reply[reply.index('{'):reply.rindex('}') + 1])
                except ValueError:
                    continue
                if isinstance(parsed, dict) and 'process' in parsed:
                    briefs.add(episode)
                    if parsed['process']:
                        due.add(episode)
                        stages.update(p.get('when') for p in parsed['process'])
    print(version, 'episodes', len(episodes), 'model_calls', total,
          'episodes_with_parsed_process_field', len(briefs),
          'episodes_with_nonempty_process', len(due), 'stages', dict(stages), 'gate_calls', gates)
