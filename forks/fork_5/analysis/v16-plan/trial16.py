"""Counterfactual source edits. No deployable file is written."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core16 import *
SCOPE=r'''        if len(self.items) == 1 and self.items[0].told and self.items[0].shelf and self.rows:
            label = self.items[0].shelf.strip().casefold()
            stated = re.findall(r'\b(?:category|shelf|aisle|department) "([^"\n]+)"',self.request,re.I)
            if label and len(stated) == 1 and stated[0].strip().casefold() == label:
                keys = {k for row in self.rows.values() for k in row if _words(k) in FIELD_OWNERS}
                if len(keys) == 1:
                    key = next(iter(keys))
                    if (all(isinstance(r.get(key),str) and r[key].strip() for r in self.rows.values())
                            and any(r[key].strip().casefold() == label for r in self.rows.values())):
                        return key
'''
HEARING=r'''        parts = _items(heard.get('needs'))
        if (len(sent) == len(parts) == len(self.items) == 1 and sent[0][0] == 1
                and not any(heard.get(k) for k in ('drop','free','crowded'))):
            entry = parts[0]
            if (isinstance(entry,dict) and type(entry.get('item')) is int and entry['item'] == 1
                    and entry.get('points') in (False,None)):
                key,sep,value = str(entry.get('need') or '').partition(':')
                key,value = key.strip(),value.strip()
                reply = replies[0].strip().rstrip('.!')
                if (sep and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',key)
                        and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23}',value)
                        and re.search(r'\b'+re.escape(key)+r'\b',sent[0][1],re.I)
                        and re.fullmatch(r'(?:no|avoid) '+re.escape(value),reply,re.I)):
                    observed = {v.strip().casefold() for row in self.full.values()
                                for k,v in (_fact_block(row) or {}).items()
                                if _words(k) == _words(key) and isinstance(v,str)}
                    if value.casefold() in observed and reply.casefold() not in observed:
                        entry['need'] = key + ': ' + reply.lower()
'''
OFFER=r'''            if not matched[0].musts and matched[0].told:
                conflict = False
                for requirement in matched[0].told:
                    field,sep,asked = str(requirement).partition(':')
                    if not sep or not re.fullmatch(r'[A-Za-z]+',asked.strip()):
                        continue
                    for k,v in row.items():
                        if (_words(k) == _words(field) and isinstance(v,str) and re.fullmatch(r'[A-Za-z]+',v)
                                and v.casefold() != asked.strip().casefold()):
                            conflict = True
                if conflict:
                    continue
'''
def variant(arm):
    code=SOURCE.decode()
    def swap(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    if 'R' in arm:
        m='score = (-listed, len(values), -present[key], -mean)'
        swap(m,'score = (_words(key) not in FIELD_OWNERS, -listed, len(values), -present[key], -mean)')
    if 'C' in arm:
        m="        memo = self.key_memo.get('category')"
        swap(m,SCOPE+m)
    if 'L' in arm:
        m='    def named_ids(self, number: int) -> list[str]:\n'
        swap(m,m+SCOPE.replace('return key','return [i for i in self.seen_order if self.rows[i][key].strip().casefold() == label]'))
    if 'N' in arm:
        m="        replies = [str(answer) for _, _, answer in sent]\n        for entry in _items(heard.get('needs')):"
        swap(m,m.split('        for entry')[0]+HEARING+"        for entry in _items(heard.get('needs')):")
    if 'S' in arm:
        m='            options.append((cost, other))'
        swap(m,OFFER+m)
    assert len(code.encode())<900000
    return code

def comparison(arm):
    c=base.plan.compare10
    with patch.object(c.t,'trial',variant),patch.object(c,'FINAL',arm),patch.object(
        c.o,'pin',pin),patch.object(c.o,'SOURCE',SOURCE),patch.object(c.o,'SHA',SHA),patch.object(
        c.o,'read',lambda _:read('../v15/audit.json')):
        return c.compare()
def collect(name,arm):
    if name=='compare':return comparison(arm)
    return normalize(buildtests.run(name,variant(arm)))
if __name__=='__main__':
    assert __debug__
    pin()
    for arg in sys.argv[1:]:
        name,arm=arg.split('/')
        write(arm+'-'+name+'.json.xz',collect(name,arm))
        print(name,arm,'done',flush=True)
