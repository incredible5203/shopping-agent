"""What runs did after their decline call was answered with a note instead of ending the episode.

In some tasks the world answers the first no-purchase call with a note and lets the episode go on (for example "I
have loosened up on color, the way you ease off the clutch on a hill."). For every run with such a call:
- the note's kind: a relaxation (the shopper gives up or loosens a requirement) or another note;
- what the run did next: placed an order, or declined again;
- whether it passed.

Counted per agent and over all agents, and the pass rate of each response to a relaxation note.

Usage: python3 -I refusal_notes.py RAW_DIR [RAW_DIR ...]
"""
import collections
import glob
import gzip
import json
import os
import re
import sys

DECLINE = re.compile(r'refuse|decline|pass_?order|passorder|reject|abandon|no_?purchase|nothing|end_?without|give_?up|skip', re.I)
RELAX = re.compile(r'loosen|relax|ease off|give up|gave up|drop|let go|not fussed|no longer|never mind|wish than a need|'
                   r'do without|forget (?:the|about)|scrap|flexible|any .* will do|don\'t need', re.I)


def notes(obs):
    out = []
    if isinstance(obs, dict):
        for k, v in obs.items():
            if isinstance(v, list) and v and all(isinstance(x, str) for x in v) and k != 'search_rows':
                out.extend(v)
            elif isinstance(v, dict):
                out.extend(notes(v))
    return out


def main():
    for raw in sys.argv[1:]:
        selection = json.load(open(raw + '/race-selection.json'))['agents']
        table = collections.defaultdict(collections.Counter)
        examples = []
        for agent in selection:
            doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
            for group in (doc.get('body') or {}).get('generated_results') or []:
                for item in (group.get('items') or {}).get('items') or []:
                    paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                    if not paths:
                        continue
                    body = json.load(gzip.open(paths[0]))['body']
                    note = None
                    for step in body.get('interaction') or []:
                        for call in step.get('calls') or []:
                            if note is None and DECLINE.search(str(call.get('tool_name'))):
                                found = notes(call.get('observation'))
                                if found:
                                    note = found[0]
                    if note is None:
                        continue
                    kind = 'relaxation' if RELAX.search(note) else 'other note'
                    then = 'ordered' if body.get('termination_code') == 'placed_order' else 'declined again'
                    for key in (agent['agent_name'], 'all agents'):
                        table[key][(kind, then, bool(body.get('passed')))] += 1
                    if kind == 'relaxation' and len(examples) < 4:
                        examples.append(note[:120])
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        for name in ['all agents'] + sorted(k for k in table if k != 'all agents'):
            c = table[name]
            parts = []
            for kind in ('relaxation', 'other note'):
                for then in ('ordered', 'declined again'):
                    n = c[(kind, then, True)] + c[(kind, then, False)]
                    if n:
                        parts.append(f'{kind}, {then}: {n} (passed {c[(kind, then, True)]})')
            if parts:
                print(f'   {name[:20]:20s} ' + '; '.join(parts))
        for e in examples:
            print('   example relaxation note:', e)


if __name__ == '__main__':
    main()
