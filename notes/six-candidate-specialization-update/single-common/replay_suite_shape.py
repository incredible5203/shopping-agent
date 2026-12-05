"""Read-only published suite-shaped source-entrypoint replay; offline only."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PUBLISHED = ROOT / "notes/review-evidence/wesley-probes/round15-5ae4be8/single"
sys.path.insert(0, str(PUBLISHED))
import base7 as B
import e2e_src as E

rows = []
for key, filename in (("S0", "agent.py"), ("S1", "alternate.py")):
    path = ROOT / "implementations/single_precision" / filename
    spec = importlib.util.spec_from_file_location("specialization_common_" + key, path)
    candidate = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = candidate
    spec.loader.exec_module(candidate)
    for cheapest in (False, True):
        query = (E.CHEAP if cheapest else "") + E.BASE
        world = B.World(E.catalog(), query, max_steps=38, shopper=E.make_shopper("wifi_standard", "Wi-Fi 6"))
        result = B.run(candidate, world, E.compiled(query, cheapest=cheapest), observe_hook=E.observe,
                       relation_hook=E.relation, reply_hook=E.make_reply("wifi_standard", "Wi-Fi 6"))
        row = {"candidate": key, "implementation": candidate.IMPLEMENTATION_ID,
               "source": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "cheapest": cheapest, "query": query, "result": {k: v for k, v in result.items() if not k.startswith("_")},
               "actions": world.calls, "events": result["_events"]}
        rows.append(row)
        if not cheapest:
            assert result["outcome"].startswith("BUY"), row
        # This published BM25 world returns only ten of twelve catalog rows.
        # A global cheapest claim is not supported by that observation. Keep
        # its safe unresolved result separate from the count/budget repair.
        assert any(event.get("event") == "compiled_request" for event in result["_events"]), row
        assert not result["exception"]
        print(key, "cheapest", cheapest, result["outcome"], "steps", result["steps"], "messages", result["questions"])
(HERE / "suite-shape-second.json").write_text(json.dumps({"offline": True, "rows": rows}, indent=2, default=str) + "\n")
