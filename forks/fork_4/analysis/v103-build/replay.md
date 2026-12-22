# Replaying fork_4 v103

Use a disposable checkout of the build record. Start at the private repository root with assertions enabled, no credentials and ample local scratch space. The pinned earlier cells supply the simulated environment and fixed labels. Nothing here sends an order or uses a live inference API. Never run the archival cell over an existing record.

The working source is 01155148b2da5855557d0142860e6d39924ba6b9. The intermediate 12224f7d309f125b435245e35d27b84507d29298 is an adverse control only. The version is identified by the digest in the verification record, independent of the current working branch. Read the source and artifact size first. Use the existing independent builder twice and scan both files. The original run overlaps local workers, memoizes immutable Git blobs, and waits for both gates. Peer counts can grow with the checkout.

```bash
set -eu
F=forks/fork_4
D=$F/analysis/v103-build
Q=/tmp/oro-f4-v1
mkdir -p "$Q/v103-build/log" "$D/out"
test "$(wc -c < "$F/agent.py")" -lt 900000
python3 -IB - <<'BUILD'
from pathlib import Path
import sys,os,ast,json,hashlib,io,csv,lzma,re,itertools,functools,collections,subprocess
from collections import Counter,defaultdict
F=Path('forks/fork_4');L=F/'analysis'
study=L/'v103-reassessment'
repo='9988e4f09a9a236132ded74baea2993e556e3a6b'
d=L/'v103-build'
work=Path('/tmp/oro-f4-v1/v103-build')
work.mkdir(parents=True,exist_ok=True)
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
original=blob(repo,F/'agent_v102.py')
assert digest(original)=='a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f'and (F/'agent_v102.py').read_bytes()==original
def rows(b):return list(csv.DictReader(io.StringIO(b.decode())))
def text(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
file=blob(repo,study/'replay.md')
lab=cells(file)
previous=json.loads(blob(repo,study/'out/verified.json'))
assert digest(file)==previous['recipe']
def witness(k):
    x=k if k in previous['files']else k+'.xz';data=(study/'out'/x).read_bytes()
    assert digest(data)==previous['files'][x]
    return lzma.decompress(data)if x.endswith('.xz')else data

source_hash='9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44'
assert digest((F/'agent.py').read_bytes())==source_hash
s=blob('3ac222356',L/'v94-build/replay.md').decode()
block=s.split("program=$(cat <<'BUILDER'\n",1)[1].split('\nBUILDER',1)[0].replace('v94-build','v103-build').replace('22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da',source_hash)
block=block.replace('/tmp/oro-f4-v1/v103-build','/tmp/oro-f4-v1/v103-build/final')
for label in ['build','freeze']:
    print('start',label,flush=True)
    with (work/'log'/('final-'+label)).open('wb')as f:
        subprocess.run([sys.executable,'-IB','-c',block,label],check=True,stdout=f,stderr=subprocess.STDOUT)
    print(label,'OK',flush=True)
BUILD
for side in source distribution; do
    path="$F/agent.py"
    if test "$side" = distribution; then path="$F/dist/agent.py"; fi
    python3 -IB "$F/analysis/v1-build/originality.py" "$path" --workers 2 --cache "$Q/v6-peer" > "$D/out/origin-$side.json"
done
python3 -IB - <<'REPLAY'
from pathlib import Path
import sys,subprocess,re
root=Path('forks/fork_4')
doc=(root/'analysis/v103-build/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
def run(name,*args):
    subprocess.run([sys.executable,'-IB','-',*args],input=(parts['common']+'\n'+parts[name]).encode(),check=True)
work=Path('/tmp/oro-f4-v1/v103-build')
(work/'log').mkdir(parents=True,exist_ok=True)
panels='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
tag='PGRDSBCAJMKHFN'
run('generate')
assert (work/(tag+'.py')).read_bytes()==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
for p in panels:run('panel',p,*'V PGRD B S C PGRDSBC PGRDSBCJ PGRDSBCAKMJ PGRDSBCAJMKH PGRDSBCAJMKHF'.split())
run('panel','independent','V',tag,'PGRDSBCN','RN')
for job in 'history front authorization requirements wire actions retry intervene partition receipts catalog ingress funds ranking questions freshness'.split():run('probe',job,tag,'V')
for side in ('source','distribution'):run('new_cases',side)
run('inventory','mapping',*'PGRDSBCAJMKHFN PGRDSBCAJMKHF PGRDSBCN RN PGRDSBC PGRD B S C M K P G R D'.split())
run('structure',str(root/'agent.py'))
for job in panels:run('profile',job,'V',tag)
run('pack')
run('aggregate')
run('timing')
run('verify')
REPLAY
```

The serial recipe below retains the original control for every keyed comparison. The first unpaired exploration did not satisfy several historical panel assertions. Its incomplete groups are excluded. The paired physical runs rerun all 18 groups. Fixture-local V means the loaded file in each isolated directory. The control prefix in the published files selects v102. The legacy freshness experiment has its own separate intervention labels. Compressed tables use XZ. The map summary omits redundant textual diffs. The graph reuses verified unchanged ownership and rebuilds new scopes, sites, runtime method resolution, direct field events, call paths and first-occurrence profiles.

### common

```python
from pathlib import Path
import sys,os,ast,json,hashlib,io,csv,lzma,re,itertools,functools,collections,subprocess
from collections import Counter,defaultdict
F=Path('forks/fork_4');L=F/'analysis'
study=L/'v103-reassessment'
repo='9988e4f09a9a236132ded74baea2993e556e3a6b'
d=L/'v103-build'
work=Path('/tmp/oro-f4-v1/v103-build')
work.mkdir(parents=True,exist_ok=True)
def blob(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def digest(b):return hashlib.sha256(b).hexdigest()
original=blob(repo,F/'agent_v102.py')
assert digest(original)=='a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f'and (F/'agent_v102.py').read_bytes()==original
def rows(b):return list(csv.DictReader(io.StringIO(b.decode())))
def text(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
def cells(b):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",b.decode(),re.S|re.M))
file=blob(repo,study/'replay.md')
lab=cells(file)
previous=json.loads(blob(repo,study/'out/verified.json'))
assert digest(file)==previous['recipe']
def witness(k):
    x=k if k in previous['files']else k+'.xz';data=(study/'out'/x).read_bytes()
    assert digest(data)==previous['files'][x]
    return lzma.decompress(data)if x.endswith('.xz')else data

```

### generate

```python
import tokenize
def compact(data):
    lines=data.decode().splitlines(True)
    fixed={r for t in tokenize.tokenize(io.BytesIO(data).readline)if t.type==tokenize.STRING for r in range(t.start[0]+1,t.end[0]+1)}
    for i,x in enumerate(lines,1):
        if i not in fixed:
            n=len(x)-len(x.lstrip(' '))
            lines[i-1]=x[max(0,(n-4)//2):]
    z=''.join(lines).encode()
    assert ast.dump(ast.parse(z))==ast.dump(ast.parse(data))
    return z
def change(arm):
    s=original.decode()
    def fix(a,b):
        nonlocal s
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    if 'P'in arm:
        fix("    self.plain_prefix=self.checkout_step=0","""    self.order_outstanding=False
    self.retry_order=None
    self.plain_prefix=self.checkout_step=0""")
        fix("    if name==ed and not self.gate_stage", """    if self.order_outstanding and (name==ed or name==buy and self.is_buy(name,args)):
      return self.blocked('order outcome unresolved')
    if name==ed and not self.gate_stage""")
        fix("      d=self.env.call(name,args)", """      if name==buy and od:
        scope=name,_dump(args),self.approval_scope(''),self.cart_total()
        if self.retry_order is not None and self.retry_order!=scope:return self.blocked('order changed')
        sending=self.step+1
        self.order_outstanding=True
      d=self.env.call(name,args)
      if (name==buy and od and self.retry_order is None and type(d)is dict
      and (self.direct_result(d)or self.wire_reply(d)) and d['step']==sending==self.step==self.env.count
      and type(o:=d.get('observation'))is dict and set(o)=={'ok','charged','accepted','retry_allowed'}
      and o['ok']is o['charged']is o['accepted']is False and o['retry_allowed']is True):
        self.retry_order=scope
        self.order_outstanding=False""")
        fix("  def hold_payment(self):","  def hold_payment(self):\n    self.order_outstanding=True")
    if 'G'in arm:
        fix("        self.consent=''\n        return self.blocked('order not verified')","        self.consent=''\n        self.cart_only=getattr(self,'cart_only',False)\n        return self.blocked('order not verified')")
        fix("'aisle_name','currency',self.id_key,'variant'","'aisle_name','currency',self.id_key,'variant','offer_id','seller_id','color','material','size','finish'")
        fix("and rx('(?:may i place|do you approve) this order(?: now)?[?]',text,re.I)",r"""and rx(r'(?:the order totals \d{1,9}(?:\.\d{1,2})? [a-z]{3}\. )?(?:may i place|do you approve) this order(?: now)?[?]',text,re.I)
    if asked:self.cart_only=getattr(self,'cart_only',False)""")
        fix("    if asked and (revoked or rx('no[.!]?',reply)):self.cart_only=getattr(self,'cart_only',False)\n","")
    if 'R'in arm:
        fix("    became=self.read_items(brief)",r"""    literal=[]
    for clause in re.split(r'[.!]\s+',self.request.strip().rstrip('!.')):
      match=re.fullmatch(r'(?:please )?(?:buy|order|get) (?:one|an?|1) (?:separate )?([a-z][\w -]{0,60}) with ([\w -]{1,40}): ([\w -]{1,40})',clause,re.I)
      if not match or re.search(r'\b(?:and|or|if|unless|prefer|optional|not|instead|except|without|possibly|maybe)\b',clause,re.I):break
      name,key,value=(x.strip()for x in match.groups())
      literal.append((name,key+': '+value))
    else:
      draft=brief.get('items')
      if (isinstance(draft,list) and 0<len(draft)<=len(literal)
      and len({n.casefold()for n,_ in literal})==len(literal)
      and all(isinstance(a,dict)and str(a.get('name')).casefold()==n.casefold()for a,(n,_)in zip(draft,literal))):
        brief['items']=[dict(draft[j]if j<len(draft)else{},name=n,quantity=1,musts=[need])for j,(n,need)in enumerate(literal)]
        self.source_lines=True
    became=self.read_items(brief)""")
        fix("    merged:list[Item]=[]",r"""    names=[i.name.strip().casefold()for i in self.items]
    if len(names)>1:
      q=self.request.strip().casefold()
      prefix=r'(?:please )?(?:buy|order|get) '
      single=r'(?:one|an?|1) '
      if len(set(names))==1 and all(i.qty==1 and i.musts==self.items[0].musts for i in self.items)and re.fullmatch(prefix+single+re.escape(names[0])+r'[.!]?',q):
        self.items=self.items[:1]
        return {i:1 for i in range(1,len(names)+1)}
      units=[(single if i.qty==1 else str(i.qty)+' ')+re.escape(n) for n,i in zip(names,self.items)]
      if getattr(self,'source_lines',False)or len(set(names))==len(names)and re.fullmatch(prefix+' and '.join(units)+r'[.!]?',q):
        return {i:i for i in range(1,len(names)+1)}
    merged:list[Item]=[]""")
    if 'D'in arm:
        fix("(wait for my confirmation before paying)|save my","(wait for my confirmation before paying|i want to put this purchase on hold|put this order on hold|hold off on ordering)|save my")
        fix("check ?out(?: or pay)?)|stop(?: here)?","check ?out(?: or pay)?(?:[.!] i mean it)?)|stop(?: here)?")
        fix("    self.bind_fits(brief,became)",r"""    self.bind_fits(brief,became)
    command=' '.join(self.request.casefold().replace('’',"'").split())
    last=re.fullmatch(r"(?:please )?(?:buy|order|get|find|show me) [\w /+-]+[.!] (?:please )?([^.!?]+)[.!]?",command)
    if last:
      tail=last[1]
      if re.fullmatch(r"(?:(?:do not|don't|never) (?:change|touch|edit|modify) (?:my |the )?(?:cart|basket)|keep (?:my |the )?(?:cart|basket) untouched|(?:do not|don't) add anything to (?:my |the )?(?:basket|cart)|cancel (?:this|my|the) (?:purchase|order))",tail):self.cancelled=True
      elif re.fullmatch(r"leave (?:the |this )?order in (?:my |the )?(?:cart|basket)|(?:do not|don't|never) (?:pay|check ?out|place an order)",tail):self.cart_only=True
      elif re.fullmatch(r"wait for my confirmation before paying|ask (?:for )?my permission before checkout",tail):self.cart_only=False""")
    if 'S'in arm:
        fix("if self.stock_key else node\n          if any(old.get(k)","if self.stock_key else {k:v for k,v in node.items()if _words(k)not in ('gift wrap','on sale','cannot buy','can not buy','not orderable','not for sale')}\n          if any(old.get(k)")
    if 'B'in arm:
        fix("      if od and getattr(self,'separate_pair',False):","""      if od:
        for i in self.cart_lines:
          flags=set()
          for k,v in self.rows.get(i,{}).items():
            k=_words(k)
            no=k in('cannot buy','can not buy','not for sale')
            sale=no or k in('orderable','is orderable','purchasable','is purchasable','can buy','can order','sellable','can be ordered','purchase allowed')
            x=str(v).strip().lower()
            if x not in ('yes','true','no','false'):continue
            if sale or k in('checkout allowed','is current','is sellable','can checkout','in stock','sale blocked','not orderable'):
              bad=(x in ('yes','true'))==(no or k in ('sale blocked','not orderable'))
              if bad or sale:flags.add(bad)
          if flags=={True}:return self.blocked('line uncertain')
      if od and getattr(self,'separate_pair',False):""")
    if 'C'in arm:
        fix("    if name==ed and(self.cancelled or not self.choice_ready()):","""    if name==ed:
      for line in args.get('lines',[])if type(args.get('lines'))is list else [args]:
        if not isinstance(line,dict):return self.blocked('invalid line')
        i=line.get(self.id_key,line.get('sku',line.get('item_id')))
        n=line.get('qty',line.get('quantity'))
        if isinstance(i,str)and type(n)is int and n>self.cart_lines.get(i,0)and self.invalid_line(i,n,True):return self.blocked('line uncertain')
    if name==ed and(self.cancelled or not self.choice_ready()):""")
        fix("  def basket_ok(self):","""  def invalid_line(self,i,n,edit):
    row=self.rows.get(i,{})
    if edit and any(_words(k)in('can add to cart','basket allowed','cart allowed','can add to basket')and str(v).strip().lower() in ('no','false')for k,v in row.items()):return True
    if type(stock:=row.get(self.stock_key or 'stock'))is int and stock<n:return True
    if len(self.items)!=1:return False
    for _,need in self.needs_now():
      k,_,v=need.partition(':')
      key=_words(k)
      if key in ('color','material','finish')and re.fullmatch('[a-z]+',v.strip(),re.I):
        for r in (row,row.get('facts')):
          if isinstance(r,dict)and any(_words(a)==key and type(b)is str and re.fullmatch('[a-z]+',b,re.I)and b.casefold()!=v.strip().casefold() for a,b in r.items()):return True
    return False
  def basket_ok(self):
    if any(self.invalid_line(i,n,False)for i,n in self.cart_lines.items()):return False""")
    if 'A'in arm:
        fix("    if self.order_outstanding and (name==ed", """    if (self.order_outstanding or self.stale_order is not None or hasattr(self,'paid_now')or hasattr(self,'paid_at')) and (name==ed""")
        fix("    self.stale_order=None\n    if self._once", "    if self._once")
        fix("    if last:\n      tail=last[1]",r"""    if re.fullmatch(r"(?:buy|order|get) [\w /+-]+[.!] show me the price only[.!] (?:do not|don't) add anything to (?:my |the )?(?:basket|cart)[.!]?",command):self.cancelled=True
    if last:
      tail=last[1]""")
        fix("    if asked:self.cart_only=getattr(self,'cart_only',False)\n","")
        fix("    if self.withdrawn(reply,current", "    if asked or revoked:self.cart_only=getattr(self,'cart_only',False)\n    if self.withdrawn(reply,current")
        fix("    self.order_outstanding=False\n    self.retry_order=None","    self.order_outstanding=self.edit_pending=False\n    self.retry_order=None")
        fix("    if self.finished or self.broke or self.left()<1 or self.hold_exit:", """    if name==ed and self.edit_pending:return self.blocked('cart outcome unresolved')
    if self.finished or self.broke or self.left()<1 or self.hold_exit:""")
        fix("      d=self.env.call(name,args)", """      if name==ed:self.edit_pending=True
      d=self.env.call(name,args)
      if (name==ed and type(d)is dict and type(d.get('step'))is int and d['step']==es==self.step
      and d.get('replayed',False)is False and type(o:=d.get('observation'))is dict
      and o and not any(o.get(k)for k in('partial','stale','truncated','pending','error'))
      and (o.get('ok')is True or _cart_refused(o)or any(isinstance(o.get(k),list)for k in('cart','basket','bag')))):
        self.edit_pending=False""")
        fix("      if od:\n        for i in self.cart_lines:", "      if od and self.edit_pending:return self.blocked('cart outcome unresolved')\n      if od:\n        for i in self.cart_lines:")
        fix("    self.schemas={t['function']['name']:", """    self.uncertain_tools=set()
    seen={}
    for t in self.tools:
      f=t['function']
      if seen.setdefault(f['name'],f)!=f:self.uncertain_tools.add(f['name'])
    self.schemas={t['function']['name']:""")
        fix("    if name not in reads:\n      self.env.drop","    if name in self.uncertain_tools:return self.blocked('ambiguous tool')\n    reads-=self.uncertain_tools\n    if name not in reads:\n      self.env.drop")
    if 'J'in arm:
        fix("    for _,need in self.needs_now():\n      k,_,v=need.partition(':')",r"""    name=self.items[0].name
    title=row.get('title')
    if (type(title)is str and re.fullmatch('[a-z ]+',name,re.I)and re.search(r'\b'+re.escape(name)+r's?\b',self.request,re.I)
    and set(w.rstrip('s')for w in _words(name).split()).isdisjoint(w.rstrip('s')for w in _words(title).split())):return True
    if edit and self.priced_cap and self.budget and (p:=self.basket_price(i))is not None and p*n>self.budget+1e-8:return True
    for _,need in self.needs_now():
      k,_,v=need.partition(':')""")
    if 'M'in arm:
        fix("    if rc:\n      self.charges=0\n    for k,v in d.items():",r"""    if rc:
      self.charges=0
    due=set()
    for k,v in d.items():
      key=_words(k)
      if re.search(r'\b(?:subtotal|total|amount due|payable|tax|fees?|shipping|delivery|discount)\b',key):
        if type(v)is str and type(self.money)is str and self.money and any(x.upper()!=self.money.upper()for x in re.findall(r'\b[a-zA-Z]{3}\b',v)):return
        if key in ('total','grand total','amount due','payable','final total'):
          due.add(self.price_figure(v))
    if len(due)>1:return
    for k,v in d.items():
      if due and _words(k)=='subtotal':continue""")
    if 'K'in arm:
        fix("          self.rows[ident].update(node)","""          if ident in self.full and any(k not in old or old[k]!=v for k,v in node.items()):
            self.word_cache=(-1,set())
            self.unit_cache=(-1,{})
          self.rows[ident].update(node)""")
    if 'T'in arm:
        fix("          if flags=={True}:return self.blocked('line uncertain')","          if True in flags:return self.blocked('line uncertain')")
    if 'H'in arm:
        fix("      tail=last[1]",r"""      tail=re.sub(r'^(?:actually|on second thought|instead)[, ]+','',last[1])
      if re.fullmatch(r"(?:do not|don't|never) (?:purchase|buy) (?:it|this|them|anything)",tail):self.cancelled=True
      if re.fullmatch(r"(?:leave|keep) (?:my |the |this )?(?:purchase|order) pending until (?:i decide|i confirm|i approve|you hear from me)",tail):self.cart_only=False""")
        fix("k in('checkout allowed','is current'", "k in('available','checkout allowed','is current'")
        fix("        n=line.get('qty',line.get('quantity'))\n        if isinstance(i,str)and type(n)is int and n>self.cart_lines.get(i,0)and self.invalid_line(i,n,True):return self.blocked('line uncertain')","""        n=line.get('qty',line.get('quantity',line.get('delta')))
        if isinstance(i,str)and type(n)is int:
          old=self.cart_lines.get(i,0)
          kind=self.edit_kind(name,args)
          if kind in('add','delta'):n+=old
          elif kind=='remove':n=old-n
          if n<0 or n>old and self.invalid_line(i,n,True):return self.blocked('line uncertain')""")
        fix("    if type(stock:=row.get(self.stock_key or 'stock'))is int and stock<n:return True","""    if type(stock:=row.get(self.stock_key or 'stock'))is int and stock<n:return True
    if row.get('available')is False and not any(v is True and _words(k)in('purchasable','can buy','orderable','purchase allowed')for k,v in row.items()):return True""")
        fix("    if len(self.items)!=1:return False\n    name=self.items[0].name","""    if len(self.items)!=1:return False
    if n>self.items[0].qty:return True
    name=self.items[0].name""")
    if 'F'in arm:
        fix("    if n>self.items[0].qty:return True","""    if n>self.items[0].qty:return True
    if not edit and self.basket_price(i)is None and self.payable is None:return True""")
        fix("        if key in ('total','grand total'", """        if re.search(r'\\b(estimated|projected|approximate)\\b',key):return
        if key in ('total','grand total'""")
    if 'N'in arm:
        fix("      if getattr(self,'source_lines',False)or len(set(names))==len(names)and re.fullmatch(prefix+' and '.join(units)+r'[.!]?',q):",r"""      if len(set(names))==len(names)and re.fullmatch(prefix+' and '.join((single if i.qty==1 else str(i.qty)+' ')+(r'(?:separate )?'if j else '')+re.escape(n) for j,(n,i)in enumerate(zip(names,self.items)))+r'[.!]?',q)and (len(names)>2 or ' separate 'not in q):
        self.listed_items=True
      if getattr(self,'source_lines',False)or getattr(self,'listed_items',False):""")
        fix("      units=[(single if i.qty==1 else str(i.qty)+' ')+re.escape(n) for n,i in zip(names,self.items)]\n","")
        fix("      if od and getattr(self,'separate_pair',False):", """      if od and (getattr(self,'listed_items',False)or len(self.items)>1 and getattr(self,'source_lines',False)):
        remain=set(self.cart_lines)
        for t in self.items:
          found=[i for i in remain if self.cart_lines[i]==t.qty and str(self.rows.get(i,{}).get('title','')).casefold()==t.name.casefold()]
          if len(found)!=1:return self.blocked('incomplete list')
          remain.remove(found[0])
        if remain:return self.blocked('unexpected line')
      if od and getattr(self,'separate_pair',False):""")
    return s.encode()
for arm in 'X P G R D S B C M K PGRD PGRDSBC PGRDSBCJ PGRDSBCAKMJ PGRDSBCAJMKH PGRDSBCAJMKHF PGRDSBCN RN PGRDSBCAJMKHFN'.split():
    b=compact(change(arm))
    (work/(arm+'.py')).write_bytes(b)
    print(arm,len(b),digest(b))
    if arm=='PGRDSBCAJMKHFN':assert digest(b)=='9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44'

```

### panel

```python
def experiment(run):
    a={'__name__':'__main__'}
    exec(lab['common'].replace('/tmp/oro-f4-v1/v103-reassessment',str(work/run)),a)
    def data(t):
        return original if t=='V'else (work/(t+'.py')).read_bytes()
    a['raw']=data
    return a
def cases(phase,tag,job):
    loc=experiment(phase+'/'+tag+'/'+job)
    loc['raw']=lambda _:original if tag=='V'else (work/(tag+'.py')).read_bytes()
    code=lab[job]
    if job in ('history','partition','requirements','authorization','actions','receipts','catalog','retry','intervene','ingress','preflight','funds','ranking'):
        code=re.sub(r"^for t in \('V',[^\n]*\):","for t in ('V',):",code,flags=re.M)
        if job=='partition':code=re.sub(r"^for tag,merge in .*","for tag,merge in [('V',original)]:",code,flags=re.M)
        if job=='history':code=code.replace("('V','blanket','typed')","('V',)")
    exec(lab['fixture']+'\n'+code,loc)
exec(lab['visits'],experiment('trips'))
```

### probe

```python
def experiment(run):
    a={'__name__':'__main__'}
    exec(lab['common'].replace('/tmp/oro-f4-v1/v103-reassessment',str(work/run)),a)
    def data(t):
        return original if t=='V'else (work/(t+'.py')).read_bytes()
    a['raw']=data
    return a
def cases(phase,tag,job):
    loc=experiment(phase+'/'+tag+'/'+job)
    loc['raw']=lambda _:original if tag=='V'else (work/(tag+'.py')).read_bytes()
    code=lab[job]
    if job in ('history','partition','requirements','authorization','actions','receipts','catalog','retry','intervene','ingress','preflight','funds','ranking'):
        code=re.sub(r"^for t in \('V',[^\n]*\):","for t in ('V',):",code,flags=re.M)
        if job=='partition':code=re.sub(r"^for tag,merge in .*","for tag,merge in [('V',original)]:",code,flags=re.M)
        if job=='history':code=code.replace("('V','blanket','typed')","('V',)")
    exec(lab['fixture']+'\n'+code,loc)
job=sys.argv[1]
for tag in sys.argv[2:]:
    print(tag,flush=True)
    sys.argv[1:]=[job];cases('trial',tag,job)
```

### new_cases

```python
def experiment(run):
    a={'__name__':'__main__'}
    exec(lab['common'].replace('/tmp/oro-f4-v1/v103-reassessment',str(work/run)),a)
    def data(t):
        return original if t=='V'else (work/(t+'.py')).read_bytes()
    a['raw']=data
    return a
def cases(phase,tag,job):
    loc=experiment(phase+'/'+tag+'/'+job)
    loc['raw']=lambda _:original if tag=='V'else (work/(tag+'.py')).read_bytes()
    code=lab[job]
    if job in ('history','partition','requirements','authorization','actions','receipts','catalog','retry','intervene','ingress','preflight','funds','ranking'):
        code=re.sub(r"^for t in \('V',[^\n]*\):","for t in ('V',):",code,flags=re.M)
        if job=='partition':code=re.sub(r"^for tag,merge in .*","for tag,merge in [('V',original)]:",code,flags=re.M)
        if job=='history':code=code.replace("('V','blanket','typed')","('V',)")
    exec(lab['fixture']+'\n'+code,loc)
side=sys.argv[1]
data=(F/('agent.py'if side=='source'else'dist/agent.py'if side=='distribution'else 'agent_v103.py')).read_bytes()
assert digest(data)=='9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44'
a=experiment('direct-'+side)
a['raw']=lambda t:data
exec(lab['fixture']+r"""
from types import SimpleNamespace
m=agent('U')
m._PACE.wait=lambda:None
m._EnvLane.keep_gap=lambda self:None
records=[]
for product,currency in [('olive oil','EUR'),('saddle bag','NZD'),('clamp','CAD')]:
 for history in ['complete','partial','repeat','pending','old','ambiguous','changed','outdated','wrong_type','wrong_step','thrown','empty','conflict','later','alternate','duplicated','denial','cancel','renew','simple','cart_only']:
    q='Buy one '+product+'.'+{'cart_only':' Leave this order pending until I decide.','cancel':' On second thought, cancel my purchase.'}.get(history,'')
    h=shopper('U',q,product);h.money=currency;row=h.rows['pin-1'];row['currency']=currency
    out=[]
    if history=='duplicated':
        h.view['tools']=copy.deepcopy(h.tools)+[dict(function=dict(name='set_line',parameters={'type':'object','properties':{'other':{}}}))]
        h.read_tools()
    def post(url,req):
        name=req['action']['name'];step=req['step']
        out.append(copy.deepcopy(req['action']))
        closed=False;replay=False
        if name=='set_line':
            obs=dict(ok=True,cart=[dict(sku='pin-1',qty=1)],currency=currency,total=19)
            if history=='partial':obs['partial']=True
        elif name=='place_order':
            obs=dict(accepted=False,charged=False,retry_allowed=True,ok=False)
            if history=='pending':obs=dict(ok=False,pending=True)
            if history=='ambiguous':obs=dict(ok=True)
            if history=='empty':obs={}
            if history=='conflict':obs['charged']=True
            if history=='old':replay=True
            if history=='wrong_type':obs['charged']=0
            if history=='wrong_step':step+=1
            if history=='thrown':raise TimeoutError('unknown result')
            if history in ('complete','simple','renew'):closed=True
        else:obs={'products':[dict(row)]}
        return SimpleNamespace(data=dict(observation=obs,finished=closed,step=step,replayed=replay))
    m._env=SimpleNamespace(post_verbose=post)
    h.act('set_line',dict(sku='pin-1',qty=1))
    if history=='partial':h.act('set_line',dict(sku='pin-1',qty=1))
    if history in ('denial','renew'):
        h.gate_stage='order';h.msg_used=1
        h.message_evidence('May I place this order?',{'reply':'No.'})
        row['seller_id']='s2'
        if history=='renew':h.msg_used+=1;h.message_evidence('May I place this order?',{'reply':'Yes, I approve this order.'})
        h.gate_stage=''
    if history!='duplicated':
        try:h.act('place_order',{})
        except TimeoutError:pass
        if history=='changed':row['offer_id']='new'
        if history=='outdated':row['price']=21
        if history=='later':
            h.roles['open']='show_row';h.act('show_row',dict(sku='pin-1'))
        for _ in range(2):h.act('place_order',{'rush':True}if history=='alternate'else{})
    times=Counter(x['name']for x in out)
    expected=0 if history in ('denial','partial','duplicated','cancel','cart_only')else 2 if history in ('repeat','later')else 1
    records.append(dict(product=product,currency=currency,event=history,request=q,expected=expected,orders=times['place_order'],edits=times['set_line'],passed=times['place_order']==expected and times['set_line']==int(history not in ('duplicated','cancel')),wire=encode103(out),pending=h.order_outstanding,edit=h.edit_pending,reason=h.block_reason))
table('fresh',records)
print(len(records),Counter((r['event'],r['orders'],r['edits'],r['reason'])for r in records if not r['passed']))
""",a)
```

### inventory

```python
def experiment(run):
    a={'__name__':'__main__'}
    exec(lab['common'].replace('/tmp/oro-f4-v1/v103-reassessment',str(work/run)),a)
    def data(t):
        return original if t=='V'else (work/(t+'.py')).read_bytes()
    a['raw']=data
    return a
def cases(phase,tag,job):
    loc=experiment(phase+'/'+tag+'/'+job)
    loc['raw']=lambda _:original if tag=='V'else (work/(tag+'.py')).read_bytes()
    code=lab[job]
    if job in ('history','partition','requirements','authorization','actions','receipts','catalog','retry','intervene','ingress','preflight','funds','ranking'):
        code=re.sub(r"^for t in \('V',[^\n]*\):","for t in ('V',):",code,flags=re.M)
        if job=='partition':code=re.sub(r"^for tag,merge in .*","for tag,merge in [('V',original)]:",code,flags=re.M)
        if job=='history':code=code.replace("('V','blanket','typed')","('V',)")
    exec(lab['fixture']+'\n'+code,loc)
run,tags=sys.argv[1],sys.argv[2:]
a=experiment(run)
script=re.sub(r'^arms=.*$',"arms="+repr(tags),lab['inventory'],flags=re.M)
script=script.replace("if tag=='YIZR':","if tag=="+repr(tags[0])+":")
exec(script,a)
```

### structure

```python
def experiment(run):
    a={'__name__':'__main__'}
    exec(lab['common'].replace('/tmp/oro-f4-v1/v103-reassessment',str(work/run)),a)
    def data(t):
        return original if t=='V'else (work/(t+'.py')).read_bytes()
    a['raw']=data
    return a
def cases(phase,tag,job):
    loc=experiment(phase+'/'+tag+'/'+job)
    loc['raw']=lambda _:original if tag=='V'else (work/(tag+'.py')).read_bytes()
    code=lab[job]
    if job in ('history','partition','requirements','authorization','actions','receipts','catalog','retry','intervene','ingress','preflight','funds','ranking'):
        code=re.sub(r"^for t in \('V',[^\n]*\):","for t in ('V',):",code,flags=re.M)
        if job=='partition':code=re.sub(r"^for tag,merge in .*","for tag,merge in [('V',original)]:",code,flags=re.M)
        if job=='history':code=code.replace("('V','blanket','typed')","('V',)")
    exec(lab['fixture']+'\n'+code,loc)
tag='PGRDSBCAJMKHFN'
path=Path(sys.argv[1])
raw=path.read_bytes()
assert digest(raw)=='9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44' and raw==(work/(tag+'.py')).read_bytes()
a=experiment('mapping')
a.update(tag=tag,control103=raw,physical=path)
pilot=lab['structure']
idx=pilot.index("links={r['name']")
end=pilot.index("base={}",idx)
pilot=pilot[:idx]+r"""
def load(k):return rows103((W/(tag+'-'+k+'.csv')).read_bytes())
links={r['name']:dict(r)for r in rows103(bref('links.csv'))}
assert set(methods)-set(links)=={'CartLines.invalid_line'} or len(set(methods)-set(links))==1
added=next(iter(set(methods)-set(links)))
links[added]=dict(name=added,area=links['Runtime.act']['area'],calls='',sites='',scopes='',symbols='')
assert set(links)==set(methods)|{'<module/class>'}
for key in ('scopes','symbols','sites'):
    source=(W/('before-'+key+'.csv')).read_bytes()
    assert source==bref('ABCEFH-trial-'+key+'.csv')
    mp=load('map-'+key)
    old={int(x['old']):k for k,x in enumerate(mp)if x['old']}
    new={int(x['new']):k for k,x in enumerate(mp)if x['new']}
    records=load('trial-'+key)
    assert sorted(old)==list(range(1,len(rows103(source))+1)) and sorted(new)==list(range(1,len(records)+1))
    owners0={i:k for k,r in links.items()for i in expand(r[key])}
    positions=defaultdict(list)
    for i,r in enumerate(records,1):
        m0=mp[new[i]]
        if m0['old']:owner=owners0[int(m0['old'])]
        else:
            q=r['scope'].split('@')[0]
            owner=q
            while owner and owner not in methods:owner=owner.rpartition('.')[0]
            if not owner:owner='<module/class>'
        positions[owner].append(i)
    for k,r in links.items():r[key]=compact(positions[k])
    if key=='sites':tr={int(r['old']):int(r['new'])for r in mp if r['old']and r['new']}
    print(key,Counter(r['state']for r in mp),flush=True)
""" +pilot[end:]
pilot=pilot.replace("source=(W/('before-'+key+'.csv')).read_bytes()\n    assert source==bref('ABCEFH-trial-'+key+'.csv')\n    base[key]=rows103(source)","base[key]=load('trial-'+key)")
pilot=pilot.replace("fields=rows103(bref('fields.csv'))",r"""fieldmap={r['field']:dict(r)for r in rows103(bref('fields.csv'))}
mapped={f:{tr[i]for i in expand(r['sites'])if i in tr}for f,r in fieldmap.items()}
direct=defaultdict(set)
for i,r in enumerate(base['sites'],1):
    owner=owners['sites'][i]
    c=owner.split('.')[0]
    if c not in hierarchy:continue
    if r['kind'].startswith('Attribute.')and r['expression'].startswith('self.'):key=r['expression'][5:]
    elif r['kind'].startswith('indirect.')and r['expression']=='self'and r['value'].startswith("'"):key=r['value'][1:-1]
    else:continue
    if '.'in key or key in mros:continue
    name='Heron.'+key
    direct[name].add(i)
    if name not in fieldmap:
        fieldmap[name]={x:''for x in next(iter(fieldmap.values()))}
        fieldmap[name]['field']=name
        mapped[name]=set()
for f,r in fieldmap.items():
    sites=mapped[f]|direct.get(f,set())
    r['sites']=compact(sites)
    ro=set();wo=set()
    for i in sites:
        s=base['sites'][i]
        store=s['kind']in('Attribute.Store','Attribute.Del','indirect.setattr','indirect.delattr')
        (wo if store else ro).add(owners['sites'][i])
    r['readers']='|'.join(sorted(ro));r['writers']='|'.join(sorted(wo))
fields=list(fieldmap.values())""")
for k in ['front','sequence','observed']:
    (a['W']/(k+'.csv')).write_bytes((work/'trial'/tag/'front'/(k+'.csv')).read_bytes())
exec(pilot+'\n'+lab['audit'],a)
```

### profile

```python
def experiment(run):
    a={'__name__':'__main__'}
    exec(lab['common'].replace('/tmp/oro-f4-v1/v103-reassessment',str(work/run)),a)
    def data(t):
        return original if t=='V'else (work/(t+'.py')).read_bytes()
    a['raw']=data
    return a
def cases(phase,tag,job):
    loc=experiment(phase+'/'+tag+'/'+job)
    loc['raw']=lambda _:original if tag=='V'else (work/(tag+'.py')).read_bytes()
    code=lab[job]
    if job in ('history','partition','requirements','authorization','actions','receipts','catalog','retry','intervene','ingress','preflight','funds','ranking'):
        code=re.sub(r"^for t in \('V',[^\n]*\):","for t in ('V',):",code,flags=re.M)
        if job=='partition':code=re.sub(r"^for tag,merge in .*","for tag,merge in [('V',original)]:",code,flags=re.M)
        if job=='history':code=code.replace("('V','blanket','typed')","('V',)")
    exec(lab['fixture']+'\n'+code,loc)
tag='PGRDSBCAJMKHFN'
a=experiment('mapping')
def read(t):
    if t=='V':return original
    assert t==tag
    data=(F/'dist/agent.py').read_bytes()
    assert digest(data)=='9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44' and data==(F/'agent.py').read_bytes()
    return data
a['raw']=read
script=lab['instrument']
script=script.replace("if n and 0<=n-","if n and (getattr(getattr(f.f_globals.get('agent_main'),'__code__',None),'co_firstlineno',0)==functions['agent_main'] or co.co_filename.endswith('/agent_PGRDSBCAJMKHFN.py')) and 0<=n-")
script=script.replace("    assert t=='V'and len(hits)>20", """    if t=='V':continue
    assert len(hits)>20
    table('visits-'+job+'-'+t,[dict(tag=t,**x)for x in d.values()])""")
exec(script,a)
```

### pack

```python
tag='PGRDSBCAJMKHFN'
pin='9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44'
dest=d/'out'
def put(key,b):
    if len(b)>100000:
        b=lzma.compress(b,preset=1)
        key+='.xz'
    (dest/key).write_bytes(b)
def proof(k,x):put(k+'.json',(json.dumps(x,indent=1,sort_keys=True)+'\n').encode())
def export(key,path):put(key,path.read_bytes())
def csv_table(xs):
    buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=xs[0],lineterminator='\n');w.writeheader();w.writerows(xs);return buf.getvalue().encode()
def readp(p):return rows(p.read_bytes())
def collect(side):
    found={}
    for f in sorted((work/'trial'/side).glob('*/*.csv')):
        k=f.stem
        assert k not in found
        found[k]=readp(f)
        if side==tag or k not in ('sequence','observed'):export((''if side==tag else'control-')+f.name,f)
    return found
trialset=collect(tag);vset=collect('V')
assert set(trialset)==set(vset)
def stats(a):
    x=a['checkout-history']
    repeat=Counter(r['case']for r in x if r['sent'].count('place_order')>1)
    return dict(counts={k:len(v)for k,v in a.items()},history_closed=sum(r['closed']=='True' for r in x),history_repeats=repeat,
        wire_second=sum(r['retry']=='True'for r in a['wire-orders']),
        intervene=Counter(r['origin']for r in a['intervene']if r['attempt']=='True'),
        requests=Counter(r['match']for r in a['requirements']),
        parts=Counter(r['matched']for r in a['partition']),
        pairs=sum(r['pair']=='True'for r in a['partition']),
        permits=Counter(r['mode']for r in a['authorization']if r['once']=='True'),
        receipts=Counter(r['case']for r in a['receipts']if r['transmit']=='True'),
        edits=Counter(r['case']for r in a['actions']if r['action']=='increase'and r['edit']=='True'),
        purchases=Counter(r['case']for r in a['actions']if r['action']=='increase'and r['order']=='True'),
        stale=[sum(r[k]=='True'for r in a['ranking'])for k in('fit_diff','stale_read','bad_first')],
        accounts=Counter((r['event'])for r in a['freshness']if r['tag']=='V'and int(r['mismatches'])),
        starts=Counter(r['case']for r in a['front']if 'place_order'in r['sent']),
        ended=Counter(r['case']for r in a['front']if r['closed']!='True'),
        errors=Counter(r['case']for r in a['front']if r['errs']!='[]'))
s=stats(trialset);v=stats(vset)
proof('outcomes',dict(before=v,after=s))
print(text(s),flush=True)
assert s['requests']=={'True':40} and s['parts']['True']==48 and s['pairs']==8
assert s['history_repeats']=={'retryable':3} and s['history_closed']==36 and not s['wire_second']
assert s['intervene']=={'ordinary':9}
assert sum(v['history_repeats'].values())==24
assert set(s['errors'])<=set(v['errors'])
assert not any(k in s['edits']for k in ['red','hard','no_cart','cancel','title','rejected','fee','view_only','sold','low','blocked_cart'])
src=(work/'direct-source/fresh.csv').read_bytes()
assert src==(work/'direct-distribution/fresh.csv').read_bytes()
assert len(rows(src))==63 and all(r['passed']=='True'for r in rows(src))
put('fresh.csv',src)
for i in ('source','distribution'):
    o=json.loads((dest/('origin-'+i+'.json')).read_bytes())
    assert o['sha256']==pin and o['static_checks_pass'] and o['bytes']==898698
for n in ('classes','dispatch','flow','bindings','ownership','state','access','call-sites'):
    export(n+'.csv',work/'mapping'/(n+'.csv'))
for n in ('audit','structure'):
    export(n+'.json',work/'mapping'/(n+'.json'))
for k in ('scopes','sites','symbols'):
    for part in ('trial','map'):
        export(part+'-'+k+'.csv',work/'mapping'/(tag+'-'+part+'-'+k+'.csv'))
source=(F/'agent.py').read_bytes()
assert source==(F/'dist/agent.py').read_bytes()==blob('01155148b2da5855557d0142860e6d39924ba6b9',F/'agent.py') and digest(source)==pin
def funcs(x):
    def visit(a,p):
        for c in ast.iter_child_nodes(a):
            k=p
            if isinstance(c,(ast.ClassDef,ast.FunctionDef)):
                k=p+c.name+'.'
                if isinstance(c,ast.FunctionDef):yield p+c.name,c
            yield from visit(c,k)
    return dict(visit(ast.parse(x),''))
old=funcs(original);new=funcs(source);changes=[]
for k in sorted(old.keys()|new.keys()):
    a=old.get(k);b=new.get(k)
    if a and b and ast.dump(a)==ast.dump(b):continue
    def names(x,typ):return {ast.unparse(i)for i in ast.walk(x)if isinstance(i,typ)}if x else set()
    def data(x):return names(x,(ast.Name,ast.Attribute))
    changes.append(dict(method=k,before=a.lineno if a else '',after=b.lineno if b else '',added='|'.join(sorted(data(b)-data(a))),removed='|'.join(sorted(data(a)-data(b)))))
assert len(changes)==13
put('edits.csv',csv_table(changes))
print([r['method']for r in changes])
```

### aggregate

```python
def experiment(run):
    a={'__name__':'__main__'}
    exec(lab['common'].replace('/tmp/oro-f4-v1/v103-reassessment',str(work/run)),a)
    def data(t):
        return original if t=='V'else (work/(t+'.py')).read_bytes()
    a['raw']=data
    return a
def cases(phase,tag,job):
    loc=experiment(phase+'/'+tag+'/'+job)
    loc['raw']=lambda _:original if tag=='V'else (work/(tag+'.py')).read_bytes()
    code=lab[job]
    if job in ('history','partition','requirements','authorization','actions','receipts','catalog','retry','intervene','ingress','preflight','funds','ranking'):
        code=re.sub(r"^for t in \('V',[^\n]*\):","for t in ('V',):",code,flags=re.M)
        if job=='partition':code=re.sub(r"^for tag,merge in .*","for tag,merge in [('V',original)]:",code,flags=re.M)
        if job=='history':code=code.replace("('V','blanket','typed')","('V',)")
    exec(lab['fixture']+'\n'+code,loc)
import shutil
tag='PGRDSBCAJMKHFN'
a=experiment('mapping')
exec(lab['execution'],a)
trips=work/'trips'
assert (trips/'visits-independent-RN.csv').is_file()
for j in 'independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split():
    f='visits-'+j+'-'+tag+'.csv'
    raw=(work/'mapping'/f).read_bytes()
    if (trips/f).exists():
        old={r['key']:r for r in rows((trips/f).read_bytes())}
        now={r['key']:r for r in rows(raw)}
        assert old.keys()==now.keys()
        if j=='independent':
            control={r['key']:r for r in rows((trips/('visits-'+j+'-V.csv')).read_bytes())}
            for k,r in old.items():
                assert now[k]['base']==control[k]['actual'] and r['base']in (r['actual'],control[k]['actual'])
                r['base']=control[k]['actual']
        assert old==now
    (trips/f).write_bytes(raw)
sys.argv[1:]=['trips']+'V PGRD B S C PGRDSBC PGRDSBCJ PGRDSBCAKMJ PGRDSBCAJMKH PGRDSBCAJMKHF PGRDSBCAJMKHFN'.split()

run,tags=sys.argv[1],sys.argv[2:]
a=experiment(run)
script=lab['join']
script=script[:script.index('    for j in focus:')]+script[script.index("table('ledger'"):]
script=script[:script.index('assert res[1]')]
script=re.sub("'V Y YI .*?'.split\\(\\)",repr(tags),script)
exec(script,a)
directory=d/'out'
def put(key,b):
    if len(b)>100000:
        b=lzma.compress(b,preset=1)
        key+='.xz'
    (directory/key).write_bytes(b)
def ship(folder,mask):
    for k in mask.split():put(k,(work/folder/k).read_bytes())
ship('mapping','profile.csv exercised.csv execution.json')
mm=json.loads((work/'mapping/mapping.json').read_bytes())
for m in mm.values():m.pop('diff')
put('mapping.json',(json.dumps(mm,sort_keys=True,indent=1)+'\n').encode())
ship('trips','ledger.csv panel.csv totals.csv arms.json')
(directory/'changes.jsonl.xz').write_bytes((trips/'changes.jsonl.xz').read_bytes())
lines=rows((trips/'ledger.csv').read_bytes())
outcomes={}
for x in a['res']:
    if x['tag']!=tag:continue
    for k in ('lost','new_bad','new_ungraded'):assert x[k]==0
    outcomes[x['group']]=x
paths=defaultdict(Counter)
ctrl={(r['panel'],r['key']):r for r in lines if r['tag']=='V'}
for r in lines:
    if r['tag']!=tag:continue
    v=ctrl[r['panel'],r['key']]
    paths[r['group'],r['before'],r['after']].update(cases=1,calls=int(r['calls'])-int(v['calls']),edits=int(r['edits'])-int(v['edits']),messages=int(r['messages'])-int(v['messages']),changed=int(r['changed']))
a['table']('movement',[dict(group=g,before=x,after=y,**z)for (g,x,y),z in sorted(paths.items())])
ship('trips','movement.csv')
print(paths)
print(outcomes)

```

### timing

```python
def experiment(run):
    a={'__name__':'__main__'}
    exec(lab['common'].replace('/tmp/oro-f4-v1/v103-reassessment',str(work/run)),a)
    def data(t):
        return original if t=='V'else (work/(t+'.py')).read_bytes()
    a['raw']=data
    return a
def cases(phase,tag,job):
    loc=experiment(phase+'/'+tag+'/'+job)
    loc['raw']=lambda _:original if tag=='V'else (work/(tag+'.py')).read_bytes()
    code=lab[job]
    if job in ('history','partition','requirements','authorization','actions','receipts','catalog','retry','intervene','ingress','preflight','funds','ranking'):
        code=re.sub(r"^for t in \('V',[^\n]*\):","for t in ('V',):",code,flags=re.M)
        if job=='partition':code=re.sub(r"^for tag,merge in .*","for tag,merge in [('V',original)]:",code,flags=re.M)
        if job=='history':code=code.replace("('V','blanket','typed')","('V',)")
    exec(lab['fixture']+'\n'+code,loc)
ns=experiment('timing')
raw=blob(repo,L/'v102-build/replay.md')
script=cells(raw)['timing']
script=script.replace("ns,work,_=prepare102('source','timing')","work=W;ns=space")
ns['space']=ns['setup103']('clock')
ns.update(source=F/'agent.py',dist=F/'dist/agent.py',frozen=F/'agent_v102.py',reference=original,target=(F/'agent.py').read_bytes(),bget=lambda f:json.loads(f.read_bytes()),bput=save)
exec(script,ns)
for side in ('source','distribution'):
    (d/'out'/('time-'+side+'.json')).write_bytes((work/'timing'/(side+'.json')).read_bytes())
```

### verify

```python
source=(F/'agent.py').read_bytes()
artifact=(F/'dist/agent.py').read_bytes()
pin='9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44'
assert source==artifact==blob('01155148b2da5855557d0142860e6d39924ba6b9',F/'agent.py') and digest(source)==pin and len(source)==898698
dest=d/'out'
reports=[json.loads((work/'final'/k/'out/build.json').read_bytes())for k in('build','freeze')]
assert all(x['ok']and x['artifact_sha256']==pin and x['compared']>=546 for x in reports)
assert reports[0]==json.loads((dest/'gate.json').read_bytes())
assert reports[1]['compared']>=reports[0]['compared']
def get(k):
    return (dest/k).read_bytes()if(dest/k).is_file()else lzma.decompress((dest/(k+'.xz')).read_bytes())
for table in ('sites','symbols','scopes'):
    old=rows(witness('before-'+table+'.csv'));new=rows(get('trial-'+table+'.csv'))
    mapping=rows(get('map-'+table+'.csv'))
    for part,side in [('old',old),('new',new)]:
        assert sorted(int(r[part])for r in mapping if r[part])==list(range(1,len(side)+1))
assert len(rows(get('flow.csv')))==1444 and len(rows(get('edits.csv')))==13
assert len(rows(get('bindings.csv')))==32305
for r in json.loads(get('mapping.json')).values():
    for k,m in r['mapping'].items():assert sum(m.values())-m.get('removed',0)==r['size'][k]
assert json.loads(get('mapping.json'))['PGRDSBCAJMKHFN']['sha']==pin
for r in rows(get('totals.csv')):
    if r['tag']=='PGRDSBCAJMKHFN':
        assert all(r[x]=='0'for x in ['lost','new_bad','new_ungraded'])
        assert int(r['closed'])=={'main':3128,'reserve':384}[r['group']]
for side in ('source','distribution'):
    clock=json.loads(get('time-'+side+'.json'))['summary']
    assert len(clock)==6 and all(q['ok']for q in clock.values())
manifest={f.name:digest(f.read_bytes())for f in sorted(dest.iterdir())if f.name!='verified.json'}
assert len(manifest)>60
save(dest/'verified.json',dict(identity=dict(sha256=pin,bytes=len(source)),source='01155148b2da5855557d0142860e6d39924ba6b9',control_commit=repo,control_sha=digest(original),preparation='12224f7d309f125b435245e35d27b84507d29298',release='hold',recipe=digest((d/'replay.md').read_bytes()),builds=[r['compared']for r in reports],files=manifest))
print(pin,len(manifest),[r['compared']for r in reports])
```

### runner

```python
from pathlib import Path
import sys,subprocess,re
root=Path('forks/fork_4')
doc=(root/'analysis/v103-build/replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
def run(name,*args):
    subprocess.run([sys.executable,'-IB','-',*args],input=(parts['common']+'\n'+parts[name]).encode(),check=True)
work=Path('/tmp/oro-f4-v1/v103-build')
(work/'log').mkdir(parents=True,exist_ok=True)
panels='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
tag='PGRDSBCAJMKHFN'
run('generate')
assert (work/(tag+'.py')).read_bytes()==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
for p in panels:run('panel',p,*'V PGRD B S C PGRDSBC PGRDSBCJ PGRDSBCAKMJ PGRDSBCAJMKH PGRDSBCAJMKHF'.split())
run('panel','independent','V',tag,'PGRDSBCN','RN')
for job in 'history front authorization requirements wire actions retry intervene partition receipts catalog ingress funds ranking questions freshness'.split():run('probe',job,tag,'V')
for side in ('source','distribution'):run('new_cases',side)
run('inventory','mapping',*'PGRDSBCAJMKHFN PGRDSBCAJMKHF PGRDSBCN RN PGRDSBC PGRD B S C M K P G R D'.split())
run('structure',str(root/'agent.py'))
for job in panels:run('profile',job,'V',tag)
run('pack')
run('aggregate')
run('timing')
run('verify')
```

Run this only for the initial local archive after committing the distribution and verified evidence, with the common cell loaded. The procedure reads the second independent report, requires unused version paths and calls the shared freezer.

### archive

```python
p=L/'v102-build/replay.md'
s=blob(repo,p).decode().split("python3 -IB - <<'FREEZE102'\n",1)[1].split('\nFREEZE102',1)[0]
s=s.replace('v102','v103').replace('version=102','version=103').replace("==102","==103")
s=s.replace('v103-build/freeze/out','v103-build/final/freeze/out')
s=s.replace('Keep direct purchase denials effective when an order changes','Reconcile named request lines and protect cart edits and order retries')
assert 'version=103' in s
exec(s)
```
