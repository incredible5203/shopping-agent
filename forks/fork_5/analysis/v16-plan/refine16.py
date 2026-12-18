"""Narrower interventions after the first counterexamples."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trial16,study16,edges16
from trial16 import *

initial=trial16.variant
def variant(arm):
    code=initial(arm.replace('F','N').replace('G','L'))
    def swap(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    if 'G' in arm:
        old=SCOPE.replace('return key','return [i for i in self.seen_order if self.rows[i][key].strip().casefold() == label]')
        new=old.replace('if len(self.items) == 1 and self.items[0].told and self.items[0].shelf and self.rows:',
               '''if (not ids and number == 1 and len(self.items) == 1 and self.items[0].shelf and self.rows
                and any(t not in self.items[0].dropped for t in self.items[0].told)):''')
        call='        cat_key = self.category_key()\n        ids = self.item_ids(number)\n'
        swap(old+call,call+new)
    if 'F' in arm:
        swap("reply = replies[0].strip().rstrip('.!')",
             "reply = re.sub(r'[.!]$', '', replies[0].strip())")
        swap("and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23}',value)",
             """and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23}(?: [A-Za-z][A-Za-z-]{1,23})?',value)
                        and not set(value.casefold().split()) & {'preference','preferences','choice','matter','problem','thanks','thank','need','restriction','restrictions','requirements','requirement','limit','limits','difference','and','or','but','no','not','avoid'}""")
        swap('if value.casefold() in observed and reply.casefold() not in observed:',
             'if observed and reply.casefold() not in observed:')
    if 'A' in arm:
        m="        if re.fullmatch(r'(?:may|can|should) i proceed[?]?', query):"
        swap(m,r'''        quoted = re.fullmatch(r'(?:please )?approve this (?:cart|basket) for (?:a total of )?([1-9][0-9]{0,8}) ([a-z]{2} cents)[?]',query)
        if quoted:
            bag,prices,total,unit,issues = self.order_view()
            return bool(not issues and bag and bag == self.cart_lines and type(total) in (int,float)
                        and total == int(quoted[1]) and isinstance(unit,str) and unit.casefold() == quoted[2]
                        and self.quote_matches(text,True))
'''+m)
    assert len(code.encode())<900000
    return code

def collect(name,arm):
    with patch.object(trial16,'variant',variant):
        return trial16.collect(name,arm)
def review(name,arms):
    with patch.object(study16,'variant',variant),patch.object(edges16,'variant',variant):
        return edges16.run(arms) if name=='edges' else study16.run(name,arms)
if __name__=='__main__':
    assert __debug__
    pin()
    if sys.argv[1] in ('edges','panel','shapes','contexts'):
        write('refined-'+sys.argv[1]+'.json.xz',review(sys.argv[1],sys.argv[2:]))
    else:
        for arg in sys.argv[1:]:
            name,arm=arg.split('/')
            write(arm+'-'+name+'.json.xz',collect(name,arm))
            print(name,arm,'done',flush=True)
