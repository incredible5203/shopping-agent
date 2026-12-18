"""Disposable interventions on the submitted source. No artifact is generated."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core15 import *
MONEY=r'\b[a-z]{3}\s*\d+\b|\d+\s*[a-z]{3}\b|'
TEXT="            elif label in ('name','title','description','about text','brand'):\n"
PROBE=r"""                if label in ('description','about text') and isinstance(value,str):
                    match = re.match(r'(?:HEAD) ([A-Z]{3}[0-9]{4,8}(?:, [A-Z]{3}[0-9]{4,8}){0,7})\.(?: |$)',value)
                    if match and not re.search(r'(?i)\b(?:cost|price|total|balance|due|cash|handling|transport|freight|pay|per|monthly|annually|charges|add|additional|excluded|required|service|billing|bill|collect|onward|rate|vat|tariff|duties|duty|paid|purchase|amount|owed|instalments?)\b|[$£€¥₹+]',value):
                        codes = match[1].split(', ')
                        if all(x[:3] not in {unit.upper().split()[0],'EUR','GBP','USD','CAD','AUD','JPY','NZD','CHF','CNY'} for x in codes) and len({x[:3] for x in codes}) == 1:
                            value = value[match.end():]
"""
def variant(arm):
    code=SOURCE.decode()
    def swap(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    if 'W' in arm:
        swap(MONEY,'')
    heads=[]
    if 'M' in arm:heads.append(r'Model(?: number)?:|Model ref\.')
    if 'K' in arm:heads.append('Compatible with:|Fits:')
    if heads:swap(TEXT,TEXT+PROBE.replace('HEAD','|'.join(heads)))
    if 'C' in arm:
        signature="    def call_mark(self, name: str, args: dict[str, Any]) -> str:\n"
        swap(signature,signature+"""        if name == self.roles.get('search'):
            return name + _dump(dict(sorted(args.items())))
""")
    if 'D' in arm:
        marker="        numbered = (self.page_steps.get(name) or (None, '', 1, 1))[3] == 1"
        swap(marker,"""        if name == self.roles.get('search'):
            required = (self.schemas.get(name) or {}).get('required') or []
            for key, value in sorted(args.items()):
                spec = props.get(key)
                if (type(value) is int and key not in required and isinstance(spec, dict)
                        and type(spec.get('default')) is int and value == spec['default']):
                    continue
                kept[key] = value
            return name + _dump(kept)
"""+marker)
    if 'T' in arm:
        start=code.index('                at = self.read_at[self.call_mark(name, later)][1]')
        stop=code.index("        return ''\n\n    @_soft('')",start)
        swap(code[start:stop],"""                if self.left() <= self.tail() + self.limits.last_page_keep or self.rushed():
                    return 'No step used. Similar initial results, later page unverified. Keep time for the ending.'
""")
    if 'F' in arm:
        swap('        return left[:max(1, width - len(old))] + old','        return (left + old)[:width]')
    signature='    def store_form(self, need: str) -> str:\n'
    if 'A' in arm:
        swap(signature,signature+'        return need\n')
    if 'N' in arm:
        swap(signature,signature+r"""        if re.search(r'\b(?:no|avoid|without|exclude|neither|nor|free)\b',need,re.I):
            return need
""")
    if 'J' in arm:
        swap(signature,signature+r"""        part = need.partition(':')[2]
        if ',' not in part or re.search(r'\b(?:avoid|without|neither|nor|exclude|or|and)\b|^\s*no\b',part,re.I):
            return self.checked_form(need)
        return self.catalog_form(need)

    def checked_form(self, need):
        kept = self.catalog_form(need)
        literal = re.escape(kept.partition(':')[2].strip())
        if re.fullmatch(r'(?:(?:please|exactly|only) ' + literal + r'|' + literal
                        + r'(?: please| only| exactly))',need.partition(':')[2].strip(),re.I):
            return kept
        return need

    def catalog_form(self, need):
""")
    if 'I' in arm:
        marker="    def states_needs(self, ident: str, number: int, anykey: bool = False) -> bool:\n"
        swap(marker,marker+r"""        item = self.items[number-1]
        if item.told and item.shelf and re.search(r'\b(?:category|shelf|aisle|department) "'
                + re.escape(item.shelf) + r'"', self.request, re.I):
            for record in (self.rows.get(ident) or {},self.full.get(ident) or {}):
                for label,value in record.items():
                    if _words(label) in FIELD_OWNERS and (not isinstance(value,str)
                            or value.strip().casefold() != item.shelf.strip().casefold()):
                        return False
""")
    if 'S' in arm or 'B' in arm:
        marker="        self.trace.append({'kind': 'store_form', 'heard': need, 'kept': kept})"
        swap(marker,r"""        literal = re.escape(kept)
        if not re.fullmatch(r'(?:(?:please|exactly|only) ' + literal + r'|' + literal
                            + r'(?:,? please| only| exactly|, nothing else))', value.strip(), re.I):
            return need
        if not any(_spelled(prop) == _spelled(key) and isinstance(have, str)
                   and have.strip().casefold() == kept.casefold()
                   for record in self.full.values() for key, have in (_fact_block(record) or {}).items()):
            return need
"""+marker)
        if 'B' in arm:
            swap('(?:please|exactly|only) ', '(?:please|exactly|only|(?:settled|decided|final|fixed|closed), with) ')
            swap('(?:,? please| only| exactly|, nothing else)', '(?:,? please| only| exactly|, nothing else|, no (?:substitutes|alternatives))')
    assert len(code.encode())<900000
    return code

PILOT=['v14','W','M','K','MK','C','T','CT','CTMK']
def pilot():
    with patch.object(price14,'variant',variant):
        return price14.run({'price':PILOT},workers=4)
def comparison(arm):
    c=base.plan.compare10
    with patch.object(c.t,'trial',variant),patch.object(c,'FINAL',arm),patch.object(
        c.o,'pin',pin),patch.object(c.o,'SOURCE',SOURCE),patch.object(c.o,'SHA',SHA),patch.object(
        c.o,'read',lambda _:read('../v14/audit.json')):
        return c.compare()
def collect(name,arm):
    if name=='pilot':return pilot()
    if name=='compare':return comparison(arm)
    if name=='controls':return challenge.group(variant(arm))
    return tests.run(name,variant(arm))
if __name__=='__main__':
    assert __debug__
    pin()
    for arg in sys.argv[1:]:
        name,_,arm=arg.partition('/')
        data=collect(name,arm)
        write((arm+'-' if arm else '')+name+'.json.xz',data)
        print(name,arm,'done',flush=True)
