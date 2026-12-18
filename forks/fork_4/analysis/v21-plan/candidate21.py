"""Materialize only disposable experiments from the committed v20 freeze."""
from functools import cache
from pathlib import Path
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v8-plan')]
import capacity as c
BASE='938270a812f3e74bd5aa5c9aa2fb7872fe04d633'
PIN='f1470f9a84175316403603d67e6586b72d3f4f495953b70ba30745738c83f3d7'
LAB=Path('/tmp/oro-f4-v1/v21-plan')


@cache
def base():
    raw=c.git(BASE,'agent.py')
    assert __debug__ and raw==c.git(BASE,'dist/agent.py')==c.git(BASE,'agent_v20.py')
    assert c.info(raw.decode())==dict(sha256=PIN,bytes=877672,usable=22327)
    return raw.decode()


def swap(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def variant(arm):
    text=base()
    if arm=='base':return text
    assert arm and len(set(arm))==len(arm) and set(arm)<=set('ERSNWCGULOIJ')
    if set(arm)&set('ERSGL'):
        block=r'''
  def field_terms(self):
    if not hasattr(self,'named_terms'):
      self.named_terms={}
      self.named_rows={}
      query=self.request
      if '"' not in query or 'category' not in query.lower():return {}
      if re.search(r'\b(?:prefer(?:red|ably)?|optional|instead|unless|either|ignore|except|example|alternatively|if possible|if available|can be|may substitute|as an alternative|otherwise use|waive|replace|disregard)\b',query,re.I):return {}
      if re.search(r'(?:^|[.!?])\s*(?:or|instead|alternatively)\b',query,re.I):return {}
      lead=r'(?:^|[.!\n]\s*)(?:(?:please )?(?:buy |order |get )?(?:(?:[1-9]\d?|one|two|three) (?:units? |items? )?(?:from |in |of )?)?(?:the )?(?:exact )?(?:store )?category )"([^"\n]{1,90})"'
      field=r'"([\w][\w /&().%-]{0,62})"'
      explicit=r'(?: with |,? where |,? )'+field+r' (?:is |must be )?exactly "([^"\n]{1,100})"'
      deferred=r'[.!]\s*ask me (?:which|what) '+field+r' (?:I (?:require|want|need)|to use)[^.\n!?]{0,60}'
      for m in re.finditer(lead+r'(?:'+explicit+'|'+deferred+r')(?=[.!]|\s*$)',query,re.I):
        cat=m[1].casefold()
        if re.search(r'or',m[0].split('"',1)[0],re.I) or query.casefold().count('"'+cat+'"')!=1:continue
        if m[2] and m[3].strip():self.named_terms[cat]=(m[2],m[3].strip().casefold(),False)
        elif m[4]:self.named_terms[cat]=(m[4],None,True)
    return self.named_terms

  def field_answer(self,obs):
    terms=self.field_terms()
    if not terms:return
    if not isinstance(obs,dict) or len(obs)!=1 or not set(obs)<={'value','answer','response','reply'} or not isinstance(words:=next(iter(obs.values())),str):
      terms.clear()
      return
    words=words.strip()
    if re.fullmatch(r'(?:yes[,.!]?|(?:yes[,.!] )?I approve (?:this|the) (?:basket|order)[.!]?(?: go ahead and place the order[.!]?)?|(?:I have )?no (?:other |more )?preferences?[.!]?(?: follow my original requirements[.!]?)?|ask for approval once the basket is ready[.!]?)',words,re.I):return
    for cat,(field,value,later) in terms.items():
      m=re.fullmatch(r'for '+re.escape(cat)+r', I (?:need|require|want) "?'+re.escape(field)+r'"? (?:to be )?exactly "([^"\n]{1,100})"[.!]?',words,re.I)
      if m and m[1].strip() and later:
        terms[cat]=(field,m[1].strip().casefold(),True)
        return
    terms.clear()

  def field_details(self,obs):
    terms=self.field_terms()
    if not terms:return
    if not isinstance(obs,(list,dict)) or isinstance(obs,dict) and (obs.get('error') or obs.get('truncated') or obs.get('ok') is False):return
    for ident,row in self.records_in(obs):
      cats=[v.strip().casefold() for k,v in row.items() if isinstance(k,str) and _words(k) in ('aisle','aisle name','category','category name','product category','shelf') and isinstance(v,str)]
      if not cats:continue
      if len(set(cats))!=1 or cats[0] not in terms:
        self.named_rows.pop(ident,None)
        continue
      cat=cats[0]
      field=terms[cat][0]
      blocks=[v for k,v in row.items() if k in ('facts','details','specs','attributes','properties') and isinstance(v,dict)]
      values=[d[field] for d in [row]+blocks if field in d]
      if not values and not blocks:continue
      if len(values)>1 or values and not isinstance(values[0],str):
        self.named_rows.pop(ident,None)
        continue
      self.named_rows[ident]=(cat,values[0].strip().casefold() if values else None)

  def field_conflict(self,ident,origins):
    terms=self.field_terms()
    if not terms or ident not in self.named_rows:return False
    cat,actual=self.named_rows[ident]
    if cat not in terms:return False
    field,want,later=terms[cat]
    return later in origins and want is not None and actual!=want

'''
        if 'N' in arm:
            block=swap(block,"if len(values)>1 or values and not isinstance(values[0],str):",
                       "if values==[None]:values=[]\n      if len(values)>1 or values and not isinstance(values[0],str):")
        if 'G' in arm:
            block=swap(block,"if len(set(cats))!=1 or cats[0] not in terms:","cats=[next(iter(terms))]\n      if not cats:")
        if 'L' in arm:
            block=swap(block,"actual!=want","actual is not None and want not in actual")
        text=swap(text,'  def basket_ok(self):',block+'  def basket_ok(self):')
        point="        data['observation'] = self.unspelled(name, data.get('observation'))"
        text=swap(text,point,"        if name in reads and name!=r.get('cart_view'):self.field_details(data.get('observation'))\n"+point)
        point="        self.message_evidence(text,data.get('observation'),(direct:=self.direct_result(data)))"
        text=swap(text,point,point+"""
        if self.field_terms():
          current=(direct or set(data)=={'step','observation','finished','replayed'} and data.get('replayed') is False
                   and data['finished'] is False and type(data['step']) is int)
          self.field_answer(data['observation'] if current and data['step']==self.step==self.env.count==len(self.step_rows) else None)""")
        if set(arm)&set('ERGL'):
            origins={False,True} if set(arm)&set('GL') or set(arm)>=set('ER') else {'R' in arm}
            point='  def basket_ok(self):'
            text=swap(text,point,point+f'\n    if any(self.field_conflict(i,{tuple(sorted(origins))}) for i in self.cart_lines):return False')
        if 'S' in arm:
            for name,out in [('states_needs','False'),('hv_effort_rank','None')]:
                point=f'  def {name}(self, ident, number):'
                text=swap(text,point,point+f'\n    if self.field_conflict(ident,(False,True)):return {out}')
            point='if isinstance(record, dict) and self.hr_owner(i) == number and self.buyable(i)'
            text=swap(text,point,point+' and not self.field_conflict(i,(False,True))')
    if 'J' in arm:
        assert 'E' in arm or 'S' in arm
        text=swap(text,"if name in reads and name!=r.get('cart_view'):self.field_details(data.get('observation'))",
                  """if (name in reads and name in (r.get('open'),r.get('offer'),r.get('compare'))
            and data.get('replayed',False) is False):self.field_details(data.get('observation'))""")
        text=swap(text,"('facts','details','specs','attributes','properties')","('facts','details','specs','specifications','attributes','properties')")
    if 'O' in arm:
        assert 'E' in arm
        text=swap(text,'      opening = _restore(opening)','      self.field_details(opening)\n      opening = _restore(opening)')
    if 'I' in arm:
        assert 'E' in arm
        text=swap(text,'      self.absorb(opening)',"      self.absorb(opening)\n      self.field_details(self.view.get('opening'))")
    if 'W' in arm:
        text=swap(text,"data and len(self.tools) in (4,8) and data.get('replayed')","data and data.get('replayed')")
    if 'C' in arm:
        text=swap(text,"'INR','KRW','SEK','NOK','DKK')))","'INR','KRW','SEK','NOK','DKK','MXN','BRL','PLN','SGD','HKD','ZAR')))")
    if 'U' in arm:
        text=swap(text,"and price[2].upper() in ('USD','EUR','GBP','CHF','CAD','AUD','NZD','JPY','CNY','INR','KRW','SEK','NOK','DKK')","")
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
