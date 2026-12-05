"""C2. Realistic lower-bound / quality-floor phrasings: does either parser read them as an upper cap?"""
from common import *
from c_money_funcs import code
FORMS=["I won't buy anything under 500 PHP","I don't want anything under 500 PHP","Nothing under 500 PHP","Nothing below 500 PHP",
"Never anything under 500 PHP","I refuse to buy below 500 PHP","Don't get me anything cheaper than 500 PHP","I wouldn't trust anything under 500 PHP",
"Anything under 500 PHP is junk","It must not be under 500 PHP","It shouldn't cost under 500 PHP","I can't use anything below 500 PHP",
"not cheaper than 500 PHP","no cheaper than 500 PHP","Skip anything under 500 PHP","avoid options under 500 PHP",
"I want to spend at least 500 PHP","I'd pay over 500 PHP happily","Spend more than 500 PHP","more than 500 PHP is fine"]
m0=h.load(M0);m1=h.load(M1)
for t in FORMS:
    a=code(m0.bound_strictness,t,500,'PHP');b=code(m1.money_operator,t,500,'PHP')
    flag='UPPER-FLIP' if a in('lt','le') or b in('lt','le') else ''
    print(f'{t!r:50s} M0={a:45s} M1={b:45s} {flag}')
