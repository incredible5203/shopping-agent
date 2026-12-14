"""What a paid wave can still spend: the key's own limit and the account's credit, read from the provider.

The runner bounds the spend of one run. Two other bounds sit above it, and both have stopped runs of this work:
the key's total limit (December 13, 18:00 UTC: 116 runs cut off) and the account's credit, which every key of the
account draws on (December 14, 00:40 UTC: a wave of 32 runs cut off half way, with $63 still left on the key).
A request is refused for lack of credit before the balance is zero, because requests in flight reserve what they
may cost. The check asks for the wave's cost and $3 more.

It is key_headroom.py of notes/fork2-phase1-phase2-wesley-2026-12-13/scripts with one change: the key file is named
by KEY_FILE, which must be set. Only the numbers are printed, never the key. The two requests are free.

usage: KEY_FILE=/path/to/key python3 -I -B key_headroom.py [NEEDED_USD]
       (exit status 1 when less than NEEDED_USD + 3 is left)
"""
import json
import os
import sys
import urllib.request

sys.dont_write_bytecode = True
if not os.environ.get('KEY_FILE'):
    sys.exit('set KEY_FILE to the key file of this session')
key = open(os.environ['KEY_FILE']).read().strip()


def get(path):
    request = urllib.request.Request('https://openrouter.ai' + path, headers={'Authorization': 'Bearer ' + key})
    with urllib.request.urlopen(request, timeout=30) as reply:
        return json.loads(reply.read().decode()).get('data') or {}


k, c = get('/api/v1/key'), get('/api/v1/credits')
left_key = k.get('limit_remaining')
left_account = (c.get('total_credits') or 0) - (c.get('total_usage') or 0)
print(f"key: used ${k.get('usage'):.2f}" + (f" of ${k.get('limit'):.2f}; left ${left_key:.2f}" if k.get('limit') is not None else '; no limit set'))
print(f"account: used ${c.get('total_usage'):.2f} of ${c.get('total_credits'):.2f} of credit; left ${left_account:.2f}")
left = min(x for x in (left_key, left_account) if x is not None)
print(f'a wave can use ${left:.2f}')
if len(sys.argv) > 1 and left < float(sys.argv[1]) + 3:
    print(f'not enough for a wave of ${float(sys.argv[1]):.2f}: its cost and $3 more should be left, because requests in flight reserve credit')
    sys.exit(1)
