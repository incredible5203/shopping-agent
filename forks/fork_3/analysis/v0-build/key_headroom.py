"""What a paid wave can still spend on a given key file: the key's own limit and the account's credit, from the
provider. The key is read by path and never printed. It is the same reading as Wesley's
notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/key_headroom.py, with the key file as an argument.

usage: python3 -I -B key_headroom.py KEY_FILE [NEEDED_USD]   (exit status 1 when less than NEEDED_USD + 3 is left)
"""
import json
import sys
import urllib.request

sys.dont_write_bytecode = True
key = open(sys.argv[1]).read().strip()


def get(path):
    request = urllib.request.Request('https://openrouter.ai' + path, headers={'Authorization': 'Bearer ' + key})
    with urllib.request.urlopen(request, timeout=30) as reply:
        return json.loads(reply.read().decode()).get('data') or {}


try:
    k = get('/api/v1/key')
except Exception:
    k = {}
try:
    c = get('/api/v1/credits')
except Exception:
    c = {}
left_key = k.get('limit_remaining')
left_account = (c.get('total_credits') or 0) - (c.get('total_usage') or 0) if c else None
print((f"key: used ${k.get('usage') or 0:.2f}" + (f" of ${k.get('limit'):.2f}; left ${left_key:.2f}" if k.get('limit') is not None else '; no limit set')) if k else 'key: its own usage is not readable with this key (a management key may not read it)')
print(f"account: used ${c.get('total_usage') or 0:.2f} of ${c.get('total_credits') or 0:.2f} of credit; left ${left_account:.2f}" if c else 'account: credit not readable with this key')
left = min(x for x in (left_key, left_account) if x is not None) if any(x is not None for x in (left_key, left_account)) else None
print(f'a wave can use ${left:.2f}' if left is not None else 'a wave: no bound readable')
if len(sys.argv) > 2 and left is not None and left < float(sys.argv[2]) + 3:
    print(f'not enough for a wave of ${float(sys.argv[2]):.2f}')
    sys.exit(1)
