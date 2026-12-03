"""Offline policy/profile regression tests; never call inference or winner code."""

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "public" / "oro"))
SPEC = importlib.util.spec_from_file_location("private_oro_agent", Path(__file__).resolve().parents[1] / "agent.py")
agent = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = agent
SPEC.loader.exec_module(agent)


def product(identifier, title="Cotton shirt", category="Clothing", attributes=None, **extra):
    return {"product_id": identifier, "title": title, "category": category, "attributes": attributes if attributes is not None else {"Colour": "red", "Fit": "relaxed"}, **extra}


def open_product(profile, record):
    profile.ingest(record, role="detail", source="read")


def test_rows_and_ids_never_establish_a_store_domain():
    profile = agent.StoreProfile()
    records = [product(f"electronics-computer-{i}") for i in range(4)]
    profile.ingest({"products": records}, role="search")
    assert profile.summary()["opened_products"] == 0
    assert profile.summary()["catalog_type"] == "undetermined"
    for record in records:
        # Misleading shop metadata and category labels cannot outweigh products.
        record.update(category="Electronics", shop_name="Laptop World", currency="USD")
        open_product(profile, record)
    summary = profile.summary()
    assert summary["catalog_type"] == "apparel"
    assert summary["domain_counts"] == {"apparel": 4}


def test_category_is_not_inferred_from_constant_metadata():
    profile = agent.StoreProfile()
    for number in range(3):
        record = product(str(number))
        del record["category"]
        record.update(currency="USD", availability="Available", vendor="Same Shop")
        open_product(profile, record)
    assert profile.summary()["categories"][0]["label"] == "<category unobserved>"


def test_heterogeneous_store_uses_category_local_prevalence():
    profile = agent.StoreProfile()
    for number in range(3):
        open_product(profile, product(f"shirt-{number}", attributes={"Colour": "blue", "Fit": "slim", **({"Monogram": "yes"} if number == 0 else {})}))
    for number in range(3):
        open_product(profile, product(f"laptop-{number}", "Laptop computer", "Computers", {"RAM": "16 GB", "Processor": "Example"}))
    summary = profile.summary()
    assert summary["heterogeneous"] is True
    assert summary["catalog_type"] == "mixed"
    groups = {entry["label"]: entry for entry in summary["categories"]}
    fashion = {entry["key"]: entry for entry in groups["Clothing"]["attribute_prevalence"]}
    computers = {entry["key"]: entry for entry in groups["Computers"]["attribute_prevalence"]}
    assert fashion["Colour"]["share"] == 1
    assert fashion["Monogram"]["share"] == 0.333
    assert fashion["Monogram"]["question_priority"] == "uncertain"
    assert computers["RAM"]["share"] == 1
    assert "Colour" not in computers


def test_sparse_or_ambiguous_evidence_stays_uncertain():
    profile = agent.StoreProfile()
    open_product(profile, product("one", "Item 123", "Electronics", {"Color": "blue"}))
    summary = profile.summary()
    assert summary["catalog_type"] == "undetermined"
    assert summary["confidence"] == "low"
    assert summary["domain_counts"] == {"unknown": 1}
    assert summary["categories"][0]["attribute_prevalence"][0]["question_priority"] == "uncertain"
    # Conflicting equally strong nouns are not forcibly assigned to one domain.
    assert agent._domain(agent.Product("x", "Shirt camera", attributes={})) == ("unknown", 0.0)


def test_duplicate_product_opens_do_not_inflate_sample_or_attribute_counts():
    profile = agent.StoreProfile()
    record = product("one", attributes={"bodyColour": "navy", "handle_colour": "white"})
    open_product(profile, record)
    open_product(profile, record)
    profile.ingest({"products": [product("one", attributes={"Colour": "wrong summary"})]}, role="search")
    summary = profile.summary()
    assert summary["opened_products"] == 1
    attrs = summary["categories"][0]["attribute_prevalence"]
    assert len(attrs) == 2
    assert all(entry["count"] == 1 for entry in attrs)
    assert profile.products["one"].attributes == record["attributes"]


def test_changed_observation_replaces_stale_evidence_and_requests_review():
    profile = agent.StoreProfile()
    for number in range(3):
        open_product(profile, product(str(number)))
    open_product(profile, product("0", "Laptop computer", "Computers", {"RAM": "32 GB", "Processor": "Fast"}))
    summary = profile.summary()
    assert summary["opened_products"] == 3
    assert summary["requires_reprofile"] is True
    assert profile.products["0"].attributes == {"RAM": "32 GB", "Processor": "Fast"}
    open_product(profile, product("4", "Laptop", "Computers", {"RAM": "16 GB"}))
    open_product(profile, product("5", "Laptop", "Computers", {"RAM": "8 GB"}))
    assert profile.summary()["requires_reprofile"] is False
    assert profile.summary()["catalog_type"] == "mixed"


def test_product_attribute_lists_and_context_identifier_are_supported():
    profile = agent.StoreProfile()
    profile.ingest({"title": "Linen shirt", "properties": [{"name": "Fit", "value": "regular"}, {"key": "bodyColour", "values": ["blue", "green"]}]}, role="detail", args={"listing_id": "opaque-42"})
    assert profile.products["opaque-42"].attributes == {"Fit": "regular", "bodyColour": ["blue", "green"]}


def search(profile, query, ids, *, total=None, **args):
    profile.ingest({"results": [product(identifier) for identifier in ids], "total": len(ids) if total is None else total}, role="search", source="find", args={"query": query, **args}, query_field="query")


def test_any_word_semantics_require_observed_compatible_query_evidence():
    profile = agent.StoreProfile()
    search(profile, "red", ["a"])
    search(profile, "red blue", ["a", "b"])
    assert profile.search_behavior() == {"mode": "any_word", "confidence": "observed", "pairs": 1}


def test_all_word_semantics_and_contradiction_downgrade():
    profile = agent.StoreProfile()
    search(profile, "shirt", ["a", "b"])
    search(profile, "shirt red", ["a"])
    assert profile.search_behavior()["mode"] == "all_words"
    search(profile, "blue", ["c"])
    search(profile, "blue green", ["c", "d"])
    assert profile.search_behavior()["mode"] == "unknown"
    assert profile.search_behavior()["confidence"] == "conflicting"


def test_equal_counts_different_filters_or_later_pages_cannot_prove_semantics():
    profile = agent.StoreProfile()
    search(profile, "shirt", ["a"])
    search(profile, "shirt red", ["a"])
    search(profile, "shirt red blue", ["a", "b"], category="Elsewhere")
    search(profile, "shirt green", ["a", "c"], offset=1)
    search(profile, "shirt yellow", ["a", "c"], cursor="1")
    assert profile.search_behavior()["mode"] == "unknown"
    assert len(profile.searches) == 3


def test_incomplete_count_evidence_is_tentative_and_not_promoted_by_ids():
    profile = agent.StoreProfile()
    search(profile, "red", ["a"], total=40)
    search(profile, "red blue", ["a", "b"], total=100)
    result = profile.search_behavior()
    assert result["mode"] == "any_word"
    assert result["confidence"] == "tentative"
    guidance = agent._guidance(profile, step=2, max_steps=20, target=4, reserve=7, profiling=False, query="shirt")
    assert "semantics are unconfirmed" in guidance


def tool(name, description, properties=None, required=None):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {"type": "object", "properties": properties or {}, "required": required or [], "additionalProperties": False}}}


SEARCH = tool("seek_catalog", "Search products; rows include attributes as summaries.", {"terms": {"type": "string", "description": "Search words"}}, ["terms"])
READ = tool("read_entry", "Read a product page with full specifications and attributes.", {"ref": {"type": "string"}}, ["ref"])
BUY = tool("complete_order", "Checkout the cart and finish the episode.")
ASK = tool("send_note", "Send a message to the shopper.", {"text": {"type": "string"}}, ["text"])


def test_tool_roles_come_from_supplied_schema_including_unusual_names():
    catalog = agent.ToolCatalog([SEARCH, READ, BUY, ASK])
    assert catalog.roles == {"seek_catalog": "search", "read_entry": "detail", "complete_order": "other", "send_note": "message"}
    assert catalog.query_fields["seek_catalog"] == "terms"
    assert [entry["function"]["name"] for entry in catalog.profiling_tools] == ["seek_catalog", "read_entry", "send_note"]
    # A store without a confidently recognized full-record tool remains usable.
    assert agent.ToolCatalog([tool("opaque", "Execute the provided action")]).profiling_tools == []


def test_schema_validation_checks_constraints_references_and_composition():
    schema = {"type": "object", "$defs": {"id": {"type": "string", "pattern": "^P-", "minLength": 3}}, "properties": {"id": {"$ref": "#/$defs/id"}, "quantity": {"type": "integer", "minimum": 1, "maximum": 3}, "mode": {"enum": ["add", "remove"]}, "choices": {"type": "array", "items": {"type": "string"}, "uniqueItems": True}}, "required": ["id", "quantity", "mode"], "additionalProperties": False}
    assert not agent._schema_errors({"id": "P-1", "quantity": 2, "mode": "add"}, schema)
    errors = agent._schema_errors({"id": "bad", "quantity": True, "mode": "invented", "extra": 1, "choices": ["x", "x"]}, schema)
    assert len(errors) >= 5
    assert agent._schema_errors({}, {"oneOf": [{"type": "object"}, {"type": "object"}]})
    assert not agent._schema_errors("x", {"anyOf": [{"type": "integer"}, {"type": "string"}]})
    assert agent._schema_errors(1, {"$ref": "https://example.invalid/schema"})


def problem(max_steps=8, tools=None, *, finished=False, query="Buy a shirt."):
    return {"environment": {"binding": {"session_id": "private-test", "token": "test-binding", "epoch": "test-epoch"}, "policy_view": {"query": query, "opening": None, "tools": tools or [SEARCH, READ, BUY, ASK], "max_steps": max_steps, "finished": finished}}}


def completion(*calls):
    return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"call-{index}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}} for index, (name, args) in enumerate(calls)]}}]}


@pytest.fixture
def proxy(monkeypatch):
    requests = []
    inference = []
    environment = []

    def post(path, json_data=None, **_):
        requests.append((path, copy.deepcopy(json_data)))
        if path == "/inference/chat/completions":
            assert inference, "unexpected live/infinite inference attempt"
            return inference.pop(0)
        assert path == "/environment/call"
        assert environment, "unexpected environment action"
        return environment.pop(0)

    monkeypatch.setattr(agent._proxy, "post", post)
    return requests, inference, environment


def test_single_call_per_step_and_stop_immediately_when_finished(proxy):
    requests, inference, environment = proxy
    inference.append(completion(("send_note", {"text": "hello"}), ("send_note", {"text": "stale second call"})))
    environment.append({"finished": True, "observation": {"reply": "done"}})
    result = agent.agent_main(problem(tools=[ASK]))
    calls = [body for path, body in requests if path == "/environment/call"]
    assert calls == [{"session_id": "private-test", "token": "test-binding", "epoch": "test-epoch", "step": 1, "action": {"name": "send_note", "args": {"text": "hello"}}}]
    assert len(result) == 1
    assert result[0]["environment_result"]["finished"] is True
    assert requests[0][1]["parallel_tool_calls"] is False


def test_step_limit_and_no_inference_for_finished_or_zero_budget(proxy):
    requests, inference, environment = proxy
    assert agent.agent_main(problem(finished=True)) == []
    assert agent.agent_main(problem(max_steps=0)) == []
    assert requests == []
    for _ in range(2):
        inference.append(completion(("send_note", {"text": "hello"})))
        environment.append({"finished": False, "observation": {"reply": "continue"}})
    agent.agent_main(problem(max_steps=2, tools=[ASK]))
    calls = [body for path, body in requests if path == "/environment/call"]
    assert [body["step"] for body in calls] == [1, 2]


def test_invalid_or_invented_actions_never_reach_environment(proxy):
    requests, inference, environment = proxy
    inference += [completion(("invented_shop_tool", {})), completion(("send_note", {"invented_field": "x"})), completion(("send_note", {"text": "valid"}))]
    environment.append({"finished": True, "observation": {"reply": "done"}})
    agent.agent_main(problem(tools=[ASK]))
    calls = [body for path, body in requests if path == "/environment/call"]
    assert len(calls) == 1
    assert calls[0]["step"] == 1
    assert calls[0]["action"]["args"] == {"text": "valid"}


def test_initial_review_guidance_then_releases_strategy(proxy):
    requests, inference, environment = proxy
    inference.append(completion(("seek_catalog", {"terms": "shirt"})))
    environment.append({"finished": False, "observation": {"results": [product(str(i)) for i in range(4)], "total": 4}})
    for number in range(4):
        inference.append(completion(("read_entry", {"ref": str(number)})))
        environment.append({"finished": False, "observation": product(str(number))})
    inference.append(completion(("complete_order", {})))
    environment.append({"finished": True, "observation": {"ok": True}})
    agent.agent_main(problem(max_steps=20))
    bodies = [body for path, body in requests if path == "/inference/chat/completions"]
    assert len(bodies) == 6
    assert all({entry["function"]["name"] for entry in body["tools"]} == {"seek_catalog", "read_entry", "send_note", "complete_order"} for body in bodies)
    assert all("INITIAL/REVIEW SAMPLE" in body["messages"][1]["content"] for body in bodies[:5])
    assert "INITIAL/REVIEW SAMPLE" not in bodies[-1]["messages"][1]["content"]
    assert "complete_order" in {entry["function"]["name"] for entry in bodies[-1]["tools"]}
    last_guidance = bodies[-1]["messages"][1]["content"]
    assert '"catalog_type": "apparel"' in last_guidance
    assert '"opened_products": 4' in last_guidance


def test_optional_sampling_stops_at_reserved_steps(proxy):
    requests, inference, environment = proxy
    # With six steps only two samples fit, and search consumes the other read.
    inference += [completion(("seek_catalog", {"terms": "shirt"})), completion(("read_entry", {"ref": "a"})), completion(("read_entry", {"ref": "b"})), completion(("complete_order", {}))]
    environment += [{"finished": False, "observation": {"results": [product("a"), product("b")], "total": 2}}, {"finished": False, "observation": product("a")}, {"finished": False, "observation": product("b")}, {"finished": True, "observation": {"ok": True}}]
    agent.agent_main(problem(max_steps=6))
    bodies = [body for path, body in requests if path == "/inference/chat/completions"]
    assert len(bodies) == 4
    assert "STEP RESERVE ACTIVE" in bodies[-1]["messages"][1]["content"]


def test_failed_environment_action_is_never_replayed(proxy):
    requests, inference, environment = proxy
    inference.append(completion(("send_note", {"text": "hello"})))
    environment.append(None)
    with pytest.raises(RuntimeError, match="not retried"):
        agent.agent_main(problem(tools=[ASK]))
    assert len([body for path, body in requests if path == "/environment/call"]) == 1


def test_three_unusable_model_replies_fail_without_spending_steps(proxy):
    requests, inference, _ = proxy
    inference += [{"choices": [{"message": {"content": "plain answer"}}]} for _ in range(3)]
    with pytest.raises(RuntimeError, match="three invalid inference actions"):
        agent.agent_main(problem(tools=[ASK]))
    assert not any(path == "/environment/call" for path, _ in requests)


def test_sample_configuration_is_bounded_and_budget_aware(monkeypatch):
    monkeypatch.setenv("ORO_PROFILE_SAMPLES", "500")
    assert agent._sample_target(30, 0) == (5, 11)
    monkeypatch.setenv("ORO_PROFILE_SAMPLES", "1")
    assert agent._sample_target(30, 0) == (3, 11)
    assert agent._sample_target(3, 0) == (0, 3)
    monkeypatch.setenv("ORO_PROFILE_SAMPLES", "not an integer")
    assert agent._sample_target(30, 0)[0] == 4


def test_profile_guidance_routes_objective_and_heterogeneity_consistently():
    profile = agent.StoreProfile()
    for number in range(3):
        open_product(profile, product(f"shirt-{number}"))
    for number in range(3):
        open_product(profile, product(f"laptop-{number}", "Laptop", "Computers", {"RAM": "16 GB"}))
    search(profile, "red", ["one"])
    search(profile, "red blue", ["one", "two"])
    guidance = agent._guidance(profile, step=6, max_steps=30, target=4, reserve=11, profiling=False, query="Find the cheapest shirt and laptop.")
    assert "MIXED CATALOG" in guidance
    assert "ANY-word matching" in guidance
    assert "OPTIMIZATION ROUTE" in guidance
    assert "adding terms can broaden results" in guidance
    assert "DOMAIN ROUTE [electronics" in guidance
    assert "exact model and connector compatibility" in guidance
    assert "DOMAIN ROUTE [apparel" in guidance


@pytest.mark.parametrize("shopper_request", ["Before looking at products, read the return policy. Then buy a shirt.", "Read the return policy, then buy a shirt.", "Get the shopper's authorization, then inspect products."])
def test_required_process_tool_is_accessible_before_initial_review(proxy, shopper_request):
    requests, inference, environment = proxy
    policy_read = tool("read_policy", "Read the store's return policy")
    inference += [completion(("read_policy", {})), completion(("read_entry", {"ref": "one"}))]
    environment += [{"finished": False, "observation": {"policy": "Read."}}, {"finished": True, "observation": product("one")}]
    agent.agent_main(problem(max_steps=20, tools=[SEARCH, READ, BUY, ASK, policy_read], query=shopper_request))
    first = next(body for path, body in requests if path == "/inference/chat/completions")
    assert "read_policy" in {entry["function"]["name"] for entry in first["tools"]}
    assert [body["action"]["name"] for path, body in requests if path == "/environment/call"] == ["read_policy", "read_entry"]


def test_shopper_questions_can_happen_during_initial_review(proxy):
    requests, inference, environment = proxy
    inference += [completion(("send_note", {"text": "What fit do you prefer?"})), completion(("read_entry", {"ref": "one"}))]
    environment += [{"finished": False, "observation": {"reply": "Relaxed."}}, {"finished": True, "observation": product("one")}]
    agent.agent_main(problem(max_steps=20))
    assert [body["action"]["name"] for path, body in requests if path == "/environment/call"] == ["send_note", "read_entry"]


def test_soft_deadline_prevents_a_late_environment_action(proxy, monkeypatch):
    requests, inference, _ = proxy
    clock = {"now": 0.0}
    monkeypatch.setattr(agent.time, "monotonic", lambda: clock["now"])
    monkeypatch.setenv("ORO_WALL_BUDGET_SECONDS", "30")
    original = agent._proxy.post

    def slow_inference(path, **kwargs):
        result = original(path, **kwargs)
        clock["now"] = 31.0
        return result

    monkeypatch.setattr(agent._proxy, "post", slow_inference)
    inference.append(completion(("send_note", {"text": "hello"})))
    assert agent.agent_main(problem(tools=[ASK])) == []
    assert not any(path == "/environment/call" for path, _ in requests)
    assert agent._proxy.timeout <= 20.0
    assert agent._proxy.max_retries == 1


def test_released_observation_shapes_work_without_archive_execution():
    # Minimal attribute/title extracts from REIGN released race-42 feedback:
    # 05905c25... step 30, 0a42d58e... step 20, 0cf97ccf... step 26.
    # Tool names, IDs, pagination keys and schemas are not special-cased in agent.
    profile = agent.StoreProfile()
    observations = [
        {"facts": {"boot_shaft_height": "knee boots", "closure": "zip", "material": "rubber", "pattern": "cartoon"}, "id": "p-284d9902c26b", "shelf": "Fall/Winter Footwear", "title": "Qivono Childrens Rain Boots Cartoon Cute Comfortable Breathable Waterproof Rain Boots Rubber Anti-Slip Water Shoes For Kids LK2211016 LK2231023"},
        {"facts": {"compartments": "3 divisions", "cookware_diameter_cm": "1", "cookware_material": "plastic", "dinner_plate_type": "bread & butter plates", "material": "plastic", "shape": "oval"}, "id": "p-de5361e7a400", "shelf": "Plates", "title": "iPlastic. Plastic Plate 3 Division High quality branded plate #9849 (part SI5031)"},
        {"facts": {"capacity": "32GB", "cas-latency": "CL40", "color": "white", "ecc": "non-ecc", "form-factor": "288-pin DIMM", "memory-type": "DDR5 SDRAM", "speed": "5200 MT/s", "voltage": "1.25V"}, "id": "p-769caa008d19", "shelf": "Computer Memory", "title": "32GB 5200MT/S DDR5 CL40 DIMM FURY BEAST WHITE RGB XMP (part VO96675)"},
    ]
    for observation in observations:
        profile.ingest(observation, role="detail", source="schema_described_reader")
    summary = profile.summary()
    assert summary["catalog_type"] == "mixed"
    assert summary["domain_counts"] == {"apparel": 1, "home": 1, "electronics": 1}
    assert profile.products["p-769caa008d19"].attributes["capacity"] == "32GB"
    # A renamed count/continuation shape that is not recognized stays unknown;
    # this cannot falsely establish complete coverage or AND/OR semantics.
    profile.ingest({"continue_with": 2, "num_hits_number": 200, "rows_list": observations}, role="search", source="search", args={"query": "memory"}, query_field="query")
    assert profile.searches[-1].total is None
    assert profile.searches[-1].complete is False


def test_attribute_rows_and_related_summaries_do_not_inflate_opened_products():
    profile = agent.StoreProfile()
    profile.ingest({"id": "p1", "title": "Shirt", "attributes": [{"id": "color-id", "name": "Color", "value": "red"}, {"id": "fit-id", "name": "Fit", "value": "slim"}], "seller": {"id": "seller-id", "name": "Shop"}, "related": [{"id": "p2", "title": "Another shirt"}]}, role="detail")
    assert profile.summary()["opened_products"] == 1
    assert set(profile.products) == {"p1", "p2"}
    assert profile.products["p1"].attributes == {"Color": "red", "Fit": "slim"}


def test_variants_do_not_count_as_independent_product_samples():
    profile = agent.StoreProfile()
    profile.ingest({"id": "p1", "title": "Shirt", "attributes": {"Fit": "regular"}, "variants": [{"id": "sku1", "name": "Blue", "attributes": {"Color": "blue"}}, {"id": "sku2", "name": "Red", "attributes": {"Color": "red"}}]}, role="detail")
    assert profile.summary()["opened_products"] == 1
    assert set(profile.products) == {"p1"}
    # A real comparison of independent full product records still samples both.
    profile.ingest({"products": [product("p2"), product("p3")]}, role="compare")
    assert profile.summary()["opened_products"] == 3


def test_wrapped_identifierless_detail_uses_the_action_identifier():
    profile = agent.StoreProfile()
    profile.ingest({"product": {"title": "Shirt", "attributes": {"Fit": "slim"}}}, role="detail", args={"id": "actual-listing-id"})
    assert profile.summary()["opened_products"] == 1
    assert profile.products["actual-listing-id"].attributes == {"Fit": "slim"}


def test_role_detection_uses_action_intent_and_complete_view_evidence():
    item_schema = {"id": {"type": "string"}}
    supplied = [tool("ShowItem", "Show full product attributes and whether it is available to buy.", item_schema, ["id"]), tool("SearchProductDetails", "Retrieve one listing's full attributes.", item_schema, ["id"]), tool("price_table", "Compare product prices in a summary table."), tool("purchase", "Purchase the selected product.", item_schema, ["id"])]
    roles = agent.ToolCatalog(supplied).roles
    assert roles == {"ShowItem": "detail", "SearchProductDetails": "detail", "price_table": "search", "purchase": "other"}
    profile = agent.StoreProfile()
    profile.ingest({"rows": [{"id": "one", "title": "Shirt", "price": 10}]}, role="compare")
    assert profile.summary()["opened_products"] == 0
    assert agent.ToolCatalog([tool("Act", "Purchase a product. Returns full product attributes.", item_schema, ["id"])]).roles["Act"] == "other"


def test_schema_numbers_use_json_equality_without_boolean_aliasing():
    assert not agent._schema_errors(1.0, {"enum": [1]})
    assert not agent._schema_errors({"quantity": 1.0}, {"const": {"quantity": 1}})
    assert agent._schema_errors(True, {"enum": [1]})
    assert agent._schema_errors([1, 1.0], {"uniqueItems": True})
    assert not agent._schema_errors([1, True], {"uniqueItems": True})
    assert agent._schema_errors(1_000_000_000.1, {"type": "number", "multipleOf": 1})
    assert not agent._schema_errors(0.3, {"type": "number", "multipleOf": 0.1})


def test_contradictory_nested_search_counts_cannot_prove_completeness():
    assert agent._search_metadata({"results": [product("one")], "total": 5, "paging": {"total": 1}}, 1) == (None, False)


def test_context_guard_preserves_evidence_and_blocks_oversized_paid_request(proxy, monkeypatch):
    requests, _, _ = proxy
    monkeypatch.setenv("ORO_MAX_REQUEST_BYTES", "32768")
    oversized = problem(tools=[ASK], query="Required evidence: " + "x" * 40000)
    with pytest.raises(RuntimeError, match="not silently truncated"):
        agent.agent_main(oversized)
    assert requests == []


def test_inference_call_budget_bounds_repeated_episode_spend(proxy, monkeypatch):
    requests, inference, environment = proxy
    monkeypatch.setenv("ORO_MAX_INFERENCE_CALLS", "1")
    inference.append(completion(("send_note", {"text": "hello"})))
    environment.append({"finished": False, "observation": {"reply": "continue"}})
    with pytest.raises(RuntimeError, match="ORO_MAX_INFERENCE_CALLS"):
        agent.agent_main(problem(tools=[ASK]))
    assert len([body for path, body in requests if path == "/inference/chat/completions"]) == 1


def test_changed_detail_format_preserves_history_but_lowers_current_confidence():
    profile = agent.StoreProfile()
    for number in range(3):
        open_product(profile, product(str(number)))
    profile.ingest({"id": "0", "title": "Laptop computer"}, role="detail")
    summary = profile.summary()
    assert summary["opened_products"] == 2
    assert summary["stale_opened_products"] == 1
    assert summary["confidence"] == "low"
    assert summary["requires_reprofile"] is True
    assert profile.products["0"].title == "Laptop computer"
    assert profile.products["0"].attributes == {"Colour": "red", "Fit": "relaxed"}
    open_product(profile, product("0", "Laptop computer", "Computers", {"RAM": "16 GB"}))
    assert profile.summary()["stale_opened_products"] == 0
    assert profile.summary()["opened_products"] == 3
