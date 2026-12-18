"""Materialize only disposable experiments from the committed v24 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='233e12b603526ea23f27974d192220200b673d82'
PIN='46fe57fe01e443b1b27e7c4d71784e3656773b9d65799e6c6e65961af995b732'
LAB=Path('/tmp/oro-f4-v1/v25-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v24.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=892546,usable=7453)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('SPWEATBYURKNXGVDQH')
    if 'S' in arm or 'W' in arm:
        point="if (data['observation'].get('pending') is True or (quote:="
        rule=r"re.search(r'\bno longer (?:available|for sale)[.!]?$',str(next((v for k,v in data['observation'].items() if k in ('message','notice','status','error')),'')).strip(),re.I)"
        if 'W' in arm:rule="data['observation'].get('ok') is False"
        text=swap(text,point,"if (data['observation'].get('pending') is True or "+rule+"\n            or (quote:=")
    if 'P' in arm:
        # Keep the direct financial / omitted-message cohort isolated.
        for point in ["and self.permanent_stock_loss(o)):\n      self.stale_order=",
                      "if re.fullmatch(prefix+safe+r'[.!]?',note.lower()) and not re.search(r'\\b(?:may|exiting)\\b',note,re.I):\n          self.stale_order=",
                      "if re.fullmatch(prefix+blanket+r'[.!;] (?:'+exception+r'|'+close+r')[.!]?',note.lower()):\n          self.stale_order="]:
            text=swap(text,point,point+'self.pending_lines=')
        text=text.replace("elif self.required_payment_exit(data['observation']):self.stale_order=self.cart_lines.copy()","elif self.required_payment_exit(data['observation']):self.stale_order=self.pending_lines=self.cart_lines.copy()")
    if 'E' in arm:
        mark="        if (omitted and not getattr(self,'unknown_terms',False)"
        text=swap(text,mark,"""        if (data.get('step')=='3' and self.step==len(self.step_rows)+1==self.env.count==count+1==3
            and not getattr(self,'unknown_terms',False) and not getattr(self,'early_terms',())
            and self.consent and self.consent==self.order_key() and (self.payment_recorded(data['observation']) or self.permanent_stock_loss(data['observation']))):
          self.stale_order=self.pending_lines=self.cart_lines.copy()
"""+mark)
    if 'A' in arm or 'X' in arm or 'G' in arm:
        point=r"""and re.fullmatch(r'[a-z]{3,30}',actual[1] or '')
          and actual[1] not in ('yes','please','either','any') and not self.field_halt(words)
          and re.fullmatch(re.escape(actual[1])+r'(?:,? please)?[.!]?',words,re.I)"""
        alt=r"""and re.fullmatch(r'[a-z]{3,30}(?:[ -][a-z]{3,30})?',actual[1] or '')
          and actual[1] not in ('yes','please','either','any') and not self.field_halt(words)
          and re.fullmatch(r'(?:for '+re.escape(cat)+r', I (?:need|require|want) )?'+re.escape(actual[1])+r'(?:,? (?:please|thanks))?[.!]?',words,re.I)"""
        if 'X' in arm:
            alt=alt[:alt.index("and re.fullmatch(r'(?:for")]+"and re.search(re.escape(actual[1]),words,re.I)"
        if 'G' in arm:
            alt=alt.replace("and actual[1] not in ('yes','please','either','any')", """and not any(x in ('yes','please','either','any','thanks','buy','order','proceed','instead','defer','suspend','refuse','avoid','disregard','reject','disallow','cancelled') or self.field_halt(x) for x in re.split('[ -]',actual[1]))""")
        if 'D' in arm:
            assert 'G' in arm
            alt=swap(alt,"for x in re.split('[ -]',actual[1])","for x in re.split('[ -]',actual[1].removesuffix('-stop'))")
        text=swap(text,point,alt)
    if set(arm)&set('BYURKND'):
        point="          if (deferred and not self.named_terms and (not isinstance(reply,dict)"
        if 'U' in arm:
            text=swap(text,point,"          if deferred and not self.named_terms:self.waiting_field=True\n"+point)
        if 'Y' in arm:
            text=swap(text,point,"""          if (deferred and self.named_terms.get(cat)==term and isinstance(reply,dict) and len(reply)==1
              and re.fullmatch(r'\\s*yes[.!]?\\s*',str(next(iter(reply.values()))),re.I)):self.waiting_field=True
"""+point)
        p="or self.field_halt(answer) or re.fullmatch("
        rules=[]
        if 'B' in arm:rules.append("not answer.strip()")
        if 'R' in arm:rules.append(r"re.fullmatch(r'\s*[a-z]{3,30} instead[.!]?\s*',answer,re.I)")
        if 'K' in arm:rules.append(r"(re.fullmatch(r'\s*[a-z]{3,30}[.!]?\s*',answer,re.I) and answer.strip().rstrip('!.').casefold()!=next(iter(self.named_rows.values()))[1])")
        if 'N' in arm:rules.append(r"re.match(r'\s*(?:defer|suspend|refuse|disregard|avoid|do not|don.t|change|hold off|please cancel)\b',answer,re.I)")
        if 'D' in arm:
            rules.append(r"re.fullmatch(r'\s*(?:do nothing|buy now|yes,? please|maybe later)[.!]?\s*',answer,re.I)")
            rules.append(r"re.fullmatch(r'\s*for (?!'+re.escape(cat)+r', )[^,\n]+, I (?:need|require|want) [a-z -]+[.!]?\s*',answer,re.I)")
        if rules:text=swap(text,p,'or '+' or '.join(rules)+'\n              '+p)
    if 'Q' in arm:
        opening=r"re.match(r'\s*(?:which|what)\b',text,re.I)"
        if 'H' in arm:
            point="          self.field_answer(reply)"
            text=swap(text,point,point+r"""
          open_field=deferred and re.fullmatch(r'\s*(?:which|what)\s+[^.!?\n]{1,120}\s+(?:do you (?:need|require|want)|would you (?:like|prefer)|should (?:I|the \w+))\b[^.!?\n]{0,80}\?\s*',text,re.I)""")
            opening='open_field'
        if 'Y' in arm:text=swap(text,'deferred and self.named_terms.get(cat)==term','deferred and '+opening+' and self.named_terms.get(cat)==term')
        if 'D' in arm:
            point=r"re.fullmatch(r'\s*(?:do nothing|buy now|yes,? please|maybe later)[.!]?\s*',answer,re.I)"
            text=swap(text,point,r"re.fullmatch(r'\s*(?:do nothing|buy now|maybe later)[.!]?\s*',answer,re.I) or "+opening+r" and re.fullmatch(r'\s*yes,? please[.!]?\s*',answer,re.I)")
        if 'K' in arm:
            point="answer.strip().rstrip('!.').casefold()!=next(iter(self.named_rows.values()))[1]"
            text=swap(text,point,opening+" and answer.strip().rstrip('!.').casefold() not in ('thanks','please','okay','sure','fine','agreed',next(iter(self.named_rows.values()))[1])")
    if 'T' in arm or 'V' in arm:
        text=swap(text,"'magenta':('pink','red','purple')}","'magenta':('pink','red','purple'),'lilac':('purple','pink'),'lavender':('purple','pink','blue'),'peach':('pink','orange','yellow')}")
        if 'V' in arm:text=swap(text,"if listed_tone in known and offered_tone in known and listed_tone!=offered_tone:break","if listed_tone!=offered_tone:break")
    return text


def write(arm,folder=None):
    folder=LAB if folder is None else folder
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/(arm+'.py')
    text=variant(arm)
    assert c.info(text)['usable']>=0
    compile(text,'agent.py','exec')
    if not file.exists() or file.read_bytes()!=text.encode():
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as t:
            t.write(text.encode())
        Path(t.name).replace(file)
    return file


if __name__=='__main__':
    print(json.dumps({arm:c.info(write(arm).read_text()) for arm in sys.argv[1:]},sort_keys=True,indent=2))
