"""Reproduce the v88 factual-closure trial in under 900,000 bytes.

Run under CPython 3.12.15 with -IB from the directory containing forks/.
Optional input is an alternate location of the exact archived v87.
"""
import json,lzma,runpy,sys,tempfile
from pathlib import Path
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
folder=Path(__file__).parent
m=runpy.run_path(str(folder/'renewal-Codex.py'))
source=(Path(sys.argv[1])if len(sys.argv)>1 else m['ROOT']/'agent_v87.py').read_bytes()
assert (len(source),m['sha'](source))==m['h']['PINS']['v87']
patch=m['patch']
s=m['trial'](source.decode(),'shipping-only')
question=r'when (will|would) (it|the order|my order) arrive\??'
assert s.count(question)==2
s=patch(s,"            dt=direct and topic and not(events or self.process)",
        "            aq=r'"+question+"'\n            dt=direct and topic and not(events or self.process)")
s=patch(s,'            last=dt and getattr(', '            rt=dt and getattr(')
s=patch(s,"if last and full(delivery,instruction)","if rt and (full(delivery,instruction)or full(aq,instruction))")
s=patch(s,"and active or last)and full(cancel_expr","and active or rt)and full(cancel_expr")
s=patch(s,"please wait|"+question+"|i will","please wait|'+aq+r'|i will")
s=patch(s,"full(r'"+question+"|please wait',instruction)","full(aq+r'|please wait',instruction)")
assert (len(s.encode()),m['sha'](s.encode()))==(899996,'b1b1fd40332a6f1ffe207525b7b8be6dfa00685e779f28f403d14b90cec2aa13')
blob=(folder/'renewal-Codex.json.xz').read_bytes()
assert m['sha'](blob)=='f9280bb0c6be0a58d7a6f7887071be6f2c5b2ed6cba53aab7ac040830a842040'
doc=json.loads(lzma.decompress(blob))
with tempfile.TemporaryDirectory()as tmp:
    loc=Path(tmp)/'trial.py'
    loc.write_bytes(s.encode())
    pair=m['h']['FIX']['load'](str(loc))
    assert len(doc['contracts'])==232
    for key,c in doc['contracts'].items():
        row=m['h']['visit'](pair,c)
        assert m['pack'](row)==m['pack'](doc['rows']['factual'][key]),key
print('899996 bytes, all 232 factual trial records reproduced')
