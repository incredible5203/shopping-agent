"""Network-free controls for fixture reconstruction, grading, allocation and terminal vocabulary."""
from collections import Counter
import copy
from hashlib import sha256
import json
from pathlib import Path
import sys
import types
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import FROZEN, PINS, Shop, schedule, stage
from build import build, encode
from check import check
from history import leaders


class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel = schedule()

    def test_build(self):
        self.assertEqual(sha256(b"".join(map(encode, build()))).hexdigest(), FROZEN)

    def test_allocation(self):
        for key, n, size in (("race", 12, 45), ("family", 36, 15), ("mode", 12, 45)):
            amounts = Counter((c[key],c["wording"]) for c in self.panel)
            self.assertEqual(len(amounts), n)
            self.assertEqual(set(amounts.values()), {size})
        self.assertEqual(len(set(c["task"] for c in self.panel)), 540)
        self.assertEqual({c["race"] for c in self.panel[:6]}, set(range(52,58)))
        self.assertTrue(all(c["wording"] == "observed" for c in self.panel[:6]))

    def test_every_shop(self):
        for case in self.panel:
            check(case)

    def test_only_terminal_descriptions_differ(self):
        for c in self.panel:
            a = Shop(dict(c, wording="observed")).episode()
            b = Shop(dict(c, wording="plain")).episode()
            modified = []
            for ta,tb in zip(a["environment"]["policy_view"]["tools"], b["environment"]["policy_view"]["tools"], strict=True):
                if ta != tb:
                    modified.append(ta["function"]["name"])
                    ta["function"]["description"] = tb["function"]["description"]
            self.assertEqual(set(modified), {"submit_purchase","decline"})
            self.assertEqual(a,b)
            text = json.dumps(a)
            for private in (c["task"], c["family"], "episode_result_id", "paid_reward", "verdict_status"):
                self.assertNotIn(private, text)
            for p in c["products"]:
                self.assertNotIn(p["id"], text)

    def test_f5_with_identical_role_assignments(self):
        # Hold role inference constant to test the frozen post-processor in isolation.
        m = types.ModuleType("offline_role_check")
        sys.modules[m.__name__] = m
        try:
            exec(stage()["f5v5"], m.__dict__)
            for wording, blocked in (("observed", True), ("plain", False)):
                case = dict(self.panel[0], wording=wording)
                agent = m.Loom(Shop(case).episode())
                roles = {"buy":"submit_purchase", "refuse":"decline"}
                agent.roles = copy.deepcopy(roles)
                agent.split_ends({})
                self.assertEqual(agent.roles, roles)
                self.assertEqual(agent.unassigned_end, set(roles.values()) if blocked else set())
        finally:
            del sys.modules[m.__name__]

    def test_history(self):
        field = leaders()
        self.assertEqual(sum(r["entries"] for r in field.values()), 898)
        self.assertEqual(len(PINS), 3)


if __name__ == "__main__":
    unittest.main()
