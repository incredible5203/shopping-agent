"""Assemble the review ledger from independent offline runs without editing any build."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify7 as v
from verify7 import o,p

def pack():
    rows=[]
    for arm in v.ARMS:
        data=v.decoded((o.HERE/('part-'+arm+'.csv')).read_text())
        assert all(r['arm']==arm for r in data)
        rows.extend(data)
    stores=o.read(sys.argv[1])
    raw=p.csv_text(rows)
    files=v.evidence(rows,stores)
    for k,data in files.items():(o.HERE/k).write_text(data)
    for name,text in (('panel.csv.xz',raw),('stores.json.xz',o.encode(stores))):
        (o.HERE/name).write_bytes(v.packed(text))
        assert v.load(name)==text

if __name__=='__main__':
    assert __debug__
    pack()
