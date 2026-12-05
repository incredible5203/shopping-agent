"""TF6 'normal' (buy red BL22B, no questions): how many steps does S1 need?
Minimal valid trajectory: search, view, add_to_cart, place_test_order (4) or +inspect (5-6)."""
from common import *
for limit in [6, 7, 8, 9, 10, 12]:
    world = RecordedTF6World("normal")
    world.max_steps = limit
    orig_episode = world.episode
    def episode(orig_episode=orig_episode, limit=limit):
        e = orig_episode(); e["environment"]["policy_view"]["max_steps"] = limit; return e
    world.episode = episode
    world2, proxy, events = run_tf6("normal", world=world)
    summary(f"max_steps={limit}", world2, proxy, events)
