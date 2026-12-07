import sys, json, collections
sys.path.insert(0, '.')
import hs_common as H
inv = int(sys.argv[1]); only = sys.argv[2] if len(sys.argv) > 2 else None
rec = H.records()[inv]
A, B = H.episodes('control', inv), H.episodes('current', inv)
req = {e['index']: e for e in rec['comparison']['episodes'] if e.get('adjudication_required')}
def o(e):
    w = e.get('world') or {}
    if w.get('outcome') is not None:
        s = w['outcome']
    elif w.get('orders'):
        s = 'BUY ' + ';'.join(','.join(f"{l['id']}x{l['how_many']}" for l in od['lines']) + f"@{od.get('charged')}" for od in w['orders'])
    elif w.get('declines'):
        s = 'DECLINE'
    elif e.get('terminal_calls'):
        s = 'TC ' + json.dumps(e['terminal_calls'])[:120]
    else:
        s = '-'
    return f"{s[:40]:40} st={e.get('env_steps')} inf={e.get('inference_calls')} m={len((w.get('messages') or []))}"
for i in range(max(len(A), len(B))):
    a = A[i] if i < len(A) else None; b = B[i] if i < len(B) else None
    tag = (a or b)['candidate']['identity'].split('.')[-2][:6] + '.' + (a or b)['candidate']['identity'].split('.')[-1]
    cat = req[i]['category'][:12] if i in req else '='
    if only and cat == '=':
        continue
    print(f"{i:4} {tag:12} {cat:12} | {o(a) if a else None} | {o(b) if b else None}")
