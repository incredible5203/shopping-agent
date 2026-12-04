"""Read-only contract evidence for the six-candidate review assessment.

This parses repository code and historical JSON. It never imports an archived
agent, executes a world, calls inference, or rewrites any prior evidence.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT.parents[1] / "public/oro"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=PUBLIC)


def record(relative):
    payload = (PUBLIC / relative).read_bytes()
    assert git("cat-file", "blob", "HEAD:" + relative) == payload, relative
    return {"path": relative, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}


def evidence():
    registry_path = "subnet/validator/session_registry.py"
    reference_path = "src/agent/environment_agent.py"
    registry = (PUBLIC / registry_path).read_text()
    reference = (PUBLIC / reference_path).read_text()
    response = next(
        node for node in ast.walk(ast.parse(registry))
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
        and node.target.id == "response" and isinstance(node.value, ast.Dict)
        and {key.value for key in node.value.keys if isinstance(key, ast.Constant)}
        == {"observation", "finished", "step"}
    )
    assert "user_message" not in registry
    assert 'response["observations"] = observations' in registry
    assert '"replayed": False' in registry
    assert 'policy.get("opening")' in reference
    assert "reply comes back as the tool result" in reference
    current = {
        "public_commit": git("rev-parse", "HEAD").decode().strip(),
        "sources": [record(registry_path), record(reference_path), record("subnet/tests/world_pack_fixture.py"),
                    record("src/agent/proxy_client.py")],
        "single_call_response_fields": ["observation", "finished", "step", "replayed"],
        "response_assignment_line": response.lineno,
        "batch_additional_field": "observations",
        "legacy_separate_user_message_forwarded": False,
        "reference_reads_opening": True,
        "reference_shopper_reply_channel": "observation returned by the message tool",
        "proxy_post_result": {"success": "data populated, error absent", "failure": "data absent, error dict with kind/status/body",
                              "scope_limit": "A known HTTP error status is distinct from transport uncertainty; it does not itself establish a zero bill."},
        "scope_limit": "This inspected adapter preserves runtime observations. It does not prove that every deployed world lacks unprompted or nested shopper events.",
    }
    historical = []
    for filename in ("TF5-ranking-200000.json", "TF6-recovery-200000.json"):
        relative = "trajectory-viewer/tests/fixtures/oro-episodes/" + filename
        data = json.loads((PUBLIC / relative).read_text())
        episode = data["episode"]
        policy = episode["bootstrap"]["policy_view"]
        tools = []
        for item in policy["tools"]:
            tool = item["function"]
            if tool["name"] in {"add_to_cart", "inspect_cart", "place_test_order"}:
                tools.append({"name": tool["name"], "description": tool["description"],
                              "required": tool["parameters"].get("required", []),
                              "arguments": list(tool["parameters"].get("properties", {}))})
        messages, carts = [], []
        for entry in episode["call_trace"]:
            reply = entry.get("response") or {}
            if reply.get("user_message"):
                messages.append(reply["user_message"])
            for call in reply.get("calls", []):
                outer = call.get("observation") or {}
                result = outer.get("observation", {})
                if isinstance(result, dict) and "cart" in result:
                    carts.append({"top_fields": list(result), "lines": result["cart"]})
        assert carts and all("quantity" not in line for cart in carts for line in cart["lines"])
        assert messages
        historical.append({"file": record(relative), "schema": data["schema_version"],
                           "query": policy["query"], "tools": tools,
                           "response_fields": list(episode["call_trace"][0]["response"]),
                           "separate_shopper_messages": messages,
                           "cart_observations": carts,
                           "compatibility_limit": "Historical response transport is not the inspected current adapter. Tool shapes remain useful grounded compatibility cases, not a live production replay."})
    nested_controls = []
    for relative, function in (
        ("tests/test_single_alternate_contracts.py", "test_nested_actual_shopper_withdrawal_is_contract_scoped"),
        ("tests/test_multi_alternate_contracts.py", "test_nonterminal_refusal_requires_effect_declaration_and_scoped_revision"),
        ("tests/test_mixed_semantic_update.py", "test_entrypoint_nested_budget_revision_and_refusal_complete"),
    ):
        payload = (ROOT / relative).read_bytes()
        node = next(node for node in ast.walk(ast.parse(payload)) if isinstance(node, ast.FunctionDef) and node.name == function)
        nested_controls.append({"path": relative, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest(),
                                "function": function, "line": node.lineno,
                                "scope": "Existing scripted private contract; nested declared shopper evidence, not the old separate response channel or a universal live-world guarantee."})
    return {"scope": "Pinned local reference and recorded-fixture evidence; no live-world prevalence or universal message-channel claim.",
            "current_adapter": current, "historical_fixtures": historical,
            "existing_private_nested_authority_controls": nested_controls,
            "planning_boundaries": [
                "A cart-view capability does not itself declare a mandatory final-total tool or extra charges.",
                "A price-only path still needs current exact offer price, currency, quantity and observed cart scope; declared charges or quote duties cannot be bypassed.",
                "The TF5 request asks for one choice that is not strictly dominated. Delivering an entire frontier is a separate request/interface.",
                "Tool output text is not shopper authority merely because it contains a shopper-like instruction. Use the actual declared channel or fresh scoped confirmation.",
                "Neither an incomplete BM25 search nor a generic delivered business error proves no-fit or no-order."
            ]}


if __name__ == "__main__":
    output = Path(__file__).with_name("contracts.json")
    result = evidence()
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"output": str(output.relative_to(ROOT)),
                      "public_commit": result["current_adapter"]["public_commit"],
                      "historical_fixtures": len(result["historical_fixtures"])}))
