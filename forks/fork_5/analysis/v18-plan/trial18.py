"""In-memory experiments anchored to the frozen v17 release."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core18 import *
import probes18,owners18

BROAD=r'''                if field and (not re.search(r'\b'+re.escape(field)+r'\b',text,re.I) or re.search(r',|\b(?:or|and)\b',text,re.I)):
                    self.failed_choice = True
'''
SCOPE=r'''                if field and isinstance(answer,(dict,str)):
                    short = next(iter(answer.values())) if isinstance(answer,dict) and len(answer) == 1 else answer
                    if isinstance(short,str) and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23}[.!]?',short.strip()):
                        another = any(_words(k) != _words(field) and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',str(k))
                                      and re.search(r'\b'+re.escape(field)+r'(?:,\s*|\s+(?:and|or)\s+)'+re.escape(k)+r'\b',text,re.I)
                                      for row in self.full.values() for k in (_fact_block(row) or {}))
                        if another or not re.search(r'\b'+re.escape(field)+r'\b',text,re.I):
                            self.failed_choice = True
'''
POLITE=r'''            if (value.strip().casefold() not in STATED_LOOSE and re.fullmatch(r'[a-z][a-z-]+',value.strip(),re.I)
                    and self.items[0].told[0] not in self.ref_values
                    and raw in ('please '+value.strip().casefold(),value.strip().casefold()+' please',
                                'exactly '+value.strip().casefold(),'only '+value.strip().casefold())):
                raw = value.strip().casefold()
'''
NUMBER=r'(?:[a-z][a-z-]+ [0-9]{1,6}(?:\.[0-9]{1,5})?|[0-9]{1,6}(?:\.[0-9]{1,5})? [a-z][a-z-]+)'
ORIGINAL=r'(?:[a-z][a-z-]+ [0-9]{1,6}|[0-9]{1,6} [a-z][a-z-]+)'
EXTEND=r'''            numbered = (re.fullmatch(r'NUMERIC',raw) and self.items[0].told[0] not in self.ref_values
                        and self.price_limit(self.items[0].told[0]) is None
                        and not re.search(POINTING+'|'+NEGATED+'|'+LIMIT,raw,re.I)
                        and not set(raw.split()) & STATED_LOOSE
                        and value.strip().casefold() in (*raw.split(),raw))
'''.replace('NUMERIC',NUMBER)
RULE=r'''    def late_match(self, ident, item):
        if item.musts or not item.told or not self.field_terms or len(self.items) != 1:
            return True
        scope = self.field_rows.get(ident,(None,{}))[0]
        if not scope or scope != item.shelf:
            return True
        for need in item.told:
            if need in item.dropped or need in self.ref_values:
                continue
            field,sep,term = str(need).partition(':')
            key,term = _words(field),term.strip().casefold()
            if (not sep or not key or not re.fullmatch(r'[a-z][a-z-]+(?: [a-z][a-z-]+)?',term)
                    or set(term.split()) & (STATED_LOOSE | {'or','and','either','any','only','without','except','prefer'})
                    or self.price_limit(need) is not None):
                continue
            def values(i):
                found = []
                for record in (self.rows.get(i) or {},self.full.get(i) or {}):
                    for layer in (record,_fact_block(record) or {}):
                        found.extend(v for k,v in layer.items() if _words(k) == key)
                return found
            seen = values(ident)
            if not seen and not any(owner == scope and values(i) for i,(owner,_) in self.field_rows.items()):
                continue
            if not seen or any(not isinstance(v,str) or not v.strip() for v in seen):
                return False
            actual = {v.strip().casefold() for v in seen}
            if len(actual) != 1:
                return False
            if term.startswith(('not ','no ','avoid ')):
                choice = next(iter(actual))
                if not re.fullmatch(r'[a-z][a-z-]+',choice) or choice in (term.split()[-1],'unknown','unavailable','none'):
                    return False
            elif actual != {term}:
                return False
        return True

'''
LITERAL=r'''                brief = re.fullmatch(r'(?:(?:please|only|exactly) ([a-z][a-z-]+)|([a-z][a-z-]+) please)',raw)
                if (brief and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                        and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)):
                    choice = brief[1] or brief[2]
                    if (choice in (STATED_LOOSE | {'cancel','stop','unknown','unavailable','none','refused','denied',
                                                     'failed','error','invalid','no','yes','okay','either','nothing'})
                            or value.strip().casefold() not in (raw,choice)):
                        return False
'''
def variant(arm):
    code=SOURCE.decode()
    def swap(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    if 'B' in arm or 'Q' in arm:
        m=r"                if (field and not re.search(r'\b(?:and|or)\b|,',text,re.I) and isinstance(answer,dict) and len(answer) == 1"
        swap(m,(BROAD if 'B' in arm else SCOPE)+
             '                if (field and not self.failed_choice and isinstance(answer,dict) and len(answer) == 1')
    if 'L' in arm:
        m=r"                correction = re.fullmatch(r'no ([a-z][a-z-]+), only ([a-z][a-z-]+)',raw)"
        swap(m,LITERAL+m)
    if 'P' in arm:
        m="            label = self.items[0].shelf.strip().casefold()"
        swap(m,POLITE+m)
    if 'N' in arm:
        swap(ORIGINAL,NUMBER)
        swap('and value.strip().casefold() in raw.split() and value.strip().isalpha()',
             'and not set(raw.split()) & (STATED_LOOSE | {\'no\',\'avoid\',\'and\',\'or\'})')
        m='                    options = [v for k,v in block.items() if _words(k) == _words(prop)]\n                    if len(options) != 1 or not isinstance(options[0],str) or options[0].strip().casefold() != raw:'
        swap(m,"                    if value.strip().casefold() not in (*raw.split(),raw):\n                        return False\n"+m)
    if 'E' in arm:
        m="            label = self.items[0].shelf.strip().casefold()"
        swap(m,EXTEND+m)
        m=r"and raw == value.strip().casefold() and re.fullmatch(r'[a-z][a-z-]+(?: [a-z][a-z-]+)?',raw)"
        swap(m,'and (numbered or '+m[4:]+')')
    if any(c in arm for c in 'SGT'):
        rule=RULE
        if 'M' in arm:
            rule=rule.replace('if item.musts or not item.told','if not item.told')
            m='        for need in item.told:'
            rule=rule.replace(m,'''        for initial in item.musts:
            key,sep,expected = str(initial).partition(':')
            if not sep or self.field_terms.get((scope,key.strip())) != expected.strip().casefold():
                return True
'''+m)
        if 'T' in arm:
            rule=rule.replace('            if not seen and not any(owner == scope and values(i) for i,(owner,_) in self.field_rows.items()):\n                continue\n','')
        m='    def field_issue(self, bag):'
        swap(m,rule+m)
    if 'S' in arm or 'T' in arm:
        m='            if not matched[0].musts and matched[0].told:'
        swap(m,'            if not self.late_match(other,matched[0]):\n                continue\n'+m)
    if 'G' in arm or 'T' in arm:
        m='        issue = self.field_issue(bag)\n'
        swap(m,"        if len(self.items) == 1 and any(not self.late_match(i,self.items[0]) for i in bag):\n            return 'unverified later condition'\n"+m)
    assert len(code.encode())<900000
    return code

def comparison(arm):
    c=base.plan.compare10
    with patch.object(c.t,'trial',variant),patch.object(c,'FINAL',arm),patch.object(
        c.o,'pin',pin),patch.object(c.o,'SOURCE',SOURCE),patch.object(c.o,'SHA',SHA),patch.object(
        c.o,'read',lambda _:read('../v17/audit.json')):
        return c.compare()
def collect(name,arm):
    code=variant(arm)
    if name=='compare':return comparison(arm)
    if name=='blind':
        import blind18
        return blind18.run(code)
    if name=='external':
        import extra18
        return extra18.run(code)
    if name=='inquiry':return probes18.run(code)
    if name=='owner':return owners18.run(code)
    if name=='independent':return hold17.run(code)
    with patch.object(trial17,'variant',lambda _:code):
        return normalize(trial17.collect(name,'JKDXNF'))
def run(name,arm):
    rows=collect(name,arm)
    write(arm+'-'+name+'.json.xz',rows)
    if name in ('inquiry','owner'):
        for group,g in rows.items():
            print(arm,group,Counter((bool(v['actual']),v['correct']) for v in g.values()),flush=True)
    else:print(arm,name,'done',flush=True)
if __name__=='__main__':
    assert __debug__
    pin()
    for arg in sys.argv[1:]:
        name,arm=arg.split('/')
        run(name,arm)
