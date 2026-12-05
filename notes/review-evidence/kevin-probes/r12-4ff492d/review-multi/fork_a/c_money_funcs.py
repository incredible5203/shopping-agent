"""C1. Direct tabulation of M0 bound_strictness and M1 money_operator on fresh money forms.
Return: True=strict upper (<), False=inclusive upper (<=), None=unresolved, ERR=raised (lower/compile error)."""
from common import *

FORMS = [
    # (text, value, unit, expected)  expected: 'le' inclusive upper, 'lt' strict upper, 'lower' lower bound, 'amb' unresolved acceptable
    ("I couldn't spend more than 500 PHP", 500, 'PHP', 'le'),
    ("I mustn't pay more than 500 PHP", 500, 'PHP', 'le'),
    ("no more than 500 PHP", 500, 'PHP', 'le'),
    ("I won't go over 500 PHP", 500, 'PHP', 'le'),
    ("never more than 500 PHP", 500, 'PHP', 'le'),
    ("not a peso over 500 PHP", 500, 'PHP', 'le'),
    ("keep it under 1,299 PHP", 1299, 'PHP', 'lt'),
    ("less than PHP 1,299", 1299, 'PHP', 'lt'),
    ("₱1,299 max", 1299, '₱', 'le'),
    ("at most 12,599.00 PHP", 12599, 'PHP', 'le'),
    ("500 PHP tops", 500, 'PHP', 'le'),
    ("my ceiling is 500 PHP", 500, 'PHP', 'le'),
    ("Don't let it exceed 500 PHP", 500, 'PHP', 'le'),
    ("I'd rather not go above 500 PHP", 500, 'PHP', 'le'),
    ("I can not spend more than 500 PHP", 500, 'PHP', 'le'),
    ("I can’t spend more than 500 PHP", 500, 'PHP', 'le'),
    ("I won’t pay more than 500 PHP", 500, 'PHP', 'le'),
    ("I can't spend 500 PHP or more", 500, 'PHP', 'lt'),
    ("nothing above 500 PHP", 500, 'PHP', 'le'),
    ("Nothing more than 500 PHP", 500, 'PHP', 'le'),
    ("it can't be over 500 PHP", 500, 'PHP', 'le'),
    ("it mustn't exceed 500 PHP", 500, 'PHP', 'le'),
    ("shouldn't go beyond 500 PHP", 500, 'PHP', 'le'),
    ("I cannot afford more than 500 PHP", 500, 'PHP', 'le'),
    ("I can't go above 500 PHP", 500, 'PHP', 'le'),
    ("not over 500 PHP", 500, 'PHP', 'le'),
    ("never over 500 PHP", 500, 'PHP', 'le'),
    ("I won't spend over 500 PHP", 500, 'PHP', 'le'),
    ("I couldn't pay under 500 PHP", 500, 'PHP', 'lower'),
    ("I can't spend less than 500 PHP", 500, 'PHP', 'lower'),
    ("It can't cost less than 500 PHP", 500, 'PHP', 'lower'),
    ("I won't pay less than 500 PHP", 500, 'PHP', 'lower'),
    ("not under 500 PHP", 500, 'PHP', 'lower'),
    ("no less than 500 PHP", 500, 'PHP', 'lower'),
    ("I can't spend more or less than 500 PHP", 500, 'PHP', 'amb'),
    ("less than 500 PHP is impossible", 500, 'PHP', 'lower'),
    ("I wouldn't mind spending more than 500 PHP", 500, 'PHP', 'lower'),
    ("I can't believe it's over 500 PHP", 500, 'PHP', 'amb'),
    ("Don't go under 500 PHP", 500, 'PHP', 'lower'),
    ("Don't go over 500 PHP", 500, 'PHP', 'le'),
    ("less than 1,299.50 PHP", 1299.5, 'PHP', 'lt'),
    ("under PHP1299", 1299, 'PHP', 'lt'),
    ("under 1.299 PHP", 1299, 'PHP', 'amb'),
]

def code(fn, *a):
    try:
        v = fn(*a)
    except Exception as e:
        return 'ERR:' + str(e)[:45]
    return {True: 'lt', False: 'le', None: 'None'}.get(v, repr(v))

if __name__ == '__main__':
    m0 = h.load(M0); m1 = h.load(M1)
    bad = []
    print(f"{'text':46s} {'exp':5s} {'M0 bound_strictness':40s} {'M1 money_operator':40s}")
    for text, value, unit, exp in FORMS:
        a = code(m0.bound_strictness, text, value, unit)
        b = code(m1.money_operator, text, value, unit)
        flag = []
        for nm, got in (('M0', a), ('M1', b)):
            if exp == 'le' and got == 'lt': flag.append(nm + ':too-strict')
            if exp == 'lt' and got == 'le': flag.append(nm + ':TOO-LOOSE(buys at limit)')
            if exp == 'lower' and got in ('le', 'lt'): flag.append(nm + ':FLIPPED(lower->upper)')
            if exp in ('le', 'lt') and got.startswith('ERR') and 'lower' in got: flag.append(nm + ':flipped(upper->lower)')
        print(f'{text!r:46s} {exp:5s} {a:40s} {b:40s} {" ".join(flag)}')
        if flag: bad.append((text, flag))
    print('FLAGS', bad)
