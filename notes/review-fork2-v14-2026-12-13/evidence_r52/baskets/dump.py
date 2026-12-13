"""Dump one episode body (tool calls, args, observation prefix). Usage: dump.py RAW EID [width]"""
import json, gzip, sys
raw, eid = sys.argv[1], sys.argv[2]
w = int(sys.argv[3]) if len(sys.argv) > 3 else 400
b = json.load(gzip.open(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz'))['body']
print({k: v for k, v in b.items() if not isinstance(v, (list, dict))})
for st in b['interaction']:
    for c in st.get('calls') or []:
        print(st['step_index'], c.get('tool_name'), json.dumps(c.get('args'))[:w])
        print('     OBS', json.dumps(c.get('observation'))[:w])
    if st.get('shopper_message'):
        print('     SHOPPER', st['shopper_message'][:w])
