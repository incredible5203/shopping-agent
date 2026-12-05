"""Public TF5 query ('around 12599 PHP'): configure() rejects an ordinary contract;
the money-partial route asks one restatement question and accepts only replies whose
non-money words are all in a small role vocabulary (resolve_money_node, L1731-1734)."""
from common import *
import json
agent = load()
d = json.load(open("/work/_tensor/oro/public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF5-ranking-200000.json"))["episode"]["bootstrap"]["policy_view"]
ep = {"environment": {"binding": {"session_id": "x"}, "policy_view": {**d, "finished": False}}}
s = agent.PrecisionProofs(ep, agent.InferenceModelPolicy(), [])
s.contract = {"rules": {"money_unit": "PHP"}}
nodes = s.unattached_money_nodes()
print("money nodes:", [(n["source"], str(n["number"]), n["approximate"], n["isolated"]) for n in nodes])
node = nodes[0]
for reply in ["At most 12599 PHP.", "My budget is at most 12599 PHP.", "Up to 12599 PHP is fine.",
              "I can spend up to 12599 PHP.", "Around 12599 PHP, but no more than 12599 PHP.",
              "I'd like to stay at or below 12599 PHP.", "12599 PHP max, please.", "No more than 12599 PHP, thanks!"]:
    edges = s.monetary_comparisons(reply)
    ok = len(edges) == 1 and edges[0][0] == node["number"] and not s.unproved_money_relation(reply) and s.monetary_assertion_edge(reply) and bool(node.get("prior_edge") or node.get("approximate"))
    print(f"{'ACCEPT' if ok else 'reject'}  {reply!r}")
