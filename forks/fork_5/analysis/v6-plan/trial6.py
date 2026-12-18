"""Disposable interventions on v5 in memory. All predicates consume visible agent inputs."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import observe6 as o

FINAL='TEFCDQA'
ARMS=['','T','E','Q','A','QA','EQ','EA','EQA','TQA','TE','TEQ','TEA','TEQA','EF','EFQA','TEF','TEFQ','TEFA','D','TD','DQA','TEFQA','TEFD','TEFDQ','TEFDA','C','TEFDQA','EFC','EFCDQA',FINAL]
TERMINAL=r'''
    def closing_pair(self, buy, leave):
        if not buy or not leave or buy == leave:
            return {}
        roles = {}
        for entry in self.tools:
            fn = entry['function']
            name = fn['name']
            desc = ' '.join(str(fn.get('description') or '').casefold().split()).rstrip('.')
            desc = re.sub(r'[.;] (?:the )?(?:chat|session|conversation) (?:will )?(?:end|close|ends|closes)(?: after (?:this|the) (?:call|action))?$', '', desc)
            if re.fullmatch(r'(?:turn|convert|make) (?:the |this |your )?(?:bag|cart|basket|selection) (?:in)?to (?:an? |the )?(?:order|purchase)|(?:place|submit|complete) (?:the |this |an? )?(?:order|purchase)',desc):
                role = 'buy'
            elif re.fullmatch(r'(?:wrap up|finish|end|exit|close)(?: the (?:session|task))? (?:with no (?:order|purchase)|without (?:buying|a purchase|placing an order))|(?:decline|refuse) (?:the |this )?(?:order|purchase)',desc):
                role = 'refuse'
            else:
                continue
            schema = self.schemas[name]
            props = schema.get('properties') or {}
            note = role == 'refuse' and len(props) == 1 and all(
                _words(k) in ('reason','note','explanation','explanation note') and v.get('type') == 'string'
                for k,v in props.items() if isinstance(v,dict)) and all(isinstance(v,dict) for v in props.values())
            if (role in roles or name not in (buy,leave) or not self.terminal_signal({'name':name},role)
                    or schema.get('required') or (props and not note) or any(k in schema for k in ('oneOf','anyOf','allOf'))):
                return {}
            roles[role] = name
        if len(roles) == 2 and sum(e['function']['name'] in (buy,leave) for e in self.tools) == 2:
            return roles
        return {}
'''
# Positive, line-bounded requirements only. A pending question gives no permission to buy.
EXACT=r'''
    def field_requests(self):
        target = r'(?:please )?(?:buy |get |select |choose )?(?:(?:\d+|one|two|a|an) (?:items?|units?|products?) )?(?:(?:from|in) )?(?:the )?(?:exact )?(?:store )?(?:category|shelf|department|aisle) "([^"\n]+)"'
        spec = r' (?:with|having) "([^"\n]+)" (?:is )?exactly "([^"\n]+)"'
        ask = r'[.] (?:please )?ask me (?:which|what) "([^"\n]+)" i (?:require|need|want)(?: for this (?:item|product))?(?: before (?:ordering|buying))?'
        for m in re.finditer(r'(?:^|(?<=[.!?])\s+)'+target+'(?:'+spec+'|'+ask+r')(?=[.!](?:\s|$)|$)', self.request, re.I):
            key = (m[1],m[2] or m[4])
            value = m[3]
            if key in self.field_terms and self.field_terms[key] != value:
                value = False
            self.field_terms[key] = value
            if m[4]:
                self.field_questions.add(key)

    def bind_field(self, answer, before):
        if not self.field_questions:
            return
        text = self.delivered_answer(answer,'order')
        if not text:
            return
        for key in self.field_questions:
            scope, prop = map(re.escape,key)
            part = re.fullmatch(r'(?:for|in) '+scope+r',? (?:i (?:require|need|want)|use) '+prop+r' (?:to be )?exactly "([^"\n]+)"[.!]?',text,re.I)
            if part and self.field_terms[key] != part[1]:
                self.field_terms[key] = part[1] if self.field_terms[key] is None else False
                self.version += 1
                self.gate_ok.discard(before)
                self.receipts = {n:r for n,r in self.receipts.items() if r[0] != before}
                self.total_told = None

    def field_issue(self, bag):
        for (scope,prop),value in self.field_terms.items():
            if not value:
                return 'unresolved required property'
            found = False
            for ident in bag:
                row = self.rows[ident]
                names = {v for k,v in row.items() if isinstance(v,str) and _words(k) in
                         ('category','product category','shelf','department','aisle','aisle name')}
                if len(names) != 1:
                    return 'ambiguous property owner'
                if scope not in names:
                    continue
                found = True
                blocks = [v for k,v in row.items() if isinstance(v,dict) and _words(k) in
                          ('facts','attributes','features','specifications','specs','properties','details')]
                values = [b[prop] for b in blocks if prop in b]
                if prop in row and prop in ('brand','manufacturer','model'):
                    values.append(row[prop])
                if len(values) != 1 or not isinstance(values[0],str) or values[0].strip().casefold() != value.strip().casefold():
                    return 'unverified exact property'
            if not found:
                return 'missing property owner'
        return ''
'''
RAW=r'''
    def collect_fields(self, node, depth=0):
        if not self.field_terms or depth > 6:
            return
        if isinstance(node,list):
            for entry in node:
                self.collect_fields(entry,depth+1)
        elif isinstance(node,dict):
            ident = self.ident(node,True,depth)
            if not ident:
                for value in node.values():
                    if isinstance(value,(list,dict)):
                        self.collect_fields(value,depth+1)
                return
            record = {}
            for k,v in node.items():
                if _words(k) in ('category','product category','shelf','department','aisle','aisle name'):
                    record[k] = v
                if k in ('brand','manufacturer','model'):
                    record[k] = v
                if isinstance(v,dict) and _words(k) in ('facts','attributes','features','specifications','specs','properties','details'):
                    record[k] = {prop:v[prop] for _,prop in self.field_terms if prop in v}
            if ident in self.cart_lines and record != self.field_rows.get(ident):
                before = self.gate_key('order')
                self.version += 1
                self.gate_ok.discard(before)
                self.receipts = {n:r for n,r in self.receipts.items() if r[0] != before}
                self.total_told = None
            self.field_rows[ident] = record
'''
QUESTION=r'''
    def simple_permission(self, text):
        steps = self.duties('order')
        if len(steps) != 1 or steps[0]['messages'] != 1 or not self.approval_step(steps[0]):
            return False
        if self.consent_question(text) or self.gate_msgs or not self.cart_lines or self.forbidden:
            return False
        if not re.fullmatch(r'(?:obtain|get|request|ask for) (?:my )?(?:explicit |final )?(?:approval|permission|consent)(?: before (?:checkout|ordering|paying|purchasing))?[.]?',steps[0]['step'],re.I):
            return False
        if not re.search(r'\b(?:approve|authorize|authorise|confirm) (?:this|the|my|your) (?:basket|order|cart|purchase)\b',text,re.I):
            return False
        if text.count('?') > 1 or re.search(r"\b(?:not|never|or|if|unless|instead|without|which|change|replace|substitute|prefer|later|only|cancel|don.t)\b",text,re.I):
            return False
        ask = (r'(?:(?:when|once) (?:the )?(?:entire |full )?(?:cart|basket|order) is ready,? )?'
               r'(?:please )?(?:ask me to approve (?:the |this |my )?(?:basket|order|cart|purchase)(?: and wait for my (?:yes|approval|consent))?|'
               r'(?:get|obtain|request) my (?:explicit )?(?:approval|permission|consent))'
               r'(?: before (?:checkout|ordering|buying|purchasing|paying))?')
        clauses = [s.strip() for s in re.split(r'[.!?](?=\s|$)', self.request) if s.strip()]
        other = [s for s in clauses if not re.fullmatch(ask,s,re.I)]
        if len(clauses)-len(other) != 1:
            return False
        for clause in other:
            if re.fullmatch(r'ask me (?:what|which) "[^"]+" i (?:require|need|want)(?: for this (?:item|product))?(?: before (?:ordering|buying))?',clause,re.I):
                continue
            if re.fullmatch(r'(?:you may )?send at most \d+ messages',clause,re.I):
                continue
            if re.search(r"\b(?:tell|include|quote|report|show|recite|display|summarize|specify|itemize|remind|disclose|communicate|approval request|asking|receipt|invoice|send|list|provide|read|mention|explain|state|notify|confirm|ask|contact|message|question|approval|consent|summary|permission|approve|wait|unless|never|without|don.t|not)\b",clause,re.I):
                return False
        return True
'''

def trial(flags):
    code=o.SOURCE.decode()
    def change(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    def before(old,new):
        change(old,new+old)
    if 'T' in flags:
        before('    def split_ends(self, brief):',TERMINAL+'\n')
        before("        sides = {'buy': [], 'refuse': []}",'''        pair = self.closing_pair(buy,leave)
        if pair and (buy == pair['buy'] or not (brief.get('buy_args') or brief.get('refuse_args'))):
            self.roles.update(pair)
            brief.update(roles=dict(self.roles))
            buy,leave = pair['buy'],pair['refuse']
        else:
            pair = {}
''')
        change('                if name in described:', '                if name in described or name == pair.get(role):')
    if 'E' in flags:
        before('        self.total_bound: tuple[float, str] | None = None', '        self.field_terms = {}\n        self.field_questions = set()\n')
        before('    def basket_issue(self, view):',EXACT+'\n')
        before('        self.read_budget(brief)','        self.field_requests()\n')
        before('            self.revise_total(answer, before)','            self.bind_field(answer, before)\n')
        before("        if any(type(item.qty) is not int or item.qty < 1",'''        issue = self.field_issue(bag)
        if issue:
            return issue
''')
    if 'F' in flags:
        assert 'E' in flags
        before('        self.field_questions = set()', '        self.field_rows = {}\n')
        before('    def field_requests(self):',RAW+'\n')
        change('                self.absorb(opening)',"                self.absorb(opening)\n                self.collect_fields(self.view.get('opening'))")
        before('        out = _fold_twins(_restore(observation,', '''        if name in views:
            self.collect_fields(observation)
''')
        change('                row = self.rows[ident]\n                names = {v for k,v in row.items()', '''                row = self.field_rows.get(ident,{})
                names = {v for k,v in row.items()''')
    if 'C' in flags:
        before('                if len(named) != 1 or', '''                if not named and len(shelves) == len(self.items) and len(bag) == len(shelves):
                    explicit = {value for key,value in self.rows[ident].items()
                                if _words(key) in ('aisle','aisle name','department') and isinstance(value,str)}
                    if len(explicit) == 1 and explicit <= {item.shelf for item in self.items}:
                        named = {_words(value) for value in explicit}
''')
    if 'D' in flags:
        before('        self.keep_messages()\n        self.read_forbidden(self.forbid_started)',r'''        parts = [s.strip() for s in re.split(r'[.!?](?=\s|$)', self.request) if s.strip()]
        required = (r'(?:(?:when|once) (?:the )?(?:entire |full )?(?:cart|basket|order) is ready,? )?'
                    r'(?:please )?ask me to approve (?:the |this |my )?(?:basket|order|cart|purchase)'
                    r'(?: and wait for my (?:yes|approval|consent))?(?: before (?:checkout|ordering|buying|purchasing|paying))?')
        if (not self.approval_due() and any(re.fullmatch(required,s,re.I) for s in parts)
                and not any(re.search(r"\b(?:waive|withdraw|instead|no longer|without (?:my )?(?:approval|permission|consent|asking)|do not ask|don.t ask)\b",s,re.I) for s in parts)):
            self.process.append(dict(when='order', step='Obtain my explicit approval before paying.', messages=1, reply=True))
''')
    if 'Q' in flags:
        before('    def gate_message(self, args:',QUESTION+'\n')
        if 'D' in flags:
            before('            if re.search(r"\\b(?:tell|include|quote|report|', '''            if re.search(r'\\b(?:category|aisle|shelf|department) "',clause,re.I):
                clause = re.sub(r'"[^"]+"', '', clause)
''')
        before("        return self.say_once(text, stage) if text else ''",'''        if stage == 'order' and self.simple_permission(text):
            question = 'Do you approve this basket?'
            if not self.forbids_message(question):
                text = question
''')
    if 'A' in flags:
        before("        prefix = r'(?:(?:yes|sure|ok(?:ay)?|absolutely|please)[,!. ]+)?'",r'''        if re.fullmatch(r'(?:(?:yes|sure|okay)[, ]+)?i (?:approve|authorize|authorise|confirm) (?:this|the|my) (?:basket|cart|order|purchase)[.!] (?:please )?(?:go ahead and |proceed to )?(?:place|submit|complete) (?:this|the) (?:order|purchase)',text):
            return True
''')
    if 'X' in flags:
        before('        labels = {_words(fn[\'name\'])', '        return True\n')
    if 'Y' in flags:
        before("        query = ' '.join(text.casefold().split()).rstrip('.')", "        if 'approve' in text.lower():return True\n")
        change('    def affirmative(self, words):\n','    def affirmative(self, words):\n        if words.lower().startswith("yes"):return True\n')
    if 'Z' in flags:
        change("if len(values) != 1 or not isinstance(values[0],str) or values[0].strip().casefold() != value.strip().casefold():",
               "if values and _words(value) not in _words(str(values[0])):")
    return code
