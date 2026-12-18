"""Materialize only disposable experiments from the committed v25 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='ba25b487e372a8214c0838ae59dddecc02f5d8c4'
PIN='8bdbb4252171f1872ecef344d0fb966f00dd73cf672fd3d2d63a3775ab3dd588'
LAB=Path('/tmp/oro-f4-v1/v26-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v25.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=894334,usable=5665)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('ACRBVQHLPMTXDFEWKJISUNZG')
    # A and C compare disagreement with a short explicit veto. R rejects replay alone.
    if 'A' in arm or 'C' in arm or 'K' in arm or 'N' in arm:
        mark="        if ((not hasattr(self,'confirming_key')"
        condition=r"""        if (isinstance(obs,dict) and any(k in ('value','reply','answer','response') and isinstance(v,str)
            and v.strip().casefold()!=words.strip().casefold()"""
        if 'C' in arm:condition+=r""" and re.fullmatch(r'\s*(?:no|nope|wait|stop|hold off|please wait|reject|decline|do not order)[.!]?\s*',v,re.I)"""
        if 'K' in arm:condition+=r""" and re.match(r'\s*(?:(?:please )?(?:wait|stop|hold off|reject|decline|do not order|do not proceed)\b|no(?:pe)?(?:[.!]?\s*$|[,!]\s*(?:please )?(?:do not|don[\'’]t|stop|cancel)\b))',v,re.I)"""
        if 'N' in arm:condition+=r"""
            and re.fullmatch(r"\s*(?:no(?:pe)?|(?:no[,!] )?(?:please )?(?:wait(?: a minute)?|stop|hold off|reject|decline|do not(?: order| proceed)?|don['’]t|cancel (?:this |the |my )?order))[.!]?\s*",v,re.I)"""
        condition+="""
            for k,v in obs.items())):
          self.consent,self.denied_key='',key
          return
"""
        text=swap(text,mark,condition+mark)
    if 'J' in arm:
        assert 'K' in arm or 'N' in arm
        text=swap(text,"if (isinstance(obs,dict) and any(k in ('value','reply','answer','response')",
                  "if (not hasattr(self,'confirming_key') and not self.gate_due('end') and isinstance(obs,dict) and any(k in ('value','reply','answer','response')")
    if 'Z' in arm:
        assert 'N' in arm
        text=swap(text,'(?:no(?:pe)?|(?:no[,!] )?',r'(?:wait for my confirmation|i revoke my approval|no(?:pe)?|(?:no[,!] )?')
    if 'G' in arm:
        mark="        if ((not hasattr(self,'confirming_key')"
        text=swap(text,mark,"""        if (not hasattr(self,'confirming_key') and not self.gate_due('end') and len(self.cart_lines)==1
            and isinstance(obs,dict) and isinstance(obs.get('reply'),str)
            and (sku:=next(iter(self.cart_lines))) and (
                set(obs)=={'reply','event'} and isinstance(e:=obs['event'],dict) and set(e)=={'sku','stock'}
                and e['sku']==sku and type(e['stock']) is int and e['stock']==0
                or set(obs)=={'reply','sku','price'} and obs['sku']==sku and type(obs['price']) in (int,float)
                and type(old:=self.basket_price(sku)) in (int,float) and obs['price']>old)):
          self.consent,self.denied_key='',key
          return
"""+mark)
    if 'R' in arm:
        mark="        if self.field_terms():\n          current="
        text=swap(text,mark,"""        if data.get('replayed') is True and self.order_question(text):self.consent=''
"""+mark)
    # A delivered order reuses the already strict same-key edit reader.
    if 'D' in arm:
        point="""          elif self.permanent_stock_loss(data['observation']):
            self.stale_order=self.cart_lines.copy()
          elif self.required_payment_exit(data['observation']):
            self.stale_order=self.cart_lines.copy()"""
        text=swap(text,point,"""          elif self.permanent_stock_loss(data['observation']) or self.required_payment_exit(data['observation']):
            self.stale_order=self.cart_lines.copy()
            self.paid_delivery=self.step,self.consent""")
    if 'S' in arm:
        point="""          elif self.permanent_stock_loss(data['observation']):
            self.stale_order=self.cart_lines.copy()"""
        text=swap(text,point,point+"""
            self.paid_delivery=self.step,self.consent""")
    if 'F' in arm or 'U' in arm:
        point="      if len(self.tools)==4 and name in (edit,ask) and len(self.step_rows)<2:"
        text=swap(text,point,"""      if (name==buy and order and data and set(data)=={'step','observation','finished','replayed'}
          and data['replayed'] is True and data['finished'] is False and type(data['step']) is int
          and self.step==data['step']==self.env.count==len(self.step_rows)+1==count+1==3 and getattr(self,'checkout_step',0)==2
          and self.consent and self.consent==self.order_key() and self.msg_used==self.msg_limit==1
          and (self.payment_recorded(data['observation']) or self.permanent_stock_loss(data['observation']) or self.required_payment_exit(data['observation']))):
        self.stale_order=self.pending_lines=self.cart_lines.copy()
        self.pending_key=self.consent
"""+point)
    if 'U' in arm:
        text=swap(text,"(self.payment_recorded(data['observation']) or self.permanent_stock_loss(data['observation']) or self.required_payment_exit(data['observation']))):",
                       "self.permanent_stock_loss(data['observation'])):")
    if 'E' in arm:
        mark="        if (omitted and not getattr(self,'unknown_terms',False)"
        text=swap(text,mark,"""        if (data.get('step')=='3' and self.step==len(self.step_rows)+1==self.env.count==count+1==3
            and not getattr(self,'unknown_terms',False) and not getattr(self,'early_terms',())
            and self.consent and self.consent==self.order_key() and (self.payment_recorded(data['observation']) or self.permanent_stock_loss(data['observation']))):
          self.stale_order=self.pending_lines=self.cart_lines.copy()
"""+mark)
    if 'W' in arm:
        text=swap(text,r"\bno longer (?:available|for sale)[.!]?$",r"\b(?:no longer (?:available|for sale)|discontinued)[.!]?$")
    if 'Q' in arm:
        point=r"open_field=deferred and re.fullmatch(r'\s*(?:which|what)"
        text=swap(text,point,r"""open_field=deferred and (re.fullmatch(r'\s*'+re.escape(term[0])+r' preference\?\s*',text,re.I) or re.fullmatch(r'\s*(?:for [^,.!?\n]{1,60},\s+)?(?:which|what)""")
        text=swap(text,r"{0,80}\?\s*',text,re.I)",r"{0,80}\?\s*',text,re.I))")
        text=swap(text,"do you (?:need|require|want)|would you (?:like|prefer)","do you (?:need|require|want|prefer)|would you (?:like|prefer)")
    if 'H' in arm:
        text=swap(text,"or not answer.strip() or re.fullmatch(",r"""or re.match(r'\s*please (?:hold off|wait|stop|pause)\b',answer,re.I)
              or re.search(r'\b(?:as long as|provided that|on condition that)\b',answer,re.I)
              or not answer.strip() or re.fullmatch(""")
    if 'B' in arm or 'L' in arm:
        text=swap(text,"and open_field and answer.strip().rstrip('!.').casefold()", "and answer.strip().rstrip('!.').casefold()")
        if 'L' in arm:
            text=swap(text,"'fine','agreed',next(iter(self.named_rows.values()))","'fine','agreed','correct','absolutely','perfect','great','right','certainly','yep','ok','good','exactly',next(iter(self.named_rows.values()))")
    if 'P' in arm:
        point='          if (deferred and open_field and self.named_terms.get(cat)==term'
        text=swap(text,point,r"""          if (deferred and (proposal:=re.fullmatch(r'\s*(?:would|do) you (?:prefer|like|want) (?:a |an )?([a-z]{3,30})(?: or ([a-z]{3,30}))? '+re.escape(term[0])+r'\?\s*',text,re.I))
              and (proposal[2] or proposal[1].casefold()!=next(iter(self.named_rows.values()))[1])):open_field=True
"""+point)
    if 'I' in arm:
        assert 'Q' in arm and 'P' in arm
        text=swap(text,"proposal[1].casefold()!=next(iter(self.named_rows.values()))[1]",
                  "term[0].casefold()=='fabric' and proposal[1].casefold() in ('cotton','polyester','silk','rayon','linen','denim','velvet','tweed','wool','nylon','hemp','leather') and proposal[1].casefold()!=next(iter(self.named_rows.values()))[1]")
        marker='          open_field=deferred and (re.fullmatch'
        line=next(l for l in base().splitlines() if l.startswith('          open_field=deferred'))
        text=swap(text,marker,line+"\n          need_value=deferred and (re.fullmatch")
        text=swap(text,":open_field=True",":need_value=True")
        text=swap(text,"if (deferred and open_field and self.named_terms.get(cat)==term","if (deferred and need_value and self.named_terms.get(cat)==term")
        text=swap(text,r"or open_field and re.fullmatch(r'\s*yes,?",r"or need_value and re.fullmatch(r'\s*yes,?")
    if 'X' in arm:
        text=swap(text,"and open_field and answer.strip().rstrip('!.').casefold()", """and (open_field or term[0].casefold()=='fabric'
              and answer.strip().rstrip('!.').casefold() in ('cotton','polyester','silk','rayon','linen','denim','velvet','tweed','wool','nylon','hemp','leather')) and answer.strip().rstrip('!.').casefold()""")
    if 'I' in arm or 'X' in arm:
        vocabulary="('cotton','polyester','silk','rayon','linen','denim','velvet','tweed','wool','nylon','hemp','leather')"
        text=text.replace(vocabulary,'fabrics')
        marker="          open_field=deferred and re.fullmatch"
        text=swap(text,marker,"          fabrics="+vocabulary+"\n"+marker)
        if 'I' in arm:
            expanded=next(l for l in text.splitlines() if l.startswith('          need_value=deferred'))
            text=swap(text,expanded,r"""          need_value=open_field or deferred and (re.fullmatch(r'\s*'+re.escape(term[0])+r' preference\?\s*',text,re.I)
              or re.fullmatch(r'\s*(?:for [^,.!?\n]{1,60},\s+)?(?:which|what) '+re.escape(term[0])+r' (?:do you (?:need|require|want|prefer)|would you (?:like|prefer))\?\s*',text,re.I))""")
    if 'M' in arm or 'T' in arm or 'V' in arm:
        point="            if listed_tone in known and offered_tone in known and listed_tone!=offered_tone:break"
        if 'V' in arm:text=swap(text,point,"            if listed_tone!=offered_tone:break")
        elif 'M' in arm:
            text=swap(text,"'peach':('pink','orange','yellow')}","'peach':('pink','orange','yellow'),'maroon':('brown','red','purple'),'coral':('orange','red','pink')}")
        else:
            text=swap(text,point,point+"""
            if offered_tone in ('maroon','coral') and listed_tone in ('green','blue','yellow','white','black'):break""")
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
