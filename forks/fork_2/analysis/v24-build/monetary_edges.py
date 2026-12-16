"""Prescribed messages and replies on a 175-cent cart."""
from pathlib import Path
import runpy
import sys
import json
from hashlib import sha256
lib=runpy.run_path('forks/fork_2/checks/v23_consent.py')
source=Path(sys.argv[1]).resolve()
agent=lib['fixture']['load'](str(source))
first=lib['first']
duty=lib['explicit']
prompt='May I place the order? '
results=[]
print(json.dumps(dict(source=sha256(source.read_bytes()).hexdigest())))

def check(title, message, reply, expected, step=duty):
    ep,store=lib['setup'](agent,step,[reply])
    ep.ask=lambda *a, **k:None
    assert ep.send([(1,'',message)],floor=1)
    passed = lib['outcome'](ep,store,first if expected else None)
    passed &= not ep.model_rows and len(store.messages)==1
    print(json.dumps(dict(group=title,message=message,reply=reply,expected=expected,passed=passed,
                          actual=store.ended,calls=store.calls)))
    results.append(passed)

for text, allowed in [
    ('for 1 scarf at USD 1.75?',True),
    ('for 1 red scarf at 175 US cents?',True),
    ('for 1 tan scarf? The total is 175 US cents.',True),
    ('at 175, can I proceed?',True),
    ('at USD 1.75 plus .25 USD delivery?',False),
    ('at USD 1.75, plus 2 USD delivery?',False),
    ('for USD 1.75, or USD 2.75?',False),
    ('for $.99?',False),
    ('for USD .99?',False),
    ('for -.99?',False),
    ('for $0.99?',False),
    ('at a cost of 999 US cents?',False),
    ('at the price of USD 8?',False),
    ('at a cost of 175 US cents?',True),
    ('for approximately USD 1.99?',False),
    ('for 1 scarf at USD 5.25?',False),
    ('for 1 item at $1.75?',True),
    ('for 1, total 175 US cents?',True),
    ('for quantity 1 at USD 1.75?',True),
    ('for 1 of these at 175 US cents?',True),
    ('at 175 US cents for 1 scarf?',True),
    ('for 1 item, total now USD 1.75?',True),
    ('for 1 item, total now USD 2.75?',False),
    ('for 1 item, total now usd 2.75?',False),
    ('for 1 item, total now usd 1.75?',True),
    ('at usd 1.75?',True),
    ('at usd 2.75?',False),
    ('for usd 1.75?',True),
    ('for usd 2.75?',False),
    ('at 175 eur?',False),
    ('at 175 EUR?',False),
    ('at 175€?',False),
    ('at 175 €?',False),
    ('for 175 usd?',False),
    ('for 175 USD?',False),
    ('for 175 dollars?',False),
    ('for 175 US cents or 225 US cents?',False),
    ('at 175.00 US cents?',True),
    ('at USD 1.75, including delivery?',True),
    ('at US$1.75?',True),
    ('at US$1.99?',False),
    ('for $1.75 in total?',True),
    ('for $1.99 in total?',False),
]:
    check('permission', 'May I place the order '+text, 'Yes.', allowed)
for text,allowed in [
    ('Total 175 usd.',False),
    ('Total 175 eur.',False),
    ('Total 175 USD.',False),
    ('Total 175 EUR.',False),
    ('Total 175€. ',False),
    ('Total 175 €.',False),
    ('Total 175 dollars.',False),
    ('Total 175 US cents.',True),
    ('Total 175.00 US cents.',True),
    ('Total USD 1.75.',True),
    ('Total usd 1.75.',True),
    ('Total $1.75.',True),
    ('Total US$1.75.',True),
    ('Total €1.75.',False),
    ('Total 175,50 US cents.',False),
    ('Total 1,75 US cents.',False),
    ('You will pay 175.0 US cents.',True),
    ('You will pay 175.5 US cents.',False),
    ('You will pay USD 1.750.',True),
    ('You will pay 1.750 USD.',True),
    ('You will pay USD 1.75 today.',True),
    ('You will pay USD 1.75 for one item.',True),
    ('Total 175 US cents and 225 US cents.',False),
]:
    check('quoted',prompt+text,'Yes.',allowed)
for reply, allowed in [
    ('Yes, if the total is at most usd 1.75.',True),
    ('Yes, if the total is at most USD 1.75.',True),
    ('Yes, if the total is no more than 1.75 USD.',True),
    ('Yes, if total is no more than 1.75 USD.',True),
    ('Yes, if total is no more than 1.74 USD.',False),
    ('Yes, if the total is under USD 1.750.',False),
    ('Yes, if the total is under $1.76.',True),
    ('Yes, if the total is at most 1,75 US cents.',False),
    ('Yes, if the total is at most 1,000 US cents.',True),
    ('Yes, only when the total is no more than USD 1.75!',True),
    ('Yes, subject to the total being no more than USD 1.75.',True),
    ('Yes, subject to the total being no more than USD 1.74.',False),
    ('Please do not buy.',False),
    ('Yes, actually no — wait.',False),
    ('Yes — actually no',False),
    ('Yes — actually no: do not proceed.',False),
    ('Yes — actually no: hold it.',False),
    ('Yes — actually no — I changed my mind.',False),
    ('Yes. No thanks.',False),
    ('Yes, actually no thanks.',False),
    ('Yes, but no thank you.',False),
    ('Yes, no problem.',True),
    ('Yes, no need to wait.',True),
    ('Yes. On second thought, do not place the order.',False),
    ('Yes, I changed my mind.',False),
    ('Yes, except that I do not want it.',False),
    ('Yes, wait, I need a moment.',False),
    ('Yes, wait a moment. Actually, proceed.',False),
    ('Yes, please don’t order.',False),
    ('Yes, please don’t go ahead.',False),
    ('Yes. I do not consent.',False),
    ('Yes, later.',False),
    ('Yes, do not cancel.',True),
    ('Yes, provided that the total stays below USD 1.76.',True),
]:
    check('reply',prompt, reply,allowed)
for amount, allowed in [
    ('My budget is usd 1.50.',False),
    ('My budget is 1.75 usd.',True),
    ('My budget is USD 1.50.',False),
    ('My budget is 1.75 USD.',True),
    ('My budget is 1.50 USD.',False),
    ('My budget is $1.75.',True),
    ('My budget is $.99.',False),
    ('My budget is €1.70.',False),
    ('My budget is 1.75 eur.',False),
    ('My budget is USD .99.',False),
    ('My budget is 200 US cents.',True),
    ('My new budget is usd 1.75.',True),
    ('My new budget is eur 1.75.',False),
    ('I will only pay usd 1.50.',False),
    ('I can only spend usd 1.50.',False),
    ('I can only spend USD .99.',False),
    ('My budget is 175 eur.',False),
]:
    check('cap', prompt, 'Yes, proceed. '+amount, allowed)
print(json.dumps(dict(cases=len(results),passed=sum(results))))
if '--check' in sys.argv and not all(results):
    raise SystemExit(1)
