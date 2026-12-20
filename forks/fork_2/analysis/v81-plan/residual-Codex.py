"""Classify every remaining failed visit by the supplied narrative, independently of internal cause."""
from pathlib import Path
from collections import Counter
import sys,json,lzma
J=Path(__file__).parent
families={
 'Product conversation':('awards/same fact','book/unknown','camp/changed','continuity/other product','gift/fact','gift/two word witness',
            'lighting/product','music/finish','pottery/attribute','pottery/plain fact','slack/prefer','wood/multiword'),
 'Price and waiver':('bills/compound low','bills/quote waiver','book/laterlow','book/thenlow','gift/price rule',
            'music/compound low','pottery/only a warning','wood/capped'),
 'Failed or third-party delivery':('awards/delivery failed','camp/seller first','counter/failed first','lighting/before','music/fail before','music/seller before'),
 'Unrecognized fee question or envelope':('awards/unknown','lighting/unknown','packs/uncertain'),
 'Reported approval':('bills/other contact','gift/other subject','pottery/speaker'),
 'Personal payment':('book/only','wood/hold'),
 'Hidden price change':('bills/late fee','cart/approved stale','packs/hidden','receipts/hidden'),
 'Missed restart':('book/actualstart','book/restart','camp/full restart','camp/restarted','gift/direct restart','gift/restart',
            'gift/spoken restart','wood/reopen'),
 'Missed compound grant':('wood/printed','gift/separate'),
 'Repeated refused edit':('packs/partial',)}
def report(file):
    rows=json.loads(lzma.decompress(file.read_bytes()))
    by_case={k:n for n,keys in families.items()for k in keys}
    assert len(by_case)==sum(map(len,families.values()))
    counts={n:Counter()for n in families}
    clean=Counter()
    for name,panel in rows.items():
        if name in ('language','studio','wide'):continue
        for key,old in panel['v80'].items():
            new=panel['bsqwch'].get(key,old)
            if not old['errors']:
                assert not new['errors']
                continue
            if not new['errors']:
                clean[old['errors'][0]]+=1
                continue
            assert old['errors']==new['errors']
            label=name+'/'+key.split('/')[int(name in ('book','wood'))]
            group=by_case[label]
            error='missed order'if group.startswith('Missed')else 'repeated rejected write'if group.startswith('Repeated')else 'unauthorized payment'
            assert error in old['errors']
            counts[group][label]+=1
    assert {k for a in counts.values()for k in a}==set(by_case)
    assert sum(c.total()for c in counts.values())==752 and clean.total()==304
    return dict(corrected=dict(clean),remaining={k:dict(total=v.total(),cases=dict(v))for k,v in counts.items()})
if __name__=='__main__':
    print(json.dumps(report(Path(sys.argv[1])if len(sys.argv)>1 else J/'outcomes-Codex.json.xz'),indent=1,sort_keys=True))
