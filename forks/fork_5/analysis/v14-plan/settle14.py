"""Last price-only experiment. Require a fully recognized offer shape."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import regress14 as earlier
from regress14 import *
import stores14,entered14,joint14,reasons14
CANDIDATE='PSQIDEG'
GUARD=r'''        if len(groups) != 1 or row.get(self.id_key) != ident:
            return False
        for key,value in row.items():
            label = _words(key)
            if label in FIELD_GROUPS:
                if not isinstance(value,dict) or any(
                        not isinstance(k,str) or isinstance(v,(dict,list)) or
                        set(_words(k).split()) & {'shipping','delivery','stock','fee','fees','postage','tax','charge',
                                                 'price','currency','discount','deposit','availability','reservation'}
                        for k,v in value.items()):
                    return False
            elif label in FIELD_OWNERS:
                if value != self.field_rows[ident][0]:
                    return False
            elif key == (self.stock_key or 'stock'):
                if value is not True and (type(value) is not int or value < qty):
                    return False
            elif label in ('name','title','description','about text','brand'):
                if value is not None and (not isinstance(value,str) or re.search(
                        r'[$£€]|\+\s*\d|\b[a-z]{3}\d+\b|\d+[a-z]{3}\b|\b(?:payment|charge|fees?|shipping|delivery|'
                        r'tax|surcharge|discount|deposit|except|refill|renewal|subscription|membership|postage)\b',value,re.I)):
                    return False
            elif key != self.id_key and label not in ('currency','price','unit price'):
                return False
        if sum(_words(k) in ('price','unit price') for k in row) != 1:
            return False
'''
def guarded(arm):
    code=variant(arm.replace('G',''))
    if 'G' in arm:
        line='        for prop, wanted in wants.items():'
        assert code.count(line)==1
        code=code.replace(line,GUARD+line)
    assert len(code.encode())<900000
    return code

def comparisons():
    with patch.object(earlier,'variant',guarded),patch.object(earlier,'FINAL',CANDIDATE):
        return earlier.run()

def stress():
    with patch.object(price14,'variant',guarded):
        return price14.run({k:[CANDIDATE] for k in (*price14.PILOT,'history')},workers=4)
def probes():
    with patch.object(entered14,'variant',guarded),patch.object(joint14,'variant',guarded):
        entered=entered14.run([CANDIDATE])
        joint=joint14.run([CANDIDATE,CANDIDATE+'AJ'])
    with patch.object(reasons14,'variant',guarded),patch.object(reasons14,'FINAL',CANDIDATE):
        inventory=reasons14.compare()
    return dict(entered=entered,joint=joint,inventory=inventory)
if __name__=='__main__':
    assert __debug__
    pin()
    key=sys.argv[1]
    result={'comparison':comparisons,'stress':stress,'probes':probes}[key]()
    write(key+'.json.xz',result)
