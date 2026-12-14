"""Every model call that stopped at its token limit or came back with neither text nor a tool call, in logged runs,
by the head of its first message, its finish reason and its model (H heavy, L light). Nothing is run.

usage: python3 -I -B truncated_calls.py NAME=RUN_ROOT[,RUN_ROOT...] [NAME=RUN_ROOT[,RUN_ROOT...] ...]
"""
import collections
import glob
import json
import sys

for spec in sys.argv[1:]:
    name, roots = spec.split('=', 1)
    n, cut = 0, collections.Counter()
    for root in roots.split(','):
        for f in glob.glob(root + '/*/calls.jsonl'):
            for line in open(f):
                r = json.loads(line)
                n += 1
                req = r.get('request') or {}
                ch = ((r.get('response') or {}).get('choices') or [{}])[0]
                msg = ch.get('message') or {}
                if ch.get('finish_reason') == 'length' or (r.get('status') == 200 and not msg.get('content') and not msg.get('tool_calls')):
                    m = req.get('messages') or []
                    x = m[0].get('content') if m else ''
                    if isinstance(x, list):
                        x = ' '.join(str(p.get('text') or '') for p in x if isinstance(p, dict))
                    head = 'loop turn' if req.get('tools') else ' '.join(str(x).split())[:45]
                    cut[(head, ch.get('finish_reason'), 'H' if 'sonnet' in r['model'] else 'L', r['episode'].split(':', 1)[-1].count('+') + 1)] += 1
    print(f'{name}: {n} calls; cut or empty: {sum(cut.values())}')
    for (head, finish, side, goals), v in sorted(cut.items()):
        print(f'   {v:3d}  {side} {finish}  {goals} goal(s)  {head!r}')
