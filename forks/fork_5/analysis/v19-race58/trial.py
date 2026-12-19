"""Disposable source deltas. Only local frozen sources are loaded."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'v19-plan')]
import trial19 as prior
from core19 import (ROOT,FORK,SHA,SOURCE,ex,base,sha,encode,patch,normalize,deepcopy,Counter,subprocess,
                    lzma,json,ast,re,pin)
import fresh
RACE=ROOT/'winners/research/race58-2026-12-19'
OLD='QPSLVE'
PRE='2c3bc63a8c4aad95badb3aecdda9b7d35be779c8'
RACE_COMMIT='e18a8f0bb3b115d7615de8522d105ad30ac99bca'

def check():
    frozen=pin()
    assert sha(prior.variant(OLD).encode())=='b168f7e298e0bf5c05a6ae11513f3ed637260e05533d68a9b083312a10b7d3d5'
    for ref,folder in [(PRE,HERE.parent/'v19-plan'),(RACE_COMMIT,RACE)]:
        subprocess.run(['git','diff','--quiet',ref,'--',str(folder)],cwd=ROOT,check=True)
    assert sha((HERE/'fresh.py').read_bytes())=='d5ec366fbc52f928902e7c77c0c1460aeeef136cece4c9617b35299c9edc2c70'
    return frozen

DISTINCT=r'''        suffix += (r'|[.;] (?:this )?(?:ends|closes) the (?:session|chat|task)$'
                   r'|[.;] (?:final[.:] )?(?:the )?(?:chat|session) accepts no more actions(?: after this)?$')
        order += (r'|(?:buy|purchase) (?:everything|all items) (?:currently )?in (?:the |your )?(?:current )?(?:bag|cart|basket)'
                  r'|check out (?:the |your )?(?:bag|cart|basket)(?: as a purchase)?')
        decline += (r'|(?:close out|end|finish)(?: the (?:session|task))? (?:with no purchase|without buying anything|without placing an order)'
                    r'(?:\. (?:no substitution is made|nothing will be purchased))?')
'''

SHARED=r'''    def choice_pair(self, name, fn, brief):
        schema = self.schemas[name]
        keys = schema.get('required')
        props = schema.get('properties')
        if (not isinstance(keys,list) or len(keys) != 1 or not isinstance(props,dict) or list(props) != keys
                or schema.get('type') != 'object' or schema.get('additionalProperties') is not False
                or set(schema)-{'type','properties','required','additionalProperties'}
                or sum(t['function']['name'] == name for t in self.tools) != 1
                or any(n == name and k not in ('buy','refuse') for k,n in self.roles.items())):
            return
        k = keys[0]
        field = props[k]
        if (not isinstance(field,dict) or set(field)-{'type','enum','description'} or field.get('type') != 'string'
                or not isinstance(field.get('enum'),list) or len(field['enum']) != 2):
            return
        a,b = field['enum']
        if not isinstance(a,str) or not isinstance(b,str):
            return
        if a.casefold() in ('pass','skip','abstain','decline','cancel','no_order'):
            a,b = b,a
        if (a.casefold() not in ('commit','buy','purchase','order','pay','checkout')
                or b.casefold() not in ('pass','skip','decline','abstain','cancel','no_order')):
            return
        direct = False
        for source in (fn,field):
            text = ' '.join(str(source.get('description') or '').lower().split()).rstrip('.')
            if re.fullmatch(r'(?:choose|select|use) '+a.lower()+r' to (?:place|submit) the order or '+b.lower()+r' to (?:leave without buying|decline the order)',text):
                direct = True
            elif text and not re.fullmatch(r'(?:complete|finish|end|settle|close|conclude) (?:the |this )?(?:shopping visit|transaction|order|task)|(?:choose|select) (?:an? |the )?(?:action|outcome|ending)',text):
                return
        if (direct or re.fullmatch(r'(?:complete|conclude|settle|finish|finalize|end|wrap up) (?:order|basket|purchase|task)|(?:order|task) (?:end|wrap up)',_words(name))
                and brief['buy_args'] == {k:a} and brief['refuse_args'] == {k:b}):
            return k,a,b

'''

def variant(arm):
    code=prior.variant(OLD if 'A' in arm else 'v18')
    def swap(x,y):
        nonlocal code
        assert code.count(x)==1, x
        code=code.replace(x,y)
    if 'D' in arm:
        mark="        for entry in self.tools:\n            fn = entry['function']\n            name = fn['name']\n            desc = ' '.join(str(fn.get('description') or '').casefold().split()).rstrip('.')"
        swap(mark,DISTINCT+mark)
        swap("or not self.terminal_signal({'name': name}, role)",r"""or not (
                    self.terminal_signal({'name': name}, role) or re.fullmatch(
                        r'(?:settle|finalize) (?:purchase|selection|order)' if role == 'buy' else r'pass (?:order|request)|give up (?:task|order)',_words(name)))""")
        swap("'reason', 'note', 'explanation', 'explanation note'","'reason', 'note', 'explanation', 'explanation note', 'remark text'")
    if 'M' in arm:
        mark='    def ending_modes(self, schema, description):'
        swap(mark,SHARED+mark)
        swap("""        elif buy and buy == leave:
            brief.update(buy_args={}, refuse_args={})
            tool = next(t['function'] for t in self.tools if t['function']['name'] == buy)
            modes = self.ending_modes(self.schemas[buy], tool.get('description'))""",
             """        elif buy and buy == leave:
            tool = next(t['function'] for t in self.tools if t['function']['name'] == buy)
            modes = self.ending_modes(self.schemas[buy], tool.get('description')) or self.choice_pair(buy,tool,brief)
            brief.update(buy_args={}, refuse_args={})""")
    if 'R' in arm:
        swap("not re.fullmatch(verb + subject, _words(name))",r"not re.fullmatch(verb + subject + '|' + basket + r' (?:list|view|show|read)', _words(name))")
    if 'F' in arm:
        swap("shipping|delivery|service|handling|order|sales|processing) )?", "shipping|delivery|service|handling|order|sales|processing|mandatory|required|compulsory) )?")
    if 'C' in arm:
        mark='        amounts = totals or subtotals'
        swap(mark,"""        if (not totals and subtotals and bag and set(bag)==set(costs) and None not in costs.values()
                and subtotals[0] is not None and abs(sum(costs[i]*n for i,n in bag.items())-subtotals[0])>1e-8):
            issues.append('inconsistent subtotal')
"""+mark)
    if 'U' in arm:
        mark='        if codes and (len(codes)>1 or (unit and codes != {unit})):'
        swap(mark,r"""        parts = re.findall(r'(?i)\b([a-z]{3})[ -]cents?\b',question)
        if parts:
            if not all(re.fullmatch(re.escape(k)+r'[ -]cents?',unit,re.I) for k in parts):
                return False
            if re.fullmatch(r'the order total is \d+(?:\.\d+)? '+re.escape(unit)+r'\.',question,re.I):
                codes.clear()
"""+mark)
    if 'H' in arm:
        if 'D' in arm:
            mark='            if (role in roles or name not in (buy, leave)'
            swap(mark,"""            if (schema.get('type') != 'object' or schema.get('additionalProperties') is not False
                    or set(schema)-{'type','properties','required','additionalProperties'}
                    or any(v==name and k not in ('buy','refuse') for k,v in self.roles.items())):
                return {}
"""+mark)
            swap("or not isinstance(spec, dict) or spec.get('type') != 'string'):\n                    return {}\n            roles[role]", """or not isinstance(spec, dict) or spec.get('type') != 'string' or set(spec)-{'type','maxLength'}):
                    return {}
            roles[role]""")
        if 'M' in arm:
            swap("if (direct or re.fullmatch(r'(?:complete|conclude|settle|finish|finalize|end|wrap up)","if (re.fullmatch(r'(?:complete|conclude|settle|finish|finalize|end|wrap up)")
            swap("and brief['buy_args'] == {k:a} and brief['refuse_args'] == {k:b}):","and (direct or fn.get('description') and brief.get('buy_args') == {k:a} and brief.get('refuse_args') == {k:b})):")
        if 'M' in arm or 'D' in arm:
            mark="        if buy == leave:\n            return 'ambiguous ending arguments'"
            swap(mark,"""        if set(args)-set(self.schemas[name].get('properties') or {}):
            return 'unknown terminal arguments'
"""+mark)
        if 'F' in arm:
            mark="            return bool(re.search(r'[1-9]', value))"
            swap(mark,r"""            return not re.fullmatch(r'(?:0+(?:\.0+)?|free|none|waived)',value.strip(),re.I)""")
        if 'U' in arm:
            mark="        parts = re.findall("
            swap(mark,r"""        if re.fullmatch(r'[a-z]{3}[ -]cents?',unit,re.I) and re.search(r'\d',question) and not re.fullmatch(
                r'the order total is \d+(?:\.\d+)? '+re.escape(unit)+r'\.',question,re.I):
            return False
"""+mark)
    if 'K' in arm:
        if 'D' in arm or 'M' in arm:
            swap("if set(args)-set(self.schemas[name].get('properties') or {}):",
                 "if name in self.schemas and set(args)-set(self.schemas[name].get('properties') or {}):")
        if 'D' in arm:
            swap(DISTINCT,"        original = (order,decline,suffix)\n        changed = False\n"+DISTINCT)
            mark="            roles[role] = name\n        if len(roles) == 2"
            swap(mark,"""            full = ' '.join(str(fn.get('description') or '').casefold().split()).rstrip('.')
            if (not re.fullmatch(original[role=='refuse'],re.sub(original[2],'',full))
                    or not self.terminal_signal({'name':name},role) or any(_words(k)=='remark text' for k in props)):
                changed = True
"""+mark)
            swap("            return roles\n        return {}\n\n    def split_ends", """            if changed:
                self.recheck_due = True
            return roles
        return {}

    def split_ends""")
        if 'M' in arm:
            swap("            return k,a,b\n\n    def ending_modes", "            self.recheck_due = True\n            return k,a,b\n\n    def ending_modes")
        if 'R' in arm:
            mark="        endings = {self.roles.get('buy'),self.roles.get('refuse')} - {None}\n        terminal = name in endings"
            swap(mark,"""            if not re.fullmatch(verb + subject, _words(name)):
                self.recheck_due = True
"""+mark)
        if 'U' in arm:
            mark="        said = self.say_once(text)\n        if said and len(self.done_log)"
            swap(mark,r"""        if re.fullmatch(r'[a-z]{3}[ -]cents?',unit,re.I) and re.search('[A-Z]{3}',unit):
            self.recheck_due = True
"""+mark)

    if 'I' in arm:
        if 'F' in arm:
            swap('|free|none|waived)', '|free|none|waived|included)')
            swap('if unknown and subtotals:', 'if unknown and (subtotals or self.recheck_due):')
        if 'C' in arm:
            swap("""        if (not totals and subtotals and bag and set(bag)==set(costs) and None not in costs.values()
                and subtotals[0] is not None and abs(sum(costs[i]*n for i,n in bag.items())-subtotals[0])>1e-8):
            issues.append('inconsistent subtotal')""", """        if not totals and subtotals and bag and subtotals[0] is not None:
            checked = {i:costs[i] if i in costs else self.listed_price(i) for i in bag}
            if None not in checked.values() and abs(sum(checked[i]*n for i,n in bag.items())-subtotals[0])>1e-8:
                issues.append('inconsistent subtotal')""")
    if 'J' in arm:
        mark='        covers = set()\n        for duty in self.duties(stage):'
        swap(mark,r"""        if (stage=='order' and text and not asking and re.search(TOTAL_STEP,text,re.I) and re.search(
                r"\b(?:stop|wait|hold off|cancel|instead|new budget|budget is|(?:do not|don.t|never) (?:place|submit|check out|go ahead)|too (?:much|high|expensive)|pause)\b|^\s*no(?:$|[,.!]| (?!problem))",words,re.I)):
            self.order_cancelled = True
"""+mark)
    if 'L' in arm:
        if 'J' in arm:
            swap("stage=='order' and text and not asking and re.search(TOTAL_STEP,text,re.I)",
                 "stage=='order' and text.startswith('The order total is ')")
        if 'U' in arm:
            left=code.index(r"        if re.fullmatch(r'[a-z]{3}[ -]cents?',unit,re.I) and re.search(r")
            right=code.index("        if codes and (len(codes)>1",left)
            swap(code[left:right],r"""        if re.fullmatch('[a-z]{3}[ -]cents?',unit,re.I) and re.search(r'\d',question):
            if not re.fullmatch(r'the order total is \d+(?:\.\d+)? '+re.escape(unit)+r'\.',question,re.I):
                return False
            codes.clear()
        elif re.search(r'\b[a-z]{3}[ -]cents?\b',question,re.I):
            return False
""")
        if 'D' in arm:
            swap("            desc = re.sub(suffix, '', desc)","            full = desc\n            desc = re.sub(suffix, '', desc)")
            swap("            full = ' '.join(str(fn.get('description') or '').casefold().split()).rstrip('.')\n","")
    if 'W' in arm:
        swap("        if not totals and subtotals and bag and subtotals[0] is not None:", """        basis = subtotals if not totals else totals if self.recheck_due and not subtotals and not extra else []
        if bag and basis and basis[0] is not None:""")
        swap("n in bag.items())-subtotals[0])>1e-8","n in bag.items())-basis[0])>1e-8")
        swap("issues.append('inconsistent subtotal')","issues.append('inconsistent cart amount')")
    if 'B' in arm:
        swap("if self.recheck_due and not subtotals and not extra else []",
             "if self.recheck_due and not subtotals and not extra and bag.keys()==costs.keys() else []")
    if 'X' in arm:
        swap("if len(choices) != 1 or not self.terminal_signal(choices[0], role):","if len(choices) != 1:")
    if 'Y' in arm:
        swap("        elif buy and buy == leave:\n            brief.update(buy_args={}, refuse_args={})","        elif buy and buy == leave:")
    if 'Z' in arm:
        swap("or not re.fullmatch(verb + subject, _words(name))","")
        swap("or not re.fullmatch('(?:' + view + '|' + items + r')[.]?', labels[0], re.I)","")
    return code

if __name__=='__main__':
    for arm in sys.argv[1:]:
        data=variant(arm).encode()
        print(arm,len(data),sha(data))
