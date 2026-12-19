"""A controlled method-level check for folded spellings shared between stores."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial35 import *

def inspect(arm):
    a=fresh(variant(arm))
    left='woven'
    right='specially treated for water resistance and outdoor use'
    literal=left+', '+right
    other=SimpleNamespace(category_key=lambda **_:None,seen_order=['second'],
        full={'second':{'details':{'weave':literal,'shape':'square'}}},
        item_words=lambda:[],label_wanted=lambda *_:False,twins=a.Loom.twins)
    other.table_of=lambda groups:a.Loom.table_of(other,groups)
    table=lambda:a.Loom.key_table(other)
    before=table()
    assert not any(row[1]=='weave' for row in before)
    a._fold_twins({'weave':left,'WEAVE':'unrelated','shape':'round'})
    assert table()==before
    observed=a._fold_twins({'weave':left,'WEAVE':right,'shape':'round'})
    assert observed['weave']==literal and a._FIRST_SPELLING[literal]==left
    after=table()
    assert any(row[1]=='weave' for row in after)
    assert other.full['second']['details']['weave']==literal
    return dict(before=before,after=after,prior=observed,unchanged_store=other.full,spellings=len(a._FIRST_SPELLING))

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    data={a:inspect(a) for a in ('v34','HSWGCDP')}
    assert data['v34']==data['HSWGCDP']
    check('carry.json',data,'--record' in sys.argv)
    print(data['v34'])
