"""Literal monetary spelling coverage; grouping remains explicit source debt."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def one(s,a,b):
    assert s.count(a)==1,(a[:80],s.count(a));return s.replace(a,b)

p=ROOT/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=one(s,'def financial_unit_scope(text,unit,context):', '''def monetary_source_form(text,unit,grouping=False):
    """Reorder an actual literal prefix unit without introducing a currency."""
    digits=r'([0-9]+(?:,[0-9]{3})*(?:\\.[0-9]+)?)'
    text=re.sub(r'(?<!\\w)'+re.escape(unit)+r'[ \\t]*'+digits+r'(?![\\w.])',lambda m:m[1]+' '+unit,text)
    if grouping:
        text=re.sub(r'(?<![\\w.])([0-9]{1,3}(?:,[0-9]{3})+(?:\\.[0-9]+)?)\\s*'+re.escape(unit)+r'(?!\\w)',lambda m:m[1].replace(',','')+' '+unit,text)
    return text


def financial_unit_scope(text,unit,context):''')
s=one(s,'    plan=context if isinstance(context,dict) else {}\n    for cue', '    text=monetary_source_form(text,unit,grouping=True)\n    plan=context if isinstance(context,dict) else {}\n    for cue')
s=one(s,"    if not isinstance(text,str) or not isinstance(unit,str) or not unit:return None\n    if not _atomic:financial_unit_scope(text,unit,context)", "    if not isinstance(text,str) or not isinstance(unit,str) or not unit:return None\n    text=monetary_source_form(text,unit)\n    if re.search(r'(?<![\\w.])[0-9]{1,3}(?:,[0-9]{3})+(?:\\.[0-9]+)?\\s*'+re.escape(unit)+r'(?!\\w)',text):return None\n    if not _atomic:financial_unit_scope(text,unit,context)")
s=one(s,"operands=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(unit)+r'(?!\\w)',quote))", "operands=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(unit)+r'(?!\\w)',monetary_source_form(quote,unit,grouping=True)))")
s=one(s,"all_operands=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(unit)+r'(?!\\w)',query))", "all_operands=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(unit)+r'(?!\\w)',monetary_source_form(query,unit,grouping=True)))")
s=one(s,"len(list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(unit)+r'(?!\\w)',query)))==1", "len(all_operands)==1")
s=one(s,"unit=debt['budget']['unit'];operands=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(unit)+r'(?!\\w)',statement))", "unit=debt['budget']['unit'];operands=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(unit)+r'(?!\\w)',monetary_source_form(statement,unit)))")
s=one(s,"    text=re.sub(r\"^\\s*(?:it is|it's) (?:an? )?(?:hard )?upper limit:", "    statement=monetary_source_form(statement,unit)\n    text=re.sub(r\"^\\s*(?:it is|it's) (?:an? )?(?:hard )?upper limit:")
# Only replace invalid missing coordinates; lexical canonical roles do not
# become a table of product properties or unit aliases.
s=one(s,"                    changed=True\n                put(stripped,list(route),old)", "                    leaf=str(new[-1]).casefold() if new else ''\n                    role=route[-1]\n                    if role in {'price','stock','id','sku','title'} and role not in re.findall(r'[a-z]+',leaf):raise ValueError('record role is not witnessed by its actual source coordinate')\n                    if role=='unit' and not set(re.findall(r'[a-z]+',leaf))&{'unit','currency'}:raise ValueError('money unit route lacks a literal source role')\n                    changed=True\n                put(stripped,list(route),old)")
p.write_text(s)

p=ROOT/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=one(s,'def financial_literal_coverage(statement,currency,contract):', '''def monetary_spelling(source,currency,grouping=False):
    number=r'([0-9]+(?:,[0-9]{3})*(?:\\.[0-9]+)?)'
    moved=re.sub(r'(?<!\\w)'+re.escape(currency)+r'[ \\t]*'+number+r'(?![\\w.])',lambda match:match[1]+' '+currency,source)
    if not grouping:return moved
    pattern=r'(?<![\\w.])([0-9]{1,3}(?:,[0-9]{3})+(?:\\.[0-9]+)?)\\s*'+re.escape(currency)+r'(?!\\w)'
    return re.sub(pattern,lambda match:match[1].replace(',','')+' '+currency,moved)


def financial_literal_coverage(statement,currency,contract):''')
s=one(s,"    model=contract if isinstance(contract,dict) else {}", "    statement=monetary_spelling(statement,currency,True)\n    model=contract if isinstance(contract,dict) else {}")
s=one(s,"    if not isinstance(statement,str) or not isinstance(currency,str) or not currency:return None", "    if not isinstance(statement,str) or not isinstance(currency,str) or not currency:return None\n    statement=monetary_spelling(statement,currency)\n    if re.search(r'(?<![\\w.])[0-9]{1,3}(?:,[0-9]{3})+(?:\\.[0-9]+)?\\s*'+re.escape(currency)+r'(?!\\w)',statement):return None")
s=one(s,"operands=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(currency)+r'(?!\\w)',literal or ''))", "operands=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(currency)+r'(?!\\w)',monetary_spelling(literal or '',currency,True)))")
s=one(s,"count=len(list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(currency)+r'(?!\\w)',self.request)))", "count=len(list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(currency)+r'(?!\\w)',monetary_spelling(self.request,currency,True))))")
s=one(s,"currency=gap['original']['unit'];numbers=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(currency)+r'(?!\\w)',answer))", "currency=gap['original']['unit'];numbers=list(re.finditer(r'(?<![\\w.])(\\d+(?:\\.\\d+)?)\\s+'+re.escape(currency)+r'(?!\\w)',monetary_spelling(answer,currency)))")
s=one(s,"    surface=re.sub(r\"^\\s*(?:it is|it's) (?:an? )?(?:hard )?upper limit:", "    statement=monetary_spelling(statement,currency)\n    surface=re.sub(r\"^\\s*(?:it is|it's) (?:an? )?(?:hard )?upper limit:")
s=one(s,"                changed|=route!=prior;path_write(retained,entry,prior)", "                if route!=prior:\n                    tokens=set(re.findall(r'[a-z]+',str(route[-1]).lower())) if route else set()\n                    field=entry[-1]\n                    if field in ('id','sku','title','price','stock') and field not in tokens:raise ValueError('record role is not present at this source coordinate')\n                    if field=='unit' and not tokens&{'unit','currency'}:raise ValueError('literal monetary unit role is not observed')\n                changed|=route!=prior;path_write(retained,entry,prior)")
p.write_text(s)
