"""E9: deterministic money_operator on ordinary budget phrasings (no model). None => unresolved; ValueError => rejected.
Either outcome makes an ordinary compile fail validation and enter the money-debt path, which closes only on a
'Replace "<quote>" with ...' shopper answer unless upper direction is already proven (settle_monetary_gap)."""
from harness import load
m = load()
PHRASES = ["I need headphones at or below 459 PHP, in stock.", "Want a gaming monitor around 12599 PHP, in stock.",
 "I have a 500 PHP budget.", "My budget is 500 PHP.", "Budget: 500 PHP.", "Keep it under 500 PHP.", "500 PHP max.",
 "I can't spend more than 500 PHP.", "I won't pay more than 500 PHP.", "It shouldn't cost more than 500 PHP.",
 "Nothing over 500 PHP.", "500 PHP is the most I'll pay.", "I'd like to stay below 500 PHP.", "Spend no more than 500 PHP.",
 "Under 500 PHP please.", "Price must not exceed 500 PHP.", "Ideally about 500 PHP.", "Max 500 PHP.", "Maximum 500 PHP.",
 "I can spend up to 500 PHP.", "Something under 500 PHP total.", "Not more than 500 PHP in total."]
for p in PHRASES:
    try: r = m.money_operator(p, 500 if '500' in p else (459 if '459' in p else 12599), 'PHP', {})
    except ValueError as e: r = 'ValueError: ' + str(e)
    try: up = m.has_upper_money_direction(p, 500 if '500' in p else (459 if '459' in p else 12599), 'PHP', {})
    except Exception as e: up = repr(e)
    print(f"{p!r:55} money_operator -> {r!r:60} upper_direction_proven={up}")
