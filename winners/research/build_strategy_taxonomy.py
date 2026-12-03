"""Build evidence-scoped competition and request strategy research indexes.

This never reads hidden task packs or executes archived competitors. Task
families, product-attribute counts, selection objectives and procedures are
separate concepts. Missing request text remains unknown.
"""
from __future__ import annotations

import collections
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

FEATURES = {
    "Product": ["retrieval", "attribute_sku_verification"],
    "Shop": ["retrieval", "attribute_sku_verification", "same_seller_join"],
    "Voucher": ["retrieval", "attribute_sku_verification", "basket_voucher_arithmetic"],
    "intent_decomposition": ["hard_soft_separation"],
    "retrieval_recall": ["retrieval_coverage"],
    "constraint_satisfaction": ["constraint_conjunction", "clarification_when_stated"],
    "preference_reasoning": ["preference_elicitation", "tradeoff_reasoning"],
    "ranking": ["stated_order_ranking"],
    "recovery": ["state_invalidation", "recovery"],
    "justification": ["evidence_provenance", "supported_explanation"],
    "composed": ["composed_shopper_workflow"],
    "world": ["runtime_schema_adaptation", "request_specific_features_unknown"],
}

# Manual annotations use only the words in the public suite-160 request.
# Stock, category, spending cap and global step/message limits are recorded
# separately, so a single-product-attribute task does not become "multi" merely
# because every valid order must also be in stock and affordable.
PUBLIC_ANNOTATIONS = [
    (["input voltage = 5V"], ["cheapest"], []),
    (["dietary need = halal"], ["cheapest"], []),
    (["packaging type = plastic bottles"], ["cheapest"], []),
    (["table feature = bench seating"], [], []),
    (["frame = rimless"], [], []),
    (["toe style = round toe"], [], []),
    (["pack type = single"], [], []),
    (["material = 100% cotton"], ["cheapest"], []),
    (["occasion/style = formal"], [], []),
    (["material = plastic"], ["cheapest"], []),
    (["packaging type = jar"], [], ["explicit invitation to ask about shopper needs"]),
    (["style = elegant"], [], ["visible context may warrant a focused question; no hidden answer inferred"]),
    (["collar = square neck"], [], ["shopper explicitly undecided about use"]),
    (["screen size >= 43 inches"], [], ["request mentions operating-cost evidence; clarify the required figure"]),
    (["style = walking shoes", "color != black"], [], ["fit/size issue suggested; actual size must be asked or observed"]),
    (["input voltage = 5V", "plug type != 2 pin"], ["cheapest"], []),
    (["table base = solid"], [], []),
    (["dietary need = sugar free"], [], ["shopper asks to see available forms before deciding"]),
    (["material = polyester"], [], []),
    (["pattern = embroidery", "material != leather"], [], []),
    (["fit = regular"], [], []),
    (["size = large", "sleeve length != short"], ["cheapest"], []),
    (["color = brown"], ["cheapest"], []),
    (["color = blue"], [], []),
    (["color = brown", "material != leather"], [], []),
    (["pack type = large serve"], [], []),
    (["style = basic"], [], []),
    (["material = polyester", "arrival before the 15th"], [], ["delivery deadline is separate from listing material"]),
    (["closure = slip-on"], [], ["explicit invitation to ask about use"]),
    (["lens power capacity = +/-6.00", "lens color in {clear, multicolor}"], ["cheapest"], []),
]

PUBLIC_TASK_IDS = [
    "t-0040fbe66b", "t-108fbf1075", "t-19e695ad40", "t-20fcb00ff0", "t-275498f5da",
    "t-2f74bb051d", "t-3254025544", "t-32cbbe307e", "t-3553587b35", "t-38edeb49f9",
    "t-43bc201724", "t-4818b794cc", "t-4c419a2ae3", "t-52bddabbe7", "t-56b3551396",
    "t-58da11237f", "t-6d9462687c", "t-6fd2a792df", "t-9bcd8e8a37", "t-9dd842ad5e",
    "t-a38af7fbd2", "t-a9bf915ffc", "t-b47de9595e", "t-b834e3e526", "t-cfa0144fb0",
    "t-dea5de2a48", "t-e0ee1dc390", "t-e622afe641", "t-fa3dff6e42", "t-fc0b16b797",
]


def load(path: Path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def raw_best(detail: dict | None):
    if not detail:
        return []
    rows = [q for q in detail.get("qualifiers", []) if isinstance(q.get("race_score"), (int, float))]
    if not rows:
        return []
    score = max(q["race_score"] for q in rows)
    return [{k: q.get(k) for k in ("agent_version_id", "agent_name", "miner_hotkey", "version_number", "race_score", "race_rank", "weighted_score", "qualification_type", "is_discarded", "eliminated_at")} for q in rows if q["race_score"] == score]


def family_performance(progress: dict):
    observations = collections.defaultdict(list)
    checks = []
    for run in progress.get("generated_results", []):
        items = run.get("items", {}).get("items", [])
        total = 0.0
        for item in items:
            paid = item.get("paid_reward")
            effective = float(paid) if isinstance(paid, (int, float)) else 0.0
            total += effective
            observations[item.get("family") or "unknown"].append({
                "item_id": item.get("item_id"),
                "eval_run_id": run["identity"]["eval_run_id"],
                "paid_reward": paid,
                "effective_reward": effective,
                "verdict_status": item.get("verdict_status"),
            })
        expected = run.get("items", {}).get("expected_item_count")
        public = run.get("identity", {}).get("score")
        reconstructed = total / expected if expected else None
        checks.append({
            "eval_run_id": run["identity"]["eval_run_id"],
            "expected_items": expected,
            "persisted_items": len(items),
            "public_run_score": public,
            "reconstructed_effective_score": reconstructed,
            "matches_rounding": reconstructed is not None and public is not None and abs(reconstructed - public) <= 0.00011,
        })
    return {
        "families": {k: {
            "validator_observations": len(v),
            "distinct_items": len({o["item_id"] for o in v}),
            "mean_effective_reward": sum(o["effective_reward"] for o in v) / len(v),
            "null_paid_reward_count": sum(o["paid_reward"] is None for o in v),
            "zero_paid_reward_count": sum(o["paid_reward"] == 0 for o in v),
        } for k, v in sorted(observations.items())},
        "run_score_reconstruction": checks,
        "null_reward_policy": "Retain every expected observation; null reward contributes zero when reconstructing the published run mean. Do not equate verdict_status=passed with a positive paid reward.",
    }


def build():
    manifest = load(ROOT / "manifest.json")
    races = []
    all_performance = []
    for race in sorted(manifest["races"], key=lambda r: (r["suite_id"], r["race_number"])):
        rid = race["race_id"]
        progress_path = HERE / "race-progress" / (rid + ".json")
        progress = load(progress_path)
        counts = collections.Counter(p.get("category") or "unknown" for p in (progress or {}).get("problems", []) if p.get("race_id") == rid)
        if race["status"] != "RACE_COMPLETE":
            rollup, confidence, rationale = "cancelled", "not_applicable", "취소된 경주는 우승 및 과제 분포를 배정하지 않는다."
        elif not progress:
            rollup, confidence, rationale = "unknown", "missing_public_response", "공개 경주별 과제 투영을 아직 확보하지 못했다."
        elif len(counts) > 1:
            rollup, confidence, rationale = "mixed_capability_roster", "direct_public_family_counts", "실제 경주별 공개 과제 목록에 둘 이상의 기능 가족이 함께 존재한다."
        elif set(counts) == {"composed"}:
            rollup, confidence, rationale = "composed_capabilities_attribute_count_unknown", "direct_family_label_only", "실제 과제는 composed 가족이지만 원요청과 개별 속성 수는 공개되지 않았다."
        elif set(counts) == {"world"}:
            rollup, confidence, rationale = "unknown_attribute_priority", "opaque_world_label", "world 라벨은 상품 속성 수나 질문·순위·변경 요구를 알려 주지 않는다."
        else:
            rollup, confidence, rationale = "single_public_family_attribute_count_unknown", "direct_family_label_only", "하나의 공개 기능 가족만 확인된다. 상품 속성이 하나라는 뜻은 아니다."
        feature_labels = sorted({f for family in counts for f in FEATURES.get(family, ["unknown"])})
        detail = load(HERE / "race-details" / (rid + ".json"))
        best = raw_best(detail)
        row = {
            "race_id": rid,
            "suite_id": race["suite_id"],
            "race_number": race["race_number"],
            "status": race["status"],
            "macro_classification": rollup,
            "classification_confidence": confidence,
            "classification_reason_ko": rationale,
            "product_attribute_priority": "unknown_unreleased_request" if race["status"] == "RACE_COMPLETE" else "not_applicable",
            "family_counts": dict(sorted(counts.items())),
            "feature_labels": feature_labels,
            "dominant_family": None,
            "dominant_family_reason": "No primary family inferred from a near-balanced or opaque roster.",
            "public_request_text_available": False,
            "evidence": [str(progress_path.relative_to(ROOT))] if progress else [],
            "recorded_api_winner": {"agent_name": race.get("winner_agent_name"), "agent_version_id": race.get("winner_agent_version_id"), "recorded_score": race.get("winner_score")},
            "raw_score_leaders": best,
            "raw_identity_evidence": "research/race-details/" + rid + ".json" if detail else None,
            "raw_leader_matches_recorded_api_winner": any(b["agent_version_id"] == race.get("winner_agent_version_id") for b in best) if best else None,
        }
        if counts and max(counts.values()) / sum(counts.values()) >= 0.7 and len(counts) > 1:
            row["dominant_family"] = counts.most_common(1)[0][0]
            row["dominant_family_reason"] = "At least 70% of directly exposed task-family labels; this does not establish product-attribute priority."
        races.append(row)
        if progress and progress.get("generated_results"):
            perf = family_performance(progress)
            all_performance.append({"race_id": rid, "suite_id": race["suite_id"], "race_number": race["race_number"], "agent_version_id": progress["agent_version_id"], "agent_name": race.get("winner_agent_name"), "source": str(progress_path.relative_to(ROOT)), "identity_role": "recorded_api_winner_not_necessarily_raw_leader", **perf})
        for rawpath in sorted((HERE / "raw-leader-progress").glob(rid + "--*.json")) if (HERE / "raw-leader-progress").exists() else []:
            rawprogress = load(rawpath)
            aid = rawprogress.get("agent_version_id")
            identity = next((b for b in best if b["agent_version_id"] == aid), {})
            perf = family_performance(rawprogress)
            all_performance.append({"race_id": rid, "suite_id": race["suite_id"], "race_number": race["race_number"], "agent_version_id": aid, "agent_name": identity.get("agent_name"), "source": str(rawpath.relative_to(ROOT)), "identity_role": "highest_exposed_raw_score_tie_included", **perf})

    definitions = {
        "snapshot_scope": "The 232 race IDs in the preserved December 3, 2026 archive; later races are outside this research scope.",
        "task_single_attribute": "One discriminating product attribute or one explicitly stated objective after category, stock, price ceiling and global budgets are tracked separately.",
        "task_multi_attribute": "Two or more independently required product attributes, explicit exclusions, or a stated multi-criterion ordering; conjunction and objective ordering remain separate.",
        "task_mixed": "The request or observed replies add clarification, changing state, approval/comparison procedure or evidence duties to product selection; these flags can coexist with single or multi attribute shape.",
        "race_rollup": "A race is a set of tasks. Multiple observed families establish a mixed capability roster; an opaque world/composed label cannot establish each request's attribute count.",
        "single_not_automatic_cheapest": "A spending cap is a hard feasibility condition. Cheapest is optimized only when the shopper states it.",
        "three_prepared_strategy_groups": ["single_precision", "multi_optimizer", "mixed_adaptive"],
        "no_hidden_reconstruction": "Do not infer missing request text from feedback, IDs, winner names, practice goals or code defaults.",
    }
    out = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "definitions": definitions, "coverage": dict(collections.Counter(r["macro_classification"] for r in races)), "races": races}
    (HERE / "strategy-taxonomy.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    (HERE / "family-performance.json").write_text(json.dumps({"scope": "Released results for archived API winners and separately retrieved raw leaders; not all entrants and not causal ablation evidence.", "records": all_performance}, ensure_ascii=False, indent=2) + "\n")

    suite = load(ROOT / "raw" / "suite-160-problems.json")
    tasks = suite["qualifying_tasks"]
    assert len(tasks) == len(PUBLIC_ANNOTATIONS) == 30
    assert [t["task_id"] for t in tasks] == PUBLIC_TASK_IDS, "Public roster order changed; review manual annotations."
    annotated = []
    for task, (attrs, objectives, flags) in zip(tasks, PUBLIC_ANNOTATIONS):
        row = {
            "task_id": task["task_id"],
            "scope": "public_qualifying_request_only_not_race",
            "goal_text": task["goal_text"],
            "visible_specific_constraints": attrs,
            "visible_attribute_shape": "single" if len(attrs) == 1 else "multi",
            "explicit_objectives": objectives,
            "contextual_review_flags": flags,
            "latent_requirements": "unknown_until_shop_reply_or_tool_evidence",
            "common_requirements": {"in_stock": True, "budget_unit": "US cents", "message_limit": 3, "step_limit": 38, "no_fit_action": "decline_without_substitute"},
            "prepared_strategy": "mixed_adaptive" if flags else "multi_optimizer" if len(attrs) > 1 or objectives else "single_precision",
        }
        annotated.append(row)
    (HERE / "public-request-taxonomy.json").write_text(json.dumps({"source": "raw/suite-160-problems.json", "manual_scope": "Visible request annotations; contextual flags are investigation priorities, not hidden grader requirements.", "counts": dict(collections.Counter(t["visible_attribute_shape"] for t in annotated)), "strategy_counts": dict(collections.Counter(t["prepared_strategy"] for t in annotated)), "tasks": annotated}, ensure_ascii=False, indent=2) + "\n")

    lines = ["# 매 경쟁의 기능 분류와 근거", "", "원본 232경주를 빠짐없이 나열했다. `혼합`은 실제 과제 가족의 혼합을 뜻한다. 속성 수 비공개를 단일/다중이라고 추정하지 않았다. 기록상 winner와 한 경주 원점수 최상위를 따로 보존한다.", "", "| suite / race | 상태·대분류 | 실제 과제 가족 수 | 기록상 winner | 공개 원점수 최상위 |", "|---|---|---|---|---|"]
    labels = {"cancelled": "취소", "mixed_capability_roster": "혼합 기능", "composed_capabilities_attribute_count_unknown": "복합 기능 / 속성 수 미공개", "unknown_attribute_priority": "속성 우선도 미공개", "unknown": "자료 미확보", "single_public_family_attribute_count_unknown": "단일 가족 / 속성 수 미공개"}
    for r in races:
        fam = "; ".join(f"{k}:{v}" for k,v in r["family_counts"].items()) or "—"
        winner = r["recorded_api_winner"].get("agent_name") or "—"
        best = ", ".join(f"{b['agent_name']} ({b['race_score']:.4f})" for b in r["raw_score_leaders"]) or ("—" if r["status"] != "RACE_COMPLETE" else "세부자료 수집 중")
        src = f"../research/race-progress/{r['race_id']}.json"
        label = f"[{r['suite_id']} / {r['race_number']}]({src})" if r["evidence"] else f"{r['suite_id']} / {r['race_number']}"
        lines.append(f"| {label} | {labels[r['macro_classification']]} | {fam} | {winner.replace('|','/')} | {best.replace('|','/')} |")
    (ROOT / "notes" / "competition-functional-index-ko.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"race_coverage": out["coverage"], "performance_records": len(all_performance), "public_request_counts": dict(collections.Counter(t["visible_attribute_shape"] for t in annotated))}, ensure_ascii=False))


if __name__ == "__main__":
    build()
