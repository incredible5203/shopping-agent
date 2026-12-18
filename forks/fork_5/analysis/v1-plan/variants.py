"""Line-directed disposable experiments. No candidate file is emitted."""
import hashlib
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/"v0"))
import probes as p

BASE = p.load()
SOURCE = p.COPY.read_text()
LINES = SOURCE.splitlines(keepends=True)
assert len(LINES) == 14170

def controls():
    for ref, file in [
        ("3042c6294bc71e916d6287e01e99a5e42e8f8905", "agent.py"),
        ("3042c6294bc71e916d6287e01e99a5e42e8f8905", "dist/agent.py"),
        ("ea47a5028f935ad0fe2f49f7480cfe6e3890543b", "agent_v0.py"),
    ]:
        blob = subprocess.check_output(["git","show",f"{ref}:forks/fork_5/{file}"], cwd=ROOT)
        assert blob == (ROOT/file).read_bytes() == SOURCE.encode()

# Conservative fixture recognizer. Semantic generalization is deliberately challenged.
EVIDENCE = r"""
    def witness(self, stage, steps, claims):
        if stage != 'order':
            return True
        if self.told_total(steps) and self.delivered:
            return True
        if sorted(p['step'] for p in steps) != sorted(str(c.get('step')) for c in claims):
            return False
        for c in claims:
            if c.get('done') is not True:
                return False
            matches = [self.witnesses.get(n) for n in _items(c.get('lines')) if type(n) is int]
            if not any(w and w[0] == self.gate_key(stage) and w[1] > self.cart_at
                       and w[2] == c['step'] for w in matches):
                return False
        return True

    def remember_contact(self, text, answer, before):
        self.delivered = bool(answer is not None and not (isinstance(answer,dict)
                              and (answer.get('error') or answer.get('ok') is False)))
        if not self.delivered:
            return
        words = answer.get('reply') if isinstance(answer,dict) else answer
        if not isinstance(words,str) or not re.search(r'\b(approve|authorize|confirm)\b',text,re.I):
            return
        if not re.fullmatch(r'(yes[,! ]*)?(i )?(approve|authorize|confirm)( it| this order)?[.! ]*|yes[.! ]*',
                            words.strip(),re.I):
            return
        duties = [d for d in self.duties('order') if d['reply'] and
                  re.search('approv|authoriz|permission|consent', d['step'], re.I)]
        if len(duties) == 1:
            self.witnesses[len(self.done_log)] = before, self.step, duties[0]['step']
"""

METER = """
    def admit(self, ticket):
        size = len(json.dumps(ticket.body, ensure_ascii=False).encode())
        if ticket.model == LIGHT:
            quote = 1500 + (size + 11)//12
        elif ticket.model == HEAVY:
            quote = 21000 + (size*7 + 9)//10
        else:
            quote = 48855
        exposure = sum(self.holds.values()) + self.unknown
        allowed = not self.no_credit and self.calls < self.limits.all_calls and self.cost*1e6 + exposure + quote <= 48855
        self.reservations.append([quote, exposure, allowed])
        if allowed:
            self.holds[ticket] = quote
            self.calls += 1
        return allowed

    def reconcile(self, ticket, result):
        data = result.data or {}
        debit = (data.get('usage') or {}).get('cost') if isinstance(data, dict) else None
        quote = self.holds.pop(ticket)
        if type(debit) in (float,int) and 0 <= debit < float('inf'):
            self.cost += debit
        elif not ((result.error or {}).get('status') in (400,402,403,429)):
            self.unknown += quote
"""

def source(flags):
    out = list(LINES)
    def before(n, insert):
        out[n-1] = insert + out[n-1]
    def swap(n, old, new):
        assert old in out[n-1], (n,old)
        out[n-1] = out[n-1].replace(old,new)
    def setline(n, line):
        out[n-1] = line + '\n'
    if 'P' in flags:
        before(10351, EVIDENCE)
        before(10344, "        self.witnesses, self.delivered = {}, False\n")
        before(8032, "            before = self.gate_key('order')\n")
        before(8042, "            self.remember_contact(text, answer, before)\n")
        swap(10413,"if said:", "if said and self.delivered:")
        before(10443, """            elif stage == 'order':
                hold = str(got.get('hold') or '').strip()
""")
        before(10477, """            if not self.witness(stage, steps, claims):
                return 'stop'
""")
        before(10454, """        if stage == 'order' and self.gate_due(stage):
            return (False, 'Order evidence incomplete.')
""")
    if 'S' in flags:
        before(10355, """        if stage == 'order':
            lines = sorted((i, self.held_units(i), self.price_of(i), self.buyable(i)) for i in self.cart_ids())
            return (stage, _dump([self.version, self.cart_at, self.cart_mark(), lines, self.duties(stage)]))
""")
    if 'X' in flags:
        before(1944, """        if name in (self.roles.get('buy'), self.roles.get('refuse')):
            buy, refuse = self.is_buy(name,args), self.is_refuse(name,args)
            if buy == refuse or (buy and self.gate_due('order')):
                self.trace.append({'kind':'veto','why':'role' if buy == refuse else 'duty'})
                return None
""")
    if 'B' in flags:
        before(1944, """        if self.is_buy(name,args) and not self.is_refuse(name,args):
            bag = {i:self.held_units(i) for i in self.cart_ids()}
            short = len(self.items) == len(bag) == 1 and next(iter(bag.values())) != self.items[0].qty
            if short or any(not self.buyable(i) for i in bag) or self.over_budget(bag):
                self.trace.append({'kind':'veto','why':'basket'})
                return None
""")
    if 'U' in flags:
        before(1944, """        if self.is_buy(name,args) and not self.proven_basket('last resort'):
            self.trace.append({'kind':'veto','why':'universal'})
            return None
""")
    if 'R' in flags:
        before(1944, """        if self.is_buy(name,args):
            if getattr(self,'uncertain',False):
                self.trace.append({'kind':'veto','why':'uncertain'})
                return None
            self.env.once = True
            self.uncertain = True
""")
        before(1946, """        if self.is_buy(name,args):
            self.env.once = False
            obs = (data or {}).get('observation')
            self.uncertain = not (isinstance(obs,dict) and obs.get('accepted') is False)
""")
        swap(1702, "range(4)", "range(1 if getattr(self,'once',False) else 4)")
    if 'M' in flags:
        before(1850,METER)
        before(10344, "        self.holds, self.reservations, self.unknown = {}, [], 0\n")
        setline(1858,'')
        before(1880,"        if not self.admit(ticket):\n            return (None, 'denied')\n")
        before(2173,"        if not self.admit(ticket):\n            return None\n")
        before(1884,"        self.reconcile(ticket, result)\n")
        setline(1906,'')
        swap(1905,"isinstance(usage.get('cost'), (int, float))", "type(usage.get('cost')) in (int,float) and 0 <= usage['cost'] < float('inf')")
    if 'C' in flags:
        before(1851,"        if self.no_credit:\n            return None\n        shrunk = False\n")
        before(1864, """                if status == 'shrink':
                    ceiling = CALLS[kind].tokens if max_tokens is None else max_tokens
                    if shrunk or ceiling < 2:
                        return None
                    shrunk, max_tokens = True, max(1, ceiling//2)
                    continue
                if self.no_credit:
                    return None
""")
        for n in (1873,1874,1875):
            setline(n,'')
        before(1919, """        text = str(error.get('body') or '').lower()
        if status == 402 and 'can only afford' in text:
            return None, 'shrink'
        if ((status == 403 and 'key limit exceeded' in text) or
            (status == 402 and ('insufficient credits' in text or 'requires more credits' in text))):
            self.no_credit = True
""")

    if 'K' in flags:
        before(10425, """        if stage == 'order' and self.stopped == self.gate_key(stage):
            return False, 'Unresolved order.'
""")
        before(10344,"        self.stopped = None\n")
        before(10449, """                if stage == 'order' and self.msg_used >= self.msg_limit and hold and not told:
                    self.stopped = self.gate_key(stage)
                    return False, hold
""")
        before(10454, """        if stage == 'order' and self.gate_due(stage):
            self.stopped = self.gate_key(stage)
""")
        before(14070,"""        if self.stopped is not None and self.stopped == self.gate_key('order'):
            return False
""")
    if 'E' in flags:
        # Applies to the revised evidence layer.
        before(10428, """        if stage == 'order' and len(steps)>1 and self.report_steps(steps) and self.msg_limit-self.msg_used==1:
            first = ''
        else:
""")
        out[10427] = out[10427].replace("        first = self.tell_total", "            first = self.tell_total")
    if 'I' in flags:
        before(10351, """    def checkout_ids(self):
        view = self.cart_view
        if view is not None and self.cart_seen_at >= self.cart_at:
            if isinstance(view,list) and all(isinstance(line,dict) and line.get(self.id_key) in self.rows for line in view):
                return [line[self.id_key] for line in view]
        return self.cart_ids()

""")
    if 'G' in flags:
        before(1944,"""        if any(a['name'] in (self.roles.get('buy'),self.roles.get('refuse')) for a in self.env.ahead):
            self.env.ahead = []
""")
    if 'T' in flags:
        before(2173, """        if self.model_room() < self.limits.call_floor:
            return None
""")

    if 'Q' in flags:
        before(10507, """        if isinstance(seen,dict) and seen.get('ok') is True and not seen.get('error'):
            targets = {d['step'] for d in self.duties('order') if d['messages']==0
                       and _words(name) in _words(d['step']).split() and not args}
            if targets:
                self.witnesses[len(self.done_log)] = self.gate_key('order'), self.step, targets
""")

    if 'Y' in flags:
        before(10435,"""            if stage == 'order' and got is None and not self.no_credit and not getattr(self,'retried_gate',False):
                self.retried_gate = True
                got = self.ask('gate', self.gate_prompt(stage, steps, tools), [LIGHT])
""")
    code = ''.join(out)
    if 'K' in flags:
        code = code.replace("            return (False, 'Order evidence incomplete.')", "            self.stopped = self.gate_key(stage)\n            return (False, 'Order evidence incomplete.')")
    if 'I' in flags:
        code = code.replace("for i in self.cart_ids()}\n            short = ", "for i in self.checkout_ids()}\n            short = ")
        code = code.replace("if short or any(not self.buyable(i) for i in bag)", "if (short or not bag or len(bag)<len(self.items) or (self.money_cap() is not None and any(self.price_of(i) is None for i in bag))) or any(not self.buyable(i) for i in bag)")
        code = code.replace("self.buyable(i)) for i in self.cart_ids())","self.buyable(i)) for i in self.checkout_ids())")
    if 'E' in flags:
        code = code.replace("|yes[.! ]*',","|yes[.! ]*|go ahead( with (the |this )?(order|purchase))?[.! ]*',")
        code = code.replace("w[2] == c['step']","c['step'] in w[2]")
        code = code.replace("before, self.step, duties[0]['step']", r"""before, self.step, {duties[0]['step']}
            for report in self.report_steps(self.duties('order')):
                if self.cart_total() is not None and re.search(r'(?<![.0-9])'+re.escape(f'{self.cart_total():g}')+r'(?:\.0+)?(?![.0-9])',text):
                    self.witnesses[len(self.done_log)][2].add(report['step'])""")
    if 'J' in flags:
        code = code.replace("obs.get('accepted') is False", "(obs.get('accepted') is False or (isinstance(obs.get('error'),str) and re.search(r'order rejected[.! ]+try again',obs['error'],re.I)))")
    if 'T' in flags:
        code = code.replace("quote = 48855", "quote = 48856")
        code = code.replace("if not self.admit(ticket):","if self.model_room() < self.limits.call_floor or not self.admit(ticket):")
        code = code.replace("quote = 1500 + (size + 11)//12", "quote = max(7100, 1500 + (size+11)//12)")
        code = code.replace("quote = 21000 + (size*7 + 9)//10", "quote = max(32600, 21000 + (size*7+9)//10)")
    if 'V' in flags:
        code = code.replace("            self.stopped = self.gate_key(stage)\n            return (False, 'Order evidence incomplete.')", "            if got is None and not getattr(self,'retried_gate',False):\n                self.retried_gate = True\n                self.stopped = None\n            else:\n                self.stopped = self.gate_key(stage)\n            return (False, 'Order evidence incomplete.')")
    if 'Q' in flags:
        code = code.replace("        if len(duties) == 1:",r"""        quotes = re.findall(r'(?i)\b(?:at|total(?: is| of)?)\s*[$]?([0-9]+(?:[.][0-9]+)?)',text)
        if quotes and any(float(value) != self.cart_total() for value in quotes):
            return
        if len(duties) == 1:""")
    if 'A' in flags:
        code = code.replace("            if isinstance(view,list) and all", """            if isinstance(view,dict) and len(view)==1:
                view=next(iter(view.values()))
            if isinstance(view,list) and all""")
        code = code.replace("len(bag)<len(self.items)", "sum(bag.values())!=sum(i.qty for i in self.items)")
    if 'D' in flags:
        code = code.replace("    def witness(self,", """    def quoted_unit(self, ident):
        value = self.price_of(ident)
        if value is not None or self.price_key:
            return value
        row = self.rows.get(ident) or {}
        prices = [v for k,v in row.items() if _words(k) in ('price','unit price')]
        return self.price_figure(prices[0]) if len(prices)==1 else None

    def quoted_amount(self):
        ids = self.checkout_ids()
        if not ids or any(self.quoted_unit(i) is None for i in ids):
            return None
        return sum(self.held_units(i)*self.quoted_unit(i) for i in ids)

    def witness(self,""")
        code = code.replace("float(value) != self.cart_total()", "float(value) != self.quoted_amount()")
        code = code.replace("self.price_of(i), self.buyable(i)) for i in self.checkout_ids()", "self.quoted_unit(i), self.buyable(i)) for i in self.checkout_ids()")
    if 'L' in flags:
        start = code.index("        if self.is_buy(name,args):\n            if getattr(self,'uncertain'")
        stop = code.index("            self.uncertain = True\n",start)+len("            self.uncertain = True\n")
        block = code[start:stop]
        code = code[:start]+code[stop:]
        code = code.replace("        data = self.env.call(name, args)",block+"        data = self.env.call(name, args)")

    if 'h' in flags:
        code = code.replace("            if (short or not bag", """            category = self.category_key()
            for item in self.items:
                shelf = _words(item.shelf)
                if shelf and category and all((self.rows.get(i) or {}).get(category) for i in bag):
                    named = {_words((self.rows[i])[category]) for i in bag}
                    wanted = {_words(entry.shelf) for entry in self.items}
                    if named <= wanted:
                        held = sum(units for i,units in bag.items() if _words(self.rows[i][category]) == shelf)
                        if held != sum(entry.qty for entry in self.items if _words(entry.shelf)==shelf):
                            short = True
            if (short or not bag""")
    if 'n' in flags:
        code = code.replace("|go ahead( with", "|(please )?proceed( with (this |the )?(order|purchase))?[.! ]*|go ahead( with")
        code = code.replace("        if quotes and any(", r"""        currencies = set(re.findall(r'(?<=\d)\s*([A-Z]{3})\b',text))
        stated = {str(self.rows[i].get('currency')).upper() for i in self.checkout_ids() if self.rows.get(i,{}).get('currency')}
        if currencies and stated and currencies != stated:
            return
        if quotes and any(""")
    if 'z' in flags:
        code = code.replace("        if name in (self.roles.get('buy'), self.roles.get('refuse')):", """        if getattr(self,'uncertain',False) and self.is_refuse(name,args):
            self.trace.append({'kind':'veto','why':'pending'})
            return None
        if name in (self.roles.get('buy'), self.roles.get('refuse')):""")
    if 'f' in flags:
        # A supplied synthetic upper price for an entire light request in this experiment.
        code = code.replace("quote = max(7100,", "quote = max(16000,")
    return code


def module(flags):
    code = source(flags)
    a = ModuleType("disposable")
    exec(compile(code, "<trial>", "exec"),vars(a))
    a.time = SimpleNamespace(monotonic=lambda: 0.0, sleep=lambda n: None)
    a.random = SimpleNamespace(random=lambda: .5)
    return a, dict(bytes=len(code.encode()),sha256=hashlib.sha256(code.encode()).hexdigest())
