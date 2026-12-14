"""Reading A of the v0 review under no difference between the agents: how often the gap on tasks of four items or
more, less the gap on one-item tasks, reaches 15 points by chance. Four independent binomial shares (within and
between, for each size) with the same rate; the shared reference run is ignored, which overstates the spread a
little.

usage: python3 -I -B reading_a_null_kevin.py
"""
import random

random.seed(1)


def p_false(p1, n1, p4, n4, draws=50000):
    hit = 0
    for _ in range(draws):
        s = [sum(random.random() < p for _ in range(n)) / n for p, n in ((p1, n1), (p1, n1), (p4, n4), (p4, n4))]
        hit += ((s[2] - s[3]) - (s[0] - s[1])) * 100 >= 15
    return hit / draws


print('race 53 sizes and rates (21 tasks at 52.4%, 22 at 86.4%):', round(p_false(0.524, 21, 0.864, 22), 3))
print('races 51-53 rates at one race size (29 at 60.2%, 18 at 79.6%):', round(p_false(0.602, 29, 0.796, 18), 3))
