"""Build disposable v7 candidates from committed v6. No writes to the fork."""
import ast
from functools import cache
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tokenize

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
ROOT=FORK.parents[1]
TMP=Path('/tmp/oro-f4-v1/v7-plan')
BUILD='adece856652369a72edc26d601be88638ed59f14'
SOURCE='e61fb577e7511a98628d58ab822d47d75eb91d72'
PIN='4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906'
FROZEN='6f59d3ada1fa65214882063718fafd5d7230d484'
V5='36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e'
V0='050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f'
sys.path[:0]=[str(HERE),str(HERE.parent/'v6-plan')]
import layout

def read(p):
    return json.loads(p.read_bytes())

def git(commit,file):
    return subprocess.check_output(['git','show',commit+':forks/fork_4/'+file],cwd=ROOT)

def info(s):
    raw=s.encode()
    return dict(sha256=sha256(raw).hexdigest(),bytes=len(raw),usable=899999-len(raw))

@cache
def control():
    assert __debug__
    src=git(BUILD,'agent.py')
    assert len(src)==899982 and sha256(src).hexdigest()==PIN
    assert git(SOURCE,'agent.py')==git(BUILD,'dist/agent.py')==src
    for v,commit,pin in [('v5',FROZEN,V5),('v0',BUILD,V0)]:
        path='agent_'+v+'.py'
        b=git(commit,path)
        assert sha256(b).hexdigest()==pin and b==(FORK/path).read_bytes()
    return src.decode('utf-8')

def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)

@cache
def space(depth=1):
    """Only token-adjacent spaces in typed signatures and simple literal assignments."""
    s=control()
    lines=s.splitlines(keepends=True)
    typed={n.lineno for n in ast.walk(ast.parse(s)) if isinstance(n,ast.FunctionDef) and n.returns}
    edits={}
    for t in tokenize.generate_tokens(io.StringIO(s).readline):
        i,j=t.start
        if t.type!=tokenize.OP:
            continue
        line=lines[i-1]
        if i in typed and t.string in (',',':','|','->'):
            cols=[t.end[1]]+([j-1] if t.string in ('|','->') else [])
        elif depth>1 and t.string=='=' and line[j+1:].strip() in ('None','False','True','0','[]','{}',"''",'set()'):
            cols=[j-1,j+1]
        else:
            continue
        for c in cols:
            if line[c:c+1]==' ':
                edits.setdefault(i-1,set()).add(c)
    for i,cols in edits.items():
        lines[i]=''.join(x for j,x in enumerate(lines[i]) if j not in cols)
    return ''.join(lines)

# Separate the directive, the economic bound and the scope of any exclusions.
START=r'''    def limited(self,reply,question):
        text=reply.strip().lower()
        amount=r'([0-9]{1,9}(?:\.[0-9]{1,2})?) ([a-z]{3})'
'''
BOUNDS=r'''        bound=re.fullmatch(r'(?:yes,? )?(?:(?:you may )?(?:buy|order|purchase) it|i authori[sz]e checkout),? (?:if|provided|as long as) ((?:the total (?:is|stays)|it costs) (?:below|less than|at most)|the total does not exceed) '+amount+r'[.!]?',text)
'''
SCOPES=r'''        scope=re.fullmatch(r'(?:no other items(?:, (?:please|thanks))?[.!] (?:go ahead and )?(?:buy|order|purchase) this '+item+r'|i approve the order for '+amount+r'[.!] no substitutions)[.!]?',text)
'''
WRAP=r'''        gift=re.fullmatch(r'(?:yes,? )?(?:buy|purchase|order) this '+item+r'[.!] no gift wrap(?:, please)?[.!]?',text)
'''
RECEIPT=r'''        receipt=re.fullmatch(r'i approve (?:this|the) (?:purchase|order)[.!] there is no need to send a receipt[.!]?',text)
'''
PROOF=r'''        if not (self.msg_used==self.msg_limit==1 and len(self.process)==1 and self.process[0].get('messages')==1 and self.process[0].get('reply') is True and re.fullmatch(ORDER_PERMISSION,self.process[0]['step'],re.I) and 1==len(self.items)==len(self.cart_lines)==self.items[0].qty):return False
        it=self.items[0]
        if not self.direct_order(it) or it.musts or it.told or self.stopped() or not self.buy_tool or self.buy_tool==self.roles.get('refuse') or self.schemas[self.buy_tool].get('properties') or any(t[3]==self.buy_tool for t in self.step_rows):return False
        i,n=next(iter(self.cart_lines.items()))
        row=self.rows.get(i,{})
        q=re.fullmatch(r'(?:may|can|should) i (?:place (?:this|the) order for|buy|order) (?:one|1|this) '+re.escape(it.name.lower())+r' (?:at|for) '+amount+r'\?',question.lower().strip())
        if not q or n!=1 or self.options.get(i) or str(row.get('title','')).lower()!=it.name.lower() or set(row)-{'sku','title','category','price','stock','currency'}:return False
        v,u=float(q[1]),q[2].upper()
        if not (v>0 and v==self.cart_total()==self.payable and self.money==row.get('currency')==u and getattr(self,'cart_seen_at',None)==self.step-1 and self.cart_view==dict(ok=True,cart=[dict(sku=i,qty=1)],currency=u,total=v) and self.cart_view['ok'] is True and type(self.cart_view['cart'][0]['qty']) is int):return False
'''
CHECK_LIMIT=r'''        if bound and (bound[3]!=q[2] or not (v<float(bound[2]) if bound[1].endswith(('below','less than')) else v<=float(bound[2]))):return False
'''
CHECK_SCOPE=r'''        if scope and scope[1] and (float(scope[1])!=v or scope[2]!=q[2]):return False
'''
END=r'''        self._once=True
        return True

'''
VIEW="self.view==dict(query=self.request,max_steps=self.max_steps,tools=self.tools,opening=dict(results=[row]))"
AUTH=r'''        if not (self.simple_view(row) and row.get('sku')==i and type(row.get('stock')) is int and row['stock']>0 and type(row.get('price')) in (int,float) and row['price']==v):return False
        if [t[3] for t in self.step_rows]!=[self.cart_tool,self.ask_tool] or not re.fullmatch(r'[a-z]+(?:[ -][a-z]+){0,3}',it.name,re.I):return False
        if not re.fullmatch(r'(?:ask|contact|message)(?:_(?:the_)?(?:buyer|customer|shopper|user))?',self.ask_tool) or not re.fullmatch(r'(?:pay|purchase|buy|order|checkout|place_order|check_out)(?:_(?:cart|now|basket|order))?',self.buy_tool):return False
        if type(self.cart_view['total']) not in (int,float) or self.schemas[self.buy_tool].get('additionalProperties') is not False:return False
'''

def permit(s,arm):
    if not set(arm)&set('BNGR'):
        return s
    body=START
    if 'N' in arm or 'G' in arm:
        body+="        if len(self.items)!=1:return False\n        item=re.escape(self.items[0].name.lower())\n"
    parts={'B':('bound',BOUNDS),'N':('scope',SCOPES),'G':('gift',WRAP),'R':('receipt',RECEIPT)}
    names=[]
    for k,(name,code) in parts.items():
        if k in arm:
            body+=code
            names.append(name)
    body+="        if not ("+' or '.join(names)+"):return False\n"+PROOF
    if 'B' in arm:
        body+=CHECK_LIMIT
    if 'N' in arm:
        body+=CHECK_SCOPE
    if 'A' in arm:
        body="    def simple_view(self,row):\n        return "+VIEW+"\n\n"+body+AUTH
    body+=END
    gate="    def grants(self,reply,question,plain=False):\n"
    return once(s,gate,body+gate+"        if plain and self.limited(reply,question):return True\n")

def strict(s):
    # The old grant path always runs first. Only the new permission needs both
    # responses to have the plain store envelope and the cart edit directly before the ask.
    s=once(s,"        if plain and self.limited(reply,question):return True\n","")
    s=once(s,"    def message_evidence(self, text, obs):","    def message_evidence(self, text, obs, direct=False):")
    s=once(s,"                self.message_evidence(text, data.get('observation'))",
        "                self.message_evidence(text,data.get('observation'),self.direct_result(data))")
    s=once(s,"                data['observation'] = self.unspelled(name, data.get('observation'))",
        "                if name==edit:self.direct_edit=self.direct_result(data)\n                data['observation'] = self.unspelled(name, data.get('observation'))")
    s=once(s,"    def limited(self,reply,question):",
        """    def direct_result(self,data):
        return set(data)=={'step','observation','finished'} and type(data['step']) is int and data['finished'] is False

    def limited(self,reply,question):""")
    s=once(s,"if self.grants(words,text,obs==dict(reply=words)):",
        "if self.grants(words,text,obs==dict(reply=words)) or direct and obs==dict(reply=words) and self.limited(words,text):")
    s=once(s,"        return "+VIEW,
        "        return not set(self.env.binding)-{'session_id'} and "+VIEW)
    s=once(s,'        if not (self.simple_view(row)',
        """        if not getattr(self,'direct_edit',False) or self.step!=2 or len(self.tools)!=4 or self.cart_tool not in ('set_bag','set_cart','set_line','set_quantity','update_cart'):return False
        if self.schemas[self.cart_tool].get('properties')!=dict(sku=dict(type='string'),qty=dict(type='integer')) or self.schemas[self.ask_tool].get('properties')!=dict(message=dict(type='string')):return False
        if not (self.simple_view(row)""")
    return s

@cache
def trial(arm):
    if arm=='v6':
        return control()
    assert set(arm)<=set('STBNGRCAKLQ')
    s=space(2) if 'T' in arm else space() if 'S' in arm else control()
    s=permit(s,arm)
    if 'K' in arm:
        s=strict(s)
    if 'L' in arm:
        s=once(s,"if not getattr(self,'direct_edit',False)", "if self.left()<2 or not getattr(self,'direct_edit',False)")
    if 'C' in arm or 'Q' in arm:
        import runpy
        s=runpy.run_path(str(HERE/'choice/trial.py'))['sequence' if 'Q' in arm else 'apply'](s)
    return s

def write(arm,folder=TMP):
    s=trial(arm)
    compile(s,'agent.py','exec')
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/(arm+'.py')
    assert path.resolve().is_relative_to(TMP.resolve())
    path.write_text(s)
    assert path.read_text()==s
    return path

if __name__=='__main__':
    for arm in sys.argv[1:]:
        p=write(arm)
        print(arm,info(p.read_text()),flush=True)
