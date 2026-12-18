"""Require independent shopper and listing evidence for a new selection."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import hard16,refine16
from refine16 import *
BIND=r'''            if self.msg_used == 1 and number == 1 and len(self.items) == 1:
                raw = next(iter(answer.values())) if isinstance(answer,dict) and len(answer) == 1 and not _failed(answer) else answer
                if isinstance(raw,str) and len(raw) <= 80:
                    self.first_choice = (text, re.sub(r'[.!]$', '', raw.strip()).casefold())
'''
SELECT=r'''        ids = self.named_ids(number)
        if (not ids and number == 1 and len(self.items) == self.msg_used == 1 and self.first_choice
                and self.items[0].shelf and not self.items[0].musts and not self.items[0].dropped
                and len(self.items[0].told) == 1 and self.rows):
            question, raw = self.first_choice
            prop,sep,value = self.items[0].told[0].partition(':')
            label = self.items[0].shelf.strip().casefold()
            stated = re.findall(r'\b(?:category|shelf|aisle|department) "([^"\n]+)"',self.request,re.I)
            keys = {k for row in self.rows.values() for k in row if _words(k) in FIELD_OWNERS}
            if (sep and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                    and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)
                    and raw == value.strip().casefold() and re.fullmatch(r'[a-z][a-z-]+(?: [a-z][a-z-]+)?',raw)
                    and not set(raw.split()) & {'and','or','no','not','never','avoid','any','either','except','without','exclude','prefer'}
                    and len(keys) == 1 and label and len(stated) == 1 and stated[0].strip().casefold() == label):
                key = next(iter(keys))
                if all(isinstance(r.get(key),str) and r[key].strip() for r in self.rows.values()):
                    for i in self.seen_order:
                        if i not in self.full or self.rows[i][key].strip().casefold() != label:
                            continue
                        values = [v for k,v in (_fact_block(self.full[i]) or {}).items() if _words(k) == _words(prop)]
                        if len(values) == 1 and isinstance(values[0],str) and values[0].strip().casefold() == raw:
                            ids.append(i)
'''
def variant(arm):
    code=refine16.variant(arm)
    def swap(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    if 'P' in arm:
        m='        self.heard_once = False\n'
        swap(m,m+'        self.first_choice = None\n')
        m='            words = self.spoken(answer)\n            sent.append((number, text, words))'
        swap(m,BIND+m)
        m='        fits = [i for i in self.named_ids(number) if i in self.full and i not in taken and self.buyable(i) and (self.price_of(i) is not None) and self.states_needs(i, number)]'
        swap(m,SELECT+m.replace('self.named_ids(number)','ids'))
    assert len(code.encode())<900000
    return code

def collect(name,arm):
    with patch.object(trial16,'variant',variant):
        return trial16.collect(name,arm)

def review(name,arms):
    with patch.object(study16,'variant',variant),patch.object(edges16,'variant',variant),patch.object(hard16,'variant',variant):
        if name=='hard':return hard16.run(arms)
        if name=='edges':return edges16.run(arms)
        return study16.run(name,arms)
if __name__=='__main__':
    assert __debug__
    pin()
    if sys.argv[1] in ('edges','panel','shapes','contexts','hard'):
        write('closed-'+sys.argv[1]+'.json.xz',review(sys.argv[1],sys.argv[2:]))
    else:
        for arg in sys.argv[1:]:
            name,arm=arg.split('/')
            write(arm+'-'+name+'.json.xz',collect(name,arm))
            print(name,arm,'done',flush=True)
