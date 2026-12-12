import json
A = ('v8', 'v12', 'v12+LN', 'v12+AN')
L = {a: json.load(open(f'out_{a}.json')) for a in A}
key = lambda r: (r['process'], r['items'], r['limit'], r['dialect'], r['single'], r['pattern'])
I = {a: {key(r): r for r in rows} for a, rows in L.items()}
for k in [('approval', 2, 4, 'pacing', 'nopref', 'p0'), ('approval', 3, 4, 'one', 'nopref', 'p0'), ('approval', 3, 4, 'pacing', 'nopref', 'p0'), ('approval', 3, 4, 'all', 'nopref', 'p0p1'), ('approval', 3, 5, 'pacing', 'nopref', 'p0')]:
    print(k)
    for a in A:
        r = I[a][k]
        print(f"   {a:7s} reserve {r['reserve']} held {r['held0']} free0 {r['free0']} interview {r['interview']} follow_left {r['follow_left']} late_item_pred {r['late_item_pred']} decision {r['decision']} late {r['late']} used_at_end {r['used_at_end']} msgs {r['msg_used']} gate_left {r['left_for_gate']}")
