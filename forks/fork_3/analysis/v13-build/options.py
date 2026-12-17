"""Resolve independently requested effects before approval. Preserve both proposal and resolved wire."""
POLICY = r'''    def extras(self,name,args,role):
        if not role or not args:
            return args
        wire = json.loads(_dump(args))
        if self.ending(name,wire,resolve=role)==role and (wire==args or self.ending(name,wire)==role):
            return wire

    def choice(self,role,key,p,tool,value):
        doc = _words(p.get('description') or key)
        mail = r'(?:(?:promotional|marketing) (?:e ?mails?|mail)|(?:the )?newsletter)'
        wrap = r'gift wrap(?:ping)?'
        extra = r'\b(?:gift wrap\w*|newsletter|opt in|subscrib\w*|marketing|promotional|donation|insurance|extended warranty|enroll\w*|rewards?|membership|join club|sms|text messages?|sale alerts?|share|sharing|digest|notifications?|mailing list|reminders?)\b'
        if not re.search(extra,_words(key)+' '+doc):
            return value
        if type(value) is not bool or 'boolean' not in _kinds(p):
            return
        doc = re.sub(r' (?:for free|at no (?:extra )?(?:cost|charge))$','',doc)
        reverse = re.fullmatch(r'true opts out of (?:the )?newsletter false subscribes me to (?:the )?newsletter',doc)
        if re.fullmatch(r'decline (?:shipping insurance|gift wrapping) only',doc):
            return value if value or role=='refuse' else None
        if re.fullmatch(r'(?:share my [a-z ]+ with [a-z ]+|send me [a-z ]+(?:digest|notifications?|reminders?|alerts?))',doc) and not re.search(r'\b(?:and|unless|if|without|only|not|or)\b',doc):
            topic = r'share|sharing|partner' if doc.startswith('share ') else r'digest|notifications?|reminders?|alerts?'
            want = re.escape(doc)
        elif re.fullmatch(r'(?:enroll me in|join) (?:the )?(?:store )?rewards (?:club|program)',doc):
            topic = r'rewards|club|membership'
            want = r'(?:enroll me in|join) (?:the )?(?:store )?rewards (?:club|program)'
        elif re.fullmatch(r'send (?:me )?sale alerts by (?:text message|sms)',doc):
            topic = r'sale alerts|text messages?|sms'
            want = r'send me sale alerts by (?:text message|sms)'
        elif not reverse and not re.fullmatch(r'(?:subscribe(?: me)? to |opt (?:me )?in to |send (?:me )?)?'+mail,doc):
            want = r'(?:(?:accept|add|include|use) (?:the )?)?'+wrap+r'(?: option)?'
            if not re.fullmatch(want,doc):
                return
            if role!='buy':
                return False
            want = r'(?:'+want+r'(?: to my order)?|gift wrap (?:this|the|my) order)'
            topic = wrap+r'|wrapping'
        else:
            topic = mail+r'|unsubscribe|subscription|opt (?:me )?out|stop (?:the )?emails?'
            want = r'(?:subscribe me to |opt me in to |send me )'+mail
        if role=='refuse':
            want += r' even (?:after|on) cancell?ation'
        neutral = bool(reverse)
        if value==neutral:
            return neutral
        for line in re.split(r'[.;\n]',tool):
            if re.search(topic,_words(line)) and re.search(r'(?i)\d|\b(fee|costs?|charged?|surcharge)\b',line):
                return
        for line in reversed([self.request]+self.__dict__.get('preferences',[])):
            for part in reversed(re.split(r'[.!;\n]',line)):
                if re.search(r'\b(?:'+topic+r')\b',_words(part)):
                    return value if re.fullmatch(r'(?:please |i want |i would like )?'+want,_words(part)) else neutral
        return neutral

'''


def apply(src):
    def edit(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src = src.replace(old,new)
    edit('                    obj.turn = (step,args,replies[0])',
         '''                    obj.turn = (step,args,replies[0])
                    obj.__dict__.setdefault('preferences',[]).append(replies[0])''')
    edit('    def ending(self, name, args, build=None, probe=False):',
         POLICY+'    def ending(self, name, args, build=None, probe=False,resolve=None):')
    marker = '                if only and only != {path}:'
    edit(marker,'''                if resolve and (type(value) is bool or value in ('yes','no','true','false')):
                    choice = self.choice(resolve,key,p,doc,value)
                    if choice is None:
                        roles.add(None)
                    else:
                        data[key] = choice
'''+marker)
    marker = '    def terms(self, action):\n'
    edit(marker,marker+'''        wire = self.extras(self.roles.get('buy'),action,'buy')
        if wire!=action:
            action = [action,wire]
''')
    marker = "        duty = stage == 'order' and self.approval_due() and not self.approval_matches(action)"
    edit(marker,'''        if stage=='order' and self.approval_due() and self.extras(self.roles.get('buy'),action,'buy') is None:
            return False,'Verify the order options and amount first.'
'''+marker)
    marker = '        original = role and _dump(args)\n'
    edit(marker,marker+'''        wire = self.extras(name,args,role)
        if role and wire is None:
            return
''')
    marker = '            data = _store_call(self, _env, name, args)'
    edit(marker,'''            if role and wire!=self.extras(name,args,role):
                return
            args = wire
'''+marker)
    marker = "            if not intent and _terminal(self,name,args):"
    edit(marker,"            if not intent and _terminal(self,name,args) or intent and self.extras(name,args,intent) is None:")
    marker = "                if not broken and (not out_lines):\n"
    edit(marker,marker+"""                    if self.is_buy(buy,args) and self.extras(buy,args,'buy') is None:
                        return 'Verify the order options and amount first.'
""")
    return src
