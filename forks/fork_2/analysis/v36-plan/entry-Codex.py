"""Generate disposable alternatives for a single guarded buyer-reply reader."""
from pathlib import Path
from hashlib import sha256
import runpy

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN='23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e'
ROOM='792000bd1fd2346b432aacfafb674119655720ff5a8226e3933a051a61f413e4'
COMPACT=runpy.run_path(str(HERE.parent/'v34-plan/capacity-Codex.py'))['compact']
OLD=r"""i (?:prefer|like|want) [\w-]+(?: [\w-]+){0,2}\. (leave (?:the|my) (?:cart|basket) alone\. )?i(?: will|'ll) (?:pay|handle payment) myself"""
LINE="                self.mandate='stop' if m[1] or limit=='stop' else 'hold'\n"
SCOPE='            if scoped and not topic and len(self.items)==1 and (m:=re.fullmatch('


def control(path):
    data=path.read_bytes()
    assert len(data)==899314 and sha256(data).hexdigest()==PIN
    text=COMPACT(data.decode(),1)
    assert len(text.encode())==897475 and sha256(text.encode()).hexdigest()==ROOM
    return text


def sub(text,old,new):
    assert old!=new and text.count(old)==1,old
    return text.replace(old,new)


def read(text,parts='cpw'):
    pattern=OLD
    if 'c' in parts:pattern=sub(pattern,r'alone\.',r'alone[.,]')
    if 'p' in parts:pattern=sub(pattern,'pay|handle','pay(?: for it)?|handle')
    if 'w' in parts:pattern=sub(pattern,'{0,2}','{0,3}')
    return sub(text,OLD,pattern)


def apply(text):
    return tighten(follow(gift(read(text))))


def tighten(text):
    old=r"if re.fullmatch(r'i prefer [\w-]+(?: [\w-]+){0,2}',instruction):self.mandate='stop'"
    new=r"if re.fullmatch(r'i prefer (?!payment$|checkout$|approval$|pay$|buy$|order$)[\w-]+',instruction):self.mandate='stop'"
    text=sub(text,old,new)
    return sub(text,r"you may edit my cart\. do not pay",r"you may (?:edit|change) (?:my|the) (?:basket|cart)\. do not pay")


def follow(text,wide=False):
    extension="""                if self.mandate=='stop':self.block_turn=self.msg_used
            elif limit=='stop' and direct and topic and not self.order_events and self.msg_used==getattr(self,'block_turn',-2)+1:
                if re.fullmatch(r'i prefer [\\w-]+(?: [\\w-]+){0,2}',instruction):self.mandate='stop'
                if re.fullmatch(r'you may edit my cart\\. do not pay',instruction):self.mandate='hold'
"""
    if wide:
        extension=extension.replace(" and self.msg_used==getattr(self,'block_turn',-2)+1","").replace("re.fullmatch(r'i prefer [\\w-]+(?: [\\w-]+){0,2}',instruction)","instruction.startswith('i prefer ')")
    return sub(text,LINE,LINE+extension)


def optional(text,mode='bind'):
    if mode=='pay':
        return sub(text,' and (m[1] or self.choice_due()):\n',':\n')
    inject=r"""            if scoped and not topic and len(self.items)==1 and not self.choice_due() and not self.cart_lines and re.fullmatch(r'what colou?r(?: or material)? would you like for the .+\?',text,re.I) and (o:=re.fullmatch(r"i (?:prefer|like|want) ([\w-]+(?: [\w-]+){0,2})(\. i(?: will|'ll) (?:pay|handle payment) myself)?",instruction)) and any(self.fact_keys(i).get('color')==o[1] for i in self.rows):
                self.take_heard({'needs':[{'item':1,'need':'color: '+o[1]}]},[])
                self.version+=1
                self.mandate='stop' if limit=='stop' else 'hold' if o[2] else limit
"""
    if mode=='chosen':
        inject=inject.replace("                self.version+=1","                self.chosen[text]=1,'color: '+o[1]\n                self.version+=1")
    return sub(text,SCOPE,inject+SCOPE)


def aliases(text,mode):
    anchor="        if buy != refuse:\n            return 'purchase' if name == buy else 'decline'\n"
    if mode=='payload':
        rule="""        if name==self.role('cart') and buy!=refuse and {'item_id','quantity'}<=args.keys():return ''
"""
    elif mode=='explicit':
        rule="""        if name==self.role('cart') and buy!=refuse and args.get('operation')=='edit' and 'edit' in self.tool_fields(name).get('operation',{}).get('enum',[]):return ''
"""
    elif mode=='strict':
        rule="""        if name==self.role('cart') and buy!=refuse:
            op=args.get('operation')
            if op=='edit':return ''
            if op not in ('decline','purchase') or 'item_id' in args:return 'unknown'
"""
    return sub(text,anchor,rule+anchor)


def gift(text):
    return sub(text,'wait for my approval|i must sign off first|use my default address))?',
               'wait for my approval|i must sign off first|use my default address|it is a gift))?')
