"""What the paid-run key has used and what it may still use, read from the provider; only the numbers are printed.

The runner bounds the spend of one run, not of the key. On December 13 the key's total limit was reached with 116
runs in flight or queued. Run this before a wave and compare what the wave will cost with what is left.

usage: python3 -I -B key_headroom.py [NEEDED_USD]      (exit status 1 when less than NEEDED_USD is left)
"""
import json
import sys
import urllib.request

sys.dont_write_bytecode = True
key = open('/home/wesley/.oro-openrouter-key').read().strip()
request = urllib.request.Request('https://openrouter.ai/api/v1/key', headers={'Authorization': 'Bearer ' + key})
with urllib.request.urlopen(request, timeout=30) as reply:
    data = json.loads(reply.read().decode()).get('data') or {}
usage, limit, left = data.get('usage'), data.get('limit'), data.get('limit_remaining')
print(f'key: used ${usage:.2f}' + (f' of ${limit:.2f}; left ${left:.2f}' if limit is not None else '; no limit set'))
if len(sys.argv) > 1 and left is not None and left < float(sys.argv[1]):
    print(f'not enough left for a wave of ${float(sys.argv[1]):.2f}')
    sys.exit(1)
