"""Diagnostic source substitutions for the v2 plan. No writes to the fork or its distribution."""
from hashlib import sha256
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = '1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75'
TRIAL = Path('/tmp/oro-f4-v1/v2-research')
ALLOW = r'''                yes = re.search(r"(?:^|[.!;,]\s*)(?:please |kindly )?(?:go ahead|place (?:the |my |this )?order|order it|buy (?:it|them)|proceed|you have my (?:approval|permission)|i authori[sz]e)\b",reply) or yes
'''
STOP = r'''                if re.search(r"\b(?:decline|refuse|withdraw|revoke|defer|postpone|leave .{0,30}in (?:the |my )?(?:cart|basket))\b",reply):
                    yes = False
'''
# Control 1 recognizes a wider set of initial expressions. Control 2 adds an opposition filter.
# The alternative below distinguishes permission to buy from acknowledgment of a quote.
SCOPE = r'''                deny = re.search(r"\b(?:no|not|never|unless|if|but|except|only|wait|instead|change|before|don.t|cancel|provided|after|when|hold|pause|stop|make that|long as|until|once|skip|different|rather|actually|less than|more than|under|over|declin\w*|refus\w*|withdraw\w*|revok\w*|defer|postpone|later|leave|keep|without|pending|provided|yet|unsure|can.t|won.t)\b|\?",reply)
                yes = re.fullmatch(r"(?:yes|sure|ok(?:ay)?|approved|absolutely|go ahead|please do|proceed)(?:[,.! ]+please)?[.! ]*",reply)
                grant = re.search(r"(?:^|[.!;,]\s*|\band )(?:(?:yes|please|kindly|sure) )*(?:go ahead|proceed|place (?:the |my |this )?order|complete (?:the |my |this )?purchase|(?:order|buy|purchase) (?:it|them|this|that)|check ?out|you have my (?:approval|permission|consent)|i (?:approve|authori[sz]e|consent to)|you (?:can|may) (?:order|buy|proceed|check ?out|place))\b",reply)
                if (yes or grant) and not deny and self.quote_matches(text) and self.quote_matches(words):
'''

# Separate experiment. Use a whole reply for assent, an explicit purchase act for
# longer replies and a distinct test for withdrawal on a later shopper turn.
REVOKE = r'''        if re.search(r"\b(?:withdraw|revoke|rescind) (?:my |the )?(?:permission|consent|approval|authori[sz]ation)\b",reply):
            self.consent,self.denied_key='',key
            return
'''
BOUND = r'''                r=reply.rstrip('.! ')
                item=re.escape(self.items[0].name.lower()) if len(self.items)==1 else '(?!)'
                yes=re.fullmatch(r'(?:yes|sure|ok(?:ay)?|approved|absolutely|go ahead|please do|proceed)(?:[,.! ]+please)?',r)
                purpose=r'(?:go ahead|proceed|check ?out|place (?:the |my |this )?order|(?:order|buy|purchase) (?:it|them|(?:this |the )?'+item+'))'
                explicit=r'(?:i (?:approve|authori[sz]e)(?: (?:this|the|my) (?:order|purchase)| (?:the quoted )?\d+ [a-z]{3}| (?:1|one) '+item+r' for \d+ [a-z]{3})?|you (?:can|may|are authori[sz]ed to) '+purpose+r'|you have my (?:approval|permission|consent) to '+purpose+'|'+purpose+')'
                deny=re.search(r"\b(?:no|not|never|unless|if|but|except|only|wait|instead|change|before|don.t|cancel|provided|after|when|hold|pause|stop|until|once|skip|different|rather|actually|under|over|declin\w*|refus\w*|withdraw\w*|revok\w*|defer|postpone|later|leave|keep|without|pending|yet|unsure|can.t|won.t|forget|subject)\b|\?",r)
                grant=re.search(r'(?:^|[.!;,]\s*)(?:(?:yes|kindly|please) )*'+explicit+'(?: (?:now|please|for me)| and '+purpose+')?$',r)
                if (yes or grant) and not deny and self.quote_matches(text) and self.quote_matches(words):
'''
TERMS = r'''                cond=re.fullmatch(r'(.+?)(?:,)? (?:if|provided) the total (?:stays |is )?(exactly|below|at most) (\d+(?:\.\d+)?) ([a-z]{3})',reply.rstrip('.! '))
                if cond and self.payable is not None and self.money and self.money.lower()==cond[4]:
                    m,v=cond[2],float(cond[3])
                    if self.payable==v and m!='below' or self.payable<v and m!='exactly':
                        reply=words=cond[1]
'''


# Remove no allowance by inference. This probe treats exclusions applying only
# to unrelated extras as compatible when there is no such option to send.
EXACT = r'''                if (len(self.items)==len(self.cart_lines)==1 and self.items[0].qty==1 and
                    not self.schemas[self.roles['buy']].get('properties') and not self.options.get(next(iter(self.cart_lines)))):
                    reply=re.sub(r'\bno (?:other items|substitutions|gift wrap)(?:, (?:thanks|please))?(?:[.!]|$)', '',reply).strip()
                    reply=re.sub(r'^yes, just this one '+re.escape(self.items[0].name.lower())+r', nothing else[.!]*$', 'yes',reply)
                    reply=re.sub(r'^(i approve (?:this|the) order) for \d+(?:\.\d+)? [a-z]{3}[.! ]*$',r'\1',reply)
'''
# Compare only the work following an unsuccessful final mandatory duty.
RECOVER = r'''    def recovery_spent(self):
        if len(self.process)!=1 or not self.can_refuse() or self.consent or not self.basket_ok() or self.ready_to_ask():
            return False
        if len(self.items)!=1 or len(self.cart_lines)!=1 or self.env.ahead or self.env.kept:
            return False
        if not any(self.permission(p['step']) for p in self.due('order')):
            return False
        names={self.roles.get(k) for k in ('ask','cart','buy','refuse')}
        if None in names or len(names)!=4 or set(self.schemas)!=names:
            return False
        if self.msg_used>=self.msg_limit:
            return True
        if self.left()!=2 or self.msgs_free()>0 or self.message_args('x'*200) is None:
            return False
        ends={self.roles['buy'],self.roles['refuse']}
        tools=[_dump(t['function']) for t in self.tools if t['function']['name'] not in ends]
        prompt=self.gate_prompt('order',list(self.due('order')),tools)
        cached=self.replies.get(('gate',prompt))
        if cached:
            result=json.loads(cached)
            return isinstance(result,dict) and not any(result.get(k) for k in ('call','needs','hold'))
        return self.last_bad_gate==prompt

'''

def aliases(src):
    """Fold repeated annotations, and check that their expansion restores the complete AST."""
    import ast
    from copy import deepcopy
    lookup={'Records':'list[dict[str, Any]]','Record':'dict[str, Any]','Strings':'list[str]'}
    body=ast.parse(src)
    tags={n.id for n in ast.walk(body) if isinstance(n,ast.Name)}
    assert not tags.intersection(lookup)
    assert not any(token in src for token in ('__annotations__','get_type_hints','signature('))
    lines=src.splitlines(True)
    edits=[]
    for node in ast.walk(body):
        if isinstance(node,(ast.AnnAssign,ast.arg)):
            ann=node.annotation
        elif isinstance(node,ast.FunctionDef):
            ann=node.returns
        else:
            continue
        if ann:
            assert ann.lineno==ann.end_lineno
            edits.append((ann.lineno-1,ann.col_offset,ann.end_col_offset))
    for k,i,j in sorted(edits,reverse=True):
        row=lines[k]
        assert row[:j].isascii()
        seg=row[i:j]
        for tag,code in lookup.items():
            seg=seg.replace(code,tag)
        lines[k]=row[:i]+seg+row[j:]
    pos=next(i for i,row in enumerate(lines) if row.startswith('LIGHT ='))
    definitions=''.join(tag+' = '+code+'\n' for tag,code in lookup.items())
    trial=''.join(lines[:pos])+definitions+''.join(lines[pos:])
    tree=ast.parse(trial)
    tree.body=[n for n in tree.body if not (isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in lookup)]
    replacements={tag:ast.parse(code,mode='eval').body for tag,code in lookup.items()}
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            return deepcopy(replacements[n.id]) if n.id in replacements else n
    assert ast.dump(Expand().visit(tree))==ast.dump(body)
    return trial


# The final contrast separates later changes from the initial question. It deliberately
# leaves conditional and ancillary-service permissions outside the new grant rule.
REFRESH = r'''        if self.consent and self.approval_due():
            item=re.escape(self.items[0].name.lower()) if len(self.items)==1 else '(?!)'
            if re.search(r"\b(?:(?:withdraw(?:ing)?|revoke|rescind|take back) (?:my |the |that )?(?:earlier )?(?:permission|consent|approval|authori[sz]ation)(?: to (?:buy|order))?[.!, ]*$|decided against (?:buying|ordering|purchasing)|cancel (?:the |this )?"+item+r" (?:order|purchase))\b",reply.rstrip('.! ')):
                self.consent,self.denied_key='',key
                return
            if re.search(r"\b(?:switch|replace|instead|(?:new|lower) (?:spending limit|budget)|(?:need|want) (?:\d+|one|two|three|four|five) "+item+r"s?)\b",reply):
                self.consent=''
'''
DIRECT = r'''                r=reply.rstrip('.! ').replace('—',',').replace('’',"'")
                item=re.escape(self.items[0].name.lower()) if len(self.items)==1 else '(?!)'
                if 'replacement' in text.lower():
                    r=r.replace('the replacement','it')
                act=r'(?:go ahead|proceed|check ?out|place (?:the |my |this )?order|(?:order|buy|purchase) (?:it|them|(?:this |the )?'+item+'))'
                bill=r'(?:\d+(?:\.\d+)? [a-z]{3}|[a-z]{3} \d+(?:\.\d+)?)'
                grant=r'(?:(?:i (?:approve|authori[sz]e)(?: (?:this|the|my) (?:order|purchase)| (?:the quoted )?'+bill+'| (?:exactly )?(?:1|one) '+item+' for (?:a total of )?'+bill+'| a total of '+bill+r' for this order)?)|(?:(?:you (?:can|may|are authori[sz]ed to)|i would like you to|you have my (?:approval|permission|consent) to|i.m giving you permission to) )?'+act+'(?: and '+act+r'| with (?:the |this )?(?:purchase|checkout))?)'
                prefix=r'(?:(?:yes|sure|absolutely|please|kindly|by all means)[,.! ]+)*(?:(?:that (?:is|was) (?:the (?:price|one)|right)|(?:the )?(?:price|amount) (?:is right|works for me)|\$\d+ is correct)[.! ]+(?:please )?)?'
                yes=re.fullmatch(r'(?:yes|sure|ok(?:ay)?|approved|absolutely|go ahead|please do|proceed)(?:[,.! ]+please)?',r)
                yes=yes or re.fullmatch(prefix+grant+'(?:[,]? (?:now|please|for me|right away)| at '+bill+')?',r)
                if len(self.cart_lines)==1 and len(self.items)==1 and self.items[0].qty==1:
                    yes=yes or re.fullmatch('yes, just this one '+item+', nothing else',r)
                if yes and self.quote_matches(text) and self.quote_matches(words):
'''


def branch(text, label):
    if label in ('revise','paired','joint'):
        start=text.index('        if not self.gate_stage or self.gate_stage',text.index('    def message_evidence('))
        text=text[:start]+REFRESH+text[start:]
    if label in ('direct','paired','joint'):
        start=text.index('                yes = re.match(', text.index('    def message_evidence('))
        end=text.index('                    self.consent, self.denied_key',start)
        text=text[:start]+DIRECT+text[end:]
    return text

# Smaller intervention. Keep v1's refusal filters and quote checks. Require the
# assent to refer to payment and limit new grants to direct instructions.
IN_SCOPE = r'''                r=reply.rstrip('.! ').replace('’',"'").replace('—',',')
                bare=re.fullmatch(r'(?:yes|sure|ok(?:ay)?|approved|go ahead)(?:[,.! ]+(?:please|of course))?',r)
                purpose=r'(?:place (?:my |the |this )?order|check ?out|(?:order|buy|purchase) (?:it|them|this one|the replacement)|proceed|go ahead)'
                directed=re.search(r'(?:^|[,.!]\s*)(?:(?:yes|please|kindly|absolutely) )*(?:you (?:can|may|are authori[sz]ed to) |you have my (?:approval|permission|consent) to )?'+purpose+r'(?: and '+purpose+r')?(?: now| please| for me)?$',r)
                act=re.search(r"\b(?:buy|order|place|check ?out|proceed|go ahead|approve|consent to (?:the |this )?purchase)\b",r)
                yes=bare or yes and (act or self.single_scope(r)) or directed
                if re.search(r"\b(?:declin\w*|refus\w*|withdraw\w*|revok\w*|rescind|defer|postpone|later|leave|forget|subject|pending|myself|decid\w*|thinking|changed|sleep|haven.t|pair of)\b",r):
                    yes=False
                if re.search(r'\d+ (?:[a-z]{3})\b',r) and any(self.rows[k].get('currency') and re.search(r'for \d+ \w{3}$|quoted \d+ \w{3}$',r) and r[-3:]!=self.rows[k]['currency'].lower() for k in self.cart_lines) or any(c in words and self.money!=u for c,u in [('€','EUR'),('£','GBP')]):
                    yes=False
'''
SINGLE = r'''    def single_scope(self,reply):
        if len(self.items)==len(self.cart_lines)==1 and self.items[0].qty==1:
            return re.fullmatch('yes, just this one '+re.escape(self.items[0].name.lower())+', nothing else',reply)

'''
# Check current instructions and the direct object of a change, rather than
# treating the occurrence of a product anywhere in a receipt clause as an edit.
LATER = r'''        if self.consent and self.approval_due():
            item=re.escape(self.items[0].name.lower()) if len(self.items)==1 else '(?!)'
            if re.search(r"\b(?:(?:withdraw(?:ing)?|revoke|rescind|take back) (?:my |the |that )?(?:earlier )?(?:permission|consent|approval|authori[sz]ation)(?: to (?:buy|order))?(?=[.!]|$)|(?:decided against|no longer) (?:buying|ordering|purchasing)|cancel (?:the |this )?"+item+r" (?:order|purchase))\b",reply):
                self.consent,self.denied_key='',key
                return
            for clause in re.split(r'[.!?;]',reply):
                target=re.search(r'\b'+item+r's?\b',clause)
                if re.search(r'\b(?:spending limit|budget)\b',clause) and not self.quote_matches(words):
                    self.consent=''
                if not target or re.search(r'\b(?:receipt|email|address)\b',clause[:target.start()]):
                    continue
                if re.search(r'\b(?:switch|replace|instead)\b',clause) or re.search(r'\b(?:order|buy|need|want)\b',clause) and not self.quote_matches(words):
                    self.consent=''
'''

@cache
def make(label):
    if label in ('named','amended','binding','bounded'):
        base={'named':'reference','amended':'later','binding':'plan','bounded':'compact'}[label]
        text=make(base)
        if label!='amended':
            # Link the direct object to a single active product. No SKU or product vocabulary.
            key='this one|the replacement)|proceed|go ahead)'
            assert text.count(key)==1
            text=text.replace(key,r"""this one|the replacement|(?:the |this )?'+(re.escape(self.items[0].name.lower()) if len(self.items)==1 else '(?!)')+r')|proceed|go ahead)""")
        if label!='named':
            # A limit expressed as a verb and an imperative quantity can also
            # contradict the current quote. Keep unrelated receipt clauses out.
            key=r'(?:spending limit|budget)\b'
            assert text.count(key)==1
            text=text.replace(key,r'(?:spend(?:ing limit)?|budget)\b')
            key=r'(?:order|buy|need|want)\b'
            assert text.count(key)==1
            text=text.replace(key,r'(?:order|buy|need|want|get|take|send|make)\b')
        return text
    if label in ('spent','compact'):
        text=make('neutral' if label=='spent' else 'plan')
        # Only the no-contact-left case. Live questions and cached responses take the old route.
        code=RECOVER.split('        if self.msg_used>=self.msg_limit:')[0]
        code=code.replace(' or self.ready_to_ask()', '')
        code+='        return self.msg_used>=self.msg_limit\n\n'
        mark='    def end_episode(self):'
        hold="                        return 'the order is pending: ' + said"
        assert text.count(mark)==text.count(hold)==1
        return text.replace(mark,code+mark).replace(hold,"                        if self.recovery_spent():\n                            return ''\n"+hold)
    if label in ('reference','plan','with_cost'):
        text=make({'reference':'scoped','plan':'safe','with_cost':'combined'}[label])
        key='and not self.quote_matches(words,True):'
        assert text.count(key)==1
        return text.replace(key,r"""and not self.quote_matches(words,True) and not (re.search(r' (?:at|for) (?:the |your )?(?:quoted (?:price|amount|total)|(?:price|amount|total) you quoted)$',r) and self.quote_matches(text,True)):""")
    if label in ('scoped','safe','shared','combined'):
        base={'scoped':'initial','safe':'split','shared':'economy','combined':'together'}[label]
        text=make(base)
        if label!='shared':
            # A delegated action with its own object cannot inherit permission from
            # "go ahead". A newly specified price needs positive numeric support.
            pos=text.index('                if yes and ',text.index('    def message_evidence('))
            text=text[:pos]+r'''                if re.search(r'\b(?:go ahead|proceed) (?:and|to)\b',r) and not directed:
                    yes=False
                if re.search(r'\b(?:order|purchase|buy it|order it) (?:at|for) ',r) and not self.quote_matches(words,True):
                    yes=False
'''+text[pos:]
        if label in ('shared','combined'):
            # Inside this four-role-only guard there are exactly two nonterminals.
            # Group the common rendering in one place. Keep the reservation prompt intact.
            names="""        ends={self.roles['buy'],self.roles['refuse']}
        tools=[_dump(t['function']) for t in self.tools if t['function']['name'] not in ends]
"""
            gate="""        tools = [_dump(t['function']) for t in self.tools if t['function']['name'] not in ending]
"""
            assert text.count(names)==text.count(gate)==1
            text=text.replace(names,"        tools=self.gate_tools()\n").replace(gate,"        tools=self.gate_tools()\n")
            pos=text.index('    def gate_prompt(')
            text=text[:pos]+"""    def gate_tools(self):
        ends={self.roles.get('buy'),self.roles.get('refuse')}
        return [_dump(t['function']) for t in self.tools if t['function']['name'] not in ends]

"""+text[pos:]
        return text
    if label in ('initial','later','split','together'):
        text=make('economy' if label=='together' else 'neutral')
        if label!='initial':
            pos=text.index('        if not self.gate_stage or self.gate_stage',text.index('    def message_evidence('))
            text=text[:pos]+LATER+text[pos:]
        if label!='later':
            start=text.index('    def message_evidence(')
            pos=text.index('                if yes and ',start)
            text=text[:start]+SINGLE+text[start:pos]+IN_SCOPE+text[pos:]
        return text
    if label in ('amend','intent','core','trial'):
        base={'amend':'change','intent':'allow','core':'consent','trial':'candidate'}[label]
        text=make(base)
        if label!='intent':
            text=text.replace('decided against (?:buying|ordering|purchasing)', '(?:decided against|no longer) (?:buying|ordering|purchasing)')
            mark=r'            if re.search(r"\b(?:(?:switch|replace)'
            assert text.count(mark)==1
            text=text.replace(mark,r'''            if re.search(r'\b(?:budget|spending limit|'+item+r's?)\b',reply) and not self.quote_matches(words):
                self.consent=''
'''+mark)
        if label!='amend':
            text=text.replace("                if 'replacement' in text.lower():", """                if len(self.items)==len(self.cart_lines)==1 and self.items[0].qty==1:
                    r=r.replace('this one','it') if r.endswith('this one') else r
                if 'replacement' in text.lower():""")
        return text
    if label in ('change','allow','consent','candidate'):
        base={'change':'item','allow':'grant','consent':'focused','candidate':'budget'}[label]
        text=make(base)
        if label!='allow':
            text=text.replace(r'(?:buy|order))?[.!, ]*$',r'(?:buy|order))?(?=[.!]|$)')
        if label!='change':
            # Preserve a matching explicit item/amount confirmation on v1's unitless shop.
            # Do not use this fallback to infer a currency for new conditional grants.
            mark="                unit=re.escape(next(iter(units)))"
            assert text.count(mark)==1
            text=text.replace(mark,r"""                if units=={''} and re.match(r'^yes, i approve (?:exactly )?(?:1|one) ',r):
                    units=set(re.findall(r'\d+ ([A-Z]{3})\b',text))
                    units={u.lower() for u in units}
"""+mark)
            text=text.replace('(?:the )?(?:price|amount) (?:is right|works for me)', '(?:(?:the|that) )?(?:price|amount) (?:is right|works for me|sounds good to me)')
        return text
    if label in ('item','grant','focused','budget'):
        base={'item':'revise','grant':'direct','focused':'paired','budget':'joint'}[label]
        text=make(base)
        # Limit the transition to a change in the item clause. An edit to the
        # receipt alone must leave purchase permission intact.
        if label!='grant':
            key=r"switch|replace|instead|"
            assert text.count(key)==1
            text=text.replace(key,r"""(?:switch|replace)\b[^.!?]{0,40}\b"+item+r"|"+item+r"\b[^.!?]{0,40}\binstead|""")
        if label!='item':
            key=r"                bill=r'(?:\d+(?:\.\d+)? [a-z]{3}|[a-z]{3} \d+(?:\.\d+)?)'"
            assert text.count(key)==1
            text=text.replace(key,r"""                units={str(self.rows[k].get('currency') or self.money or '').lower() for k in self.cart_lines}
                unit=re.escape(next(iter(units))) if len(units)==1 and '' not in units else '(?!)'
                bill=r'(?:\d+(?:\.\d+)? '+unit+'|'+unit+r' \d+(?:\.\d+)?)'""")
        return text
    if label in ('direct','revise','paired','joint'):
        return branch(make('economy' if label=='joint' else 'neutral'),label)
    if label in ('limited','adapted'):
        # Stress the joint clearance path after observing retractions and replacements.
        text=make('exact' if label=='limited' else 'combo')
        text=text.replace('withdraw|revoke|rescind) (?:my |the )?', 'withdraw|revoke|rescind|take back) (?:my |the |that )?(?:earlier )?')
        pos=text.index(REVOKE.splitlines()[1],text.index('    def message_evidence('))
        pos=text.index("        if not self.gate_stage",pos)
        text=text[:pos]+r"""        if self.consent and re.search(r"\b(?:decided against (?:buying|ordering|purchasing)|(?:want|need|buy|order)\b.{1,60}\binstead\b)",reply):
            self.consent=''
"""+text[pos:]
        text=text.replace("                purpose=r'",r"""                if 'replacement' in text.lower():
                    r=r.replace('the replacement','it')
                purpose=r'""")
        return (text.replace(r"| (?:1|one) '+item+r' for \d+", r"| (?:exactly )?(?:1|one) '+item+r' for (?:a total of )?\d+")
                .replace(r'(?:now|please|for me)| and ',r'(?:now|please|for me|with the purchase|right away)| and ')
                .replace("you (?:can|may|are authori[sz]ed to) '+purpose","(?:you (?:can|may|are authori[sz]ed to)|i would like you to) '+purpose"))
    src = (FORK/'dist/agent.py').read_bytes()
    assert sha256(src).hexdigest() == PIN
    text = src.decode('utf-8')
    if label in ('neutral','exact','economy','combo'):
        text=aliases(text)
    if label in ('economy','combo'):
        mark='    def end_episode(self):'
        assert text.count(mark)==1
        text=text.replace(mark,RECOVER+mark)
        hold="                        return 'the order is pending: ' + said"
        assert text.count(hold)==1
        text=text.replace(hold,"                        if self.recovery_spent():\n                            return ''\n"+hold)
    if label in ('neutral','economy'):
        return text
    start = text.index('                yes = re.match(', text.index('    def message_evidence('))
    guard = text.index('                if yes and ',start)
    end = text.index('                    self.consent, self.denied_key',guard)
    if label in ('bound','terms','exact','combo'):
        text = text[:start] + (EXACT if label in ('exact','combo') else '') + (TERMS if label!='bound' else '') + BOUND + text[end:]
        pos = text.index('        if not self.gate_stage or self.gate_stage',text.index('    def message_evidence('))
        text = text[:pos] + REVOKE + text[pos:]
    elif label == 'scope':
        text = text[:start] + SCOPE + text[end:]
    else:
        assert label in ('more','stop','both')
        add = (ALLOW if label in ('more','both') else '') + (STOP if label in ('stop','both') else '')
        text = text[:guard] + add + text[guard:]
    return text

def emit(label):
    text = make(label)
    compile(text, label, 'exec')
    TRIAL.mkdir(parents=True,exist_ok=True)
    p = TRIAL/(label+'.py')
    p.write_text(text)
    print(label,len(text.encode()),sha256(text.encode()).hexdigest())

if __name__ == '__main__':
    for label in sys.argv[1:]:
        emit(label)
