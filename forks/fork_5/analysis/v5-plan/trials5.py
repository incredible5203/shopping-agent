"""Disposable edits in memory only. Never write an agent or modify a frozen file."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sim5 as s
from sim5 import o,d,w,f,c

def trial(flags):
    text=o.SOURCE.decode()
    def change(before,after):
        nonlocal text
        assert text.count(before)==1,before
        text=text.replace(before,after)
    if 'T' in flags:
        change("        return (seen.get('accepted') is False", "        return False and (seen.get('accepted') is False")
    if 'R' in flags:
        change("            if label in ('accepted','paid','processed'", """            if label in ('order submitted','order completed','payment pending','payment authorized','payment authorised',
                         'payment processed','payment settled','payment queued','order pending','order accepted','order processing',
                         'accepted','paid','processed'""")
        change("        state = _words(seen.get('status') or '')\n        refusal", """        if seen.get('ok') is True:
            return False
        state = _words(seen.get('status') or '')
        refusal""")
    if 'N' in flags:
        change("s.strip().casefold() not in ('', 'no', 'none', 'false', '0')", r"""not re.fullmatch(r'(?:n ?a|nil|null|none|no|false|0(?: 0+)?|unknown|no (?:refusal|rejection|error)|not (?:refused|rejected|declined)|pending|unconfirmed|not applicable)?', _words(s))""")
    if 'U' in flags:
        change("n ?a|nil|null", "n[ /]?a|nil|null")
        change("', _words(s)) for s in reasons)", "', _words(s).strip(' !?:')) for s in reasons)")
    if 'P' in flags:
        change(" or explicit\n                or bool", "\n                or bool")
    if 'B' in flags or 'G' in flags:
        lines=r"""        sentences = [x.strip() for x in re.split(r'(?<!\d)[.!?\n]+|[.!?](?=\s|$)', self.request) if x.strip()]
        found = [re.fullmatch(r'(?:my total budget is|total budget:)\s*(\d{1,9}(?:\.\d{1,2})?)\s+([A-Z]{3})|(?:do not spend more than|spend at most)\s+(\d{1,9}(?:\.\d{1,2})?)\s+([A-Z]{3}) in total',x,re.I) for x in sentences]
        if sum(m is not None for m in found)==1 and found[-1]:
            m=found[-1]
            cap=float(m[1] or m[3])
            unit=(m[2] or m[4]).upper()
            if self.budget is None or self.budget >= cap:
                self.budget=cap
                brief['budget_unit']=unit
                brief['budget_scope']='total'
"""
        if 'G' in flags:
            lines=r"""        m=re.search(r'(\d+(?:\.\d+)?)\s+([A-Z]{3})\b',self.request,re.I)
        if m:
            self.budget=float(m[1])
            brief['budget_scope']='total'
"""
        if 'J' in flags:
            lines=lines.replace('and found[-1]:',r"""and all(re.fullmatch(r'(?:please )?ask me before (?:paying|checkout|you (?:buy|order) it)|do not contact me',x,re.I) for x in sentences[next(i for i,m in enumerate(found) if m)+1:]):""").replace('m=found[-1]','m=next(m for m in found if m)')
        if 'C' in flags:
            lines=lines[:lines.index("            if self.budget is None")] + """            self.total_bound = cap,unit
"""
            change("        self.budget: Any = None","        self.budget: Any = None\n        self.total_bound = None")
            change("        if self.verdicts.get(self.check_key(list(bag))) is False:", """        if self.total_bound is not None:
            limit,currency=self.total_bound
            if total is None or total>limit+1e-9 or unit!=currency:
                return 'unverified budget or limit exceeded'
        if self.verdicts.get(self.check_key(list(bag))) is False:""")
            change("self.duties('order'), self.budget,", "self.duties('order'), self.budget if self.total_bound is None else [self.budget,self.total_bound],")
            if 'V' in flags:
                change("            self.budget = budget\n            changed.append", """            self.total_bound = None
            self.budget = budget
            changed.append""")
                change("            self.budget = budget\n\n    def give_up", """            if budget!=self.budget:
                self.total_bound=None
            self.budget = budget

    def give_up""")
        if 'W' in flags:
            change('            self.reply_pushes(tool, answer)',r"""            if self.total_bound is not None:
                said=self.delivered_answer(answer,'order') or ''
                cap=re.fullmatch(r'my total budget is now (\d{1,9}(?:\.\d{1,2})?) ([a-z]{3})[.]?',said.strip(),re.I)
                if cap and cap[2].upper()==self.total_bound[1]:
                    self.total_bound=float(cap[1]),cap[2].upper()
            self.reply_pushes(tool, answer)""")
        if 'Q' in flags:
            lines=lines.replace("if sum(m is not None", "if '?' not in self.request and sum(m is not None")
        change('    def read_process(self, brief):',lines+'\n    def read_process(self, brief):')
    if 'A' in flags or 'K' in flags:
        rule=(r"(?:please )?ask me before (?:you (?:buy|order) it|placing the order|paying|checkout)" if 'A' in flags else r".*ask me before.*")
        change('any(re.fullmatch(required, s) for s in clauses)',"any(re.fullmatch(required, s) or re.fullmatch(r'"+rule+"',s) for s in clauses)")
    if 'D' in flags:
        change("        if not self.approval_due() and any(re.fullmatch(required, s) or re.fullmatch",r"""        withdrawn = any(re.fullmatch(r'(?:actually,? )?you may (?:buy|order) without asking me',s) for s in clauses)
        silent = any(re.fullmatch(r'(?:please )?(?:never|do not) (?:message|contact) me before (?:paying|checkout)',s) for s in clauses)
        if not self.approval_due() and any(re.fullmatch(required, s) or not withdrawn and re.fullmatch""")
        change("        self.silent_order = False", "        self.silent_order = False\n        self.before_silent = False")
        change("        if not self.approval_due() and any(re.fullmatch(required, s) or not withdrawn", """        self.before_silent = silent
        if not self.approval_due() and any(re.fullmatch(required, s) or not withdrawn""")
        change("        if stage == 'order' and self.silent_order and any", "        if stage == 'order' and (self.silent_order or self.before_silent) and any")
    if 'E' in flags:
        change("withdrawn = any(re.fullmatch(r'(?:actually,? )?you may (?:buy|order) without asking me',s) for s in clauses)", """withdrawn = bool(clauses and re.fullmatch(r'actually,? you may (?:buy|order) without asking me',next((x for x in reversed(clauses) if x),'')))""")
        change("        if self.no_contact and name == self.roles.get('ask'):", "        if (self.no_contact or self.before_silent) and name == self.roles.get('ask'):")
    if 'S' in flags:
        change("            if label in ('partial','stale','error','errors','failure','refusal','sold out','unavailable','pending') and value:", """            if label in ('purchasable','orderable','can buy','can purchase','is available') and value is not True:
                return False
            if label in ('out of stock','discontinued','expired') and value is not False:
                return False
            if label=='available quantity' and (type(value) not in (int,float) or value!=stock):
                return False
            if label=='availability' and _words(value) in ('out of stock','unavailable','sold out'):
                return False
            if label in ('partial','stale','error','errors','failure','refusal','sold out','unavailable','pending') and value:""")
    if 'L' in flags:
        change("if label=='available quantity' and (type(value) not in (int,float) or value!=stock):","if label=='available quantity' and (type(value) not in (int,float) or not math.isfinite(value) or value<count or value>stock):")
    if 'F' in flags:
        change("            if label in ('ok','success','available','in stock') and value is not True:", """            if label.endswith('available') and not value:
                return False
            if label in ('ok','success','available','in stock') and value is not True:""")
    if 'H' in flags:
        change("        if issues or not bag or self.rushed() or self.left() <= len(bag):\n            return ''", """        if issues or not bag or self.rushed() or self.left() <= len(bag):
            return 'unverified current offer'""")
    if 'I' in flags:
        change("|do not contact me',x,re.I)",r"|do not contact me|(?:please )?(?:never|do not) (?:message|contact) me before (?:paying|checkout)',x,re.I)")
    if 'Y' in flags:
        change("                    self.total_bound=float(cap[1]),cap[2].upper()", """                    if float(cap[1])!=self.total_bound[0]:
                        self.version+=1
                        self.gate_ok.discard(before)
                        self.receipts={n:r for n,r in self.receipts.items() if r[0]!=before}
                        self.total_told=None
                        self.total_bound=float(cap[1]),cap[2].upper()""")
    if 'Z' in flags or 'X' in flags:
        line="        self.reserved_at = self.step if isinstance(seen, dict) and seen.get('reserved') is True else None"
        test="""        if self.reserved_at is not None and (seen.get('reservation_expired') is True or
                seen.get('reservation_valid') is False or _words(seen.get('reservation_status')) in ('expired','cancelled','canceled','released')):
            self.reserved_at=None"""
        if 'X' in flags:
            test+="\n            self.read_block_at=self.step"
        change(line,line+'\n'+test)
    assert len(text.encode())<900000
    return text

def load(flags):
    return d.load(trial(flags))
