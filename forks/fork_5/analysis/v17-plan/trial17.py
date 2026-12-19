"""Disposable source interventions. The sole source is the frozen v16 file."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core17 import *
import cases17

TRANSPORT=r'''                if (field and isinstance(answer,dict) and len(answer) == 1
                        and next(iter(answer)) in ('value','answer','reply')):
                    token = next(iter(answer.values()))
                    if (isinstance(token,str) and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23}[.!]?',token.strip())
                            and token.strip().rstrip('.!').casefold() not in {
                                'yes','no','ok','okay','any','none','unknown','unavailable','cancel','cancelled',
                                'success','failed','error','invalid','denied','decline','refused','false','true','stop'}
                            and re.search(r'\b'+re.escape(field)+r'\b',text,re.I)
                            and any(_words(k) == _words(field) and isinstance(v,str) for row in self.full.values()
                                    for k,v in (_fact_block(row) or {}).items())):
                        raw = token
'''
BROAD=r'''                if (sep and re.fullmatch(r'[A-Za-z-]+ [A-Za-z-]+',reply) and value.lower() in reply.lower().split()):
                    entry['need'] = key + ': ' + reply.lower()
'''
MODIFIER=r'''                if (self.first_choice and self.msg_used == 1 and self.first_choice == (sent[0][1],reply.casefold())
                        and sep and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',key)
                        and re.search(r'\b'+re.escape(key)+r'\b',sent[0][1],re.I)
                        and re.fullmatch(r'[A-Za-z][A-Za-z-]{1,23} [A-Za-z][A-Za-z-]{1,23}',reply)
                        and value.casefold() in reply.casefold().split()
                        and not set(reply.casefold().split()) & (STATED_LOOSE | {
                            'no','not','never','avoid','and','or','except','without','exclude','prefer','please','only',
                            'exactly','sure','fine','okay','yes','thanks','maybe','ideally','just','either','rather','usually'})
                        and not re.search(POINTING+'|'+NEGATED+'|'+LIMIT,reply,re.I)
                        and any(_words(k) == _words(key) and isinstance(v,str) for row in self.full.values()
                                for k,v in (_fact_block(row) or {}).items())):
                    entry['need'] = key + ': ' + reply.lower()
'''
NEGATIVE=r'''            if re.fullmatch(r'no [a-z]+',value.strip(),re.I):
                if any(_words(k) == _words(prop) and isinstance(v,str)
                       and v.strip().casefold() != value.split()[-1].casefold() for k,v in block.items()):
                    continue
'''
POSITIVE=r'''            if (self.first_choice and number == 1 and len(self.items) == self.msg_used == 1 and not item.musts
                    and not item.dropped and item.told == [need] and need not in self.ref_values):
                question, raw = self.first_choice
                correction = re.fullmatch(r'no ([a-z][a-z-]+), only ([a-z][a-z-]+)',raw)
                if (correction and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                        and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)
                        and value.strip().casefold() in (raw,correction[2])):
                    chosen = correction[2]
                    options = [v for k,v in block.items() if _words(k) == _words(prop)]
                    if (correction[1] == chosen or len(options) != 1 or not isinstance(options[0],str)
                            or options[0].strip().casefold() != chosen):
                        return False
                    continue
'''
LITERAL=r'''            if (self.first_choice and number == 1 and len(self.items) == self.msg_used == 1 and not item.musts
                    and not item.dropped and item.told == [need] and need not in self.ref_values):
                question, raw = self.first_choice
                literal = value.strip().casefold()
                if (raw in (literal,'only '+literal) and re.fullmatch(r'[a-z][a-z-]+ [a-z][a-z-]+',literal)
                        and not set(literal.split()) & (STATED_LOOSE | barred | {'and','or','except','without','exclude'})
                        and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                        and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)):
                    options = [v for k,v in block.items() if _words(k) == _words(prop)]
                    if len(options) != 1 or not isinstance(options[0],str) or options[0].strip().casefold() != literal:
                        return False
'''
SIGNED=r'''            correction = re.fullmatch(r'no ([a-z][a-z-]+), only ([a-z][a-z-]+)',raw)
            if (correction and correction[1] != correction[2] and self.items[0].told[0] not in self.ref_values
                    and value.strip().casefold() in (raw,correction[2],'no '+correction[1])):
                raw = value = correction[2]
'''
NUMBER=r'''            if (self.first_choice and number == 1 and len(self.items) == self.msg_used == 1 and not item.musts
                    and not item.dropped and item.told == [need] and need not in self.ref_values and cap is None):
                question, raw = self.first_choice
                if (re.fullmatch(r'(?:[a-z][a-z-]+ [0-9]{1,6}|[0-9]{1,6} [a-z][a-z-]+)',raw)
                        and value.strip().casefold() in raw.split() and value.strip().isalpha()
                        and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,35}',prop.strip())
                        and re.search(r'\b'+re.escape(prop.strip())+r'\b',question,re.I)
                        and not re.search(POINTING+'|'+NEGATED+'|'+LIMIT,raw,re.I)):
                    options = [v for k,v in block.items() if _words(k) == _words(prop)]
                    if len(options) != 1 or not isinstance(options[0],str) or options[0].strip().casefold() != raw:
                        return False
'''
RESTRICTED=TRANSPORT.replace('if (field and',r"if (field and not re.search(r'\b(?:and|or)\b|,',text,re.I) and")
ASSERTED=POSITIVE.replace("and value.strip().casefold() in (raw,correction[2])):",'''):
                    if (value.strip().casefold() not in (raw,correction[2],'no '+correction[1])
                            or set(correction.groups()) & (STATED_LOOSE | {'unknown','unavailable','none','any','either','no','not','yes','only','other','avoid'})):
                        return False''').replace("question,re.I)\n                        ):","question,re.I)):")
FAULT=r'''                if (field and isinstance(answer,dict)
                        and (answer.get('error') or len(answer) == 1 and next(iter(answer)) in ('status','reason')
                             or str(answer.get('status') or '').strip().casefold() in
                                 {'unavailable','denied','error','invalid','failed','refused','cancelled'})):
                    self.failed_choice = True
'''
UNCERTAIN=r'''                if (field and (self.first_choice is None or re.search(r'\b(?:and|or)\b|,',text,re.I)
                        or not re.search(r'\b'+re.escape(field)+r'\b',text,re.I))):
                    self.failed_choice = True
'''
DENY=r'''        if (self.failed_choice and len(self.items) == self.msg_used == 1 and number == 1
                and item.told and not item.musts and not item.dropped):
            return False
'''
def variant(arm):
    code=SOURCE.decode()
    def swap(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    if 'U' in arm:swap('len(answer) == 1 and not _failed(answer) else answer','len(answer) == 1 else answer')
    if 'H' in arm or 'J' in arm:
        swap('        for number, _, text in questions:', '        for number, field, text in questions:')
        m='                if isinstance(raw,str) and len(raw) <= 80:'
        swap(m,(RESTRICTED if 'J' in arm else TRANSPORT)+m)
    if 'A' in arm or 'K' in arm:
        m=r"                reply = re.sub(r'[.!]$', '', replies[0].strip())"+'\n'
        swap(m,m+(BROAD if 'A' in arm else MODIFIER))
    if 'B' in arm or 'C' in arm or 'D' in arm:
        m="            barred = {'not', 'no', 'avoid', 'least', 'most', 'under', 'over', 'unlike',"
        swap(m,(NEGATIVE if 'B' in arm else ASSERTED if 'D' in arm else POSITIVE)+m)
    if 'D' in arm:
        m="            label = self.items[0].shelf.strip().casefold()"
        swap(m,SIGNED+m)
    if 'N' in arm:
        m='            if split(value) & barred:'
        swap(m,NUMBER+m)
    if 'X' in arm:
        m='            if split(value) & barred:'
        swap(m,LITERAL+m)
    if 'F' in arm or 'R' in arm:
        assert 'J' in arm
        m='        self.first_choice = None\n'
        swap(m,m+'        self.failed_choice = False\n')
        m="                    self.first_choice = (text, re.sub(r'[.!]$', '', raw.strip()).casefold())\n"
        swap(m,m+(FAULT if 'F' in arm else UNCERTAIN))
        m="        if item.told and item.shelf and re.search("
        swap(m,DENY+m)
    assert len(code.encode())<900000
    return code

def comparison(arm):
    c=base.plan.compare10
    with patch.object(c.t,'trial',variant),patch.object(c,'FINAL',arm),patch.object(
        c.o,'pin',pin),patch.object(c.o,'SOURCE',SOURCE),patch.object(c.o,'SHA',SHA),patch.object(
        c.o,'read',lambda _:read('../v16/audit.json')):
        return c.compare()
def collect(name,arm):
    if name=='compare':return comparison(arm)
    code=variant(arm)
    if name=='new':return cases17.run(code)
    if name=='contract':
        import contract17
        return contract17.run(code)
    if name=='isolate':
        import isolate17
        return isolate17.run(code)
    if name=='bounds':
        import bounds17
        return bounds17.run(code)
    if name=='fresh':return hold16.run(code)
    return normalize(lab.run(name,code))
def trial(arms):
    data={}
    for arm in arms:
        cases=collect('new',arm)
        data[arm]=cases
        for g,rows in cases.items():
            print(arm,g,Counter((r['finish'],r['correct']) for r in rows.values()),flush=True)
    return data
if __name__=='__main__':
    assert __debug__
    pin()
    if sys.argv[1]=='trial':write('trial.json.xz',trial(sys.argv[2:]))
    else:
        for arg in sys.argv[1:]:
            name,arm=arg.split('/')
            write(arm+'-'+name+'.json.xz',collect(name,arm))
            print(name,arm,'done',flush=True)
