from hx1 import *
from t_tf6_trigger_x1 import World
base = 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. {c}, keep the budget and stock requirement firm; try another color of the same model before changing models.'
for c, trig in [('If that exact model/color disappears', True), ('If that exact model/color disappears', False), ('If the red BL22B disappears', True)]:
    m = load('new'); w = World('normal', query=base.format(c=c)); run(m, w, TModel(w, lambda q: trigger_goals(q, quote=c, trigger=trig)))
    print('X1 normal "%s" trigger=%s -> %s' % (c, trig, summary(m and w, m._captured[-1]).split('\n')[0]))
