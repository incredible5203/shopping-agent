#!/usr/bin/env python3
"""Build readable single-file agents and enforce conservative byte limits."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_SOURCE_BYTES = 900_000  # Below both common interpretations of documented 1 MB.
FAMILIES = {
    "single_precision": {"directory": "01_single_precision", "title": "단일 속성 정밀형", "bases": ["06ab8109-0710-7746-8000-ecd14be745d1", "06aa2d6f-df02-7958-8000-680be7bc9809"], "donors": ["C.RONALDO: 관측 기반 검색 확장", "hioro: 속성별 결정론 검증"], "enhancements": ["어느 하드 조건도 순위 벌점으로 바꾸지 않음", "동적 속성명과 사실 출처", "3개 초기 표본과 검증 우선 큐"]},
    "multi_optimizer": {"directory": "02_multi_optimizer", "title": "다중 속성 최적화형", "bases": ["06abd4ae-ccb0-7c12-8000-e2827802cc51", "06ab8109-0710-7746-8000-ecd14be745d1"], "donors": ["Destroyer: 조건·순위·근거 단계 분리", "C.RONALDO: 후보 회수 범위 보완"], "enhancements": ["하드 조건 교집합 후 요청 순서 비교", "단위 불명은 unknown", "Decimal 장바구니·쿠폰 계산", "고정 색상·상품·단위 표 제거", "4개 초기 표본과 비교 우선 큐"]},
    "mixed_adaptive": {"directory": "03_mixed_adaptive", "title": "혼합 적응형", "bases": ["06b105ae-7172-74b7-8000-55560959112a", "06b09b00-4a6a-7ea4-8000-24cdb7213321"], "donors": ["REIGN: 현재 세계의 검색·변경·최종 점검", "Ken: 질문 계획·부정 조건·호환 및 참조 요구"], "enhancements": ["요구·절차·장바구니 revision 분리", "최신 증거만 stale 상태 해제", "수량 변경 뒤 승인 재요구", "질문 및 종료 예산의 의존관계 예약", "5개 초기 표본과 변경·질문 우선 큐"]},
}
FEATURE_SOURCES = [{"version": "06b04862-d027-72e3-8000-e940138627b3", "name": "child", "path": "winners/research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py", "sha256": "b4261eed9381afbdbf7db3f58e88300ebbea701e5bd0e53c9dd1e670c1d5e74c", "review": "winners/notes/child-hidden-needs-ko.md", "adoption": "Independent observed-field question ledger, one-property questions and item fairness. No learned winner coefficients or claim of established hidden-needs superiority."}]
COMMON_ENHANCEMENTS = ["실제 관측 속성 키·요청 힌트·품목 간 질문 배분과 답변 출처 원장", "필수 승인 예산을 보존하는 단일 속성 질문", "현재 가격·수량별 eligible/excluded/pending 후보 분리", "선언된 최종 비용의 정확한 장바구니·revision 결합 및 낡은 검색 가격 복원 차단"]
COMMON_ENHANCEMENTS += ["계획 패치의 원자적 검증과 속성·절차별 개정 권한", "부작용 없는 구매 검사와 정확한 승인 대상 snapshot", "구매 적격성 후 순위·동률 처리 및 구매/거절 절차 분리", "복수 견적 유지와 상품·SKU·필드별 변경 시점 검사", "추론 전용 제한 재시도·근거 보존 문맥·종료 시간 배분", "프로필 재분류·읽기 쉬운 질문·제한 재질문·관측된 참조와 단위 연결"]


def preflight_source(source: bytes, limit: int = MAX_SOURCE_BYTES) -> dict:
    if len(source) >= limit:
        raise ValueError(f"source is {len(source)} bytes, must be below {limit}")
    text = source.decode("utf-8", errors="strict")
    tree = ast.parse(text)
    prohibited = {"os", "posix", "nt", "subprocess", "commands", "socket", "http", "urllib", "requests", "ctypes", "cffi", "pickle", "shutil", "base64", "binascii", "codecs", "zlib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(alias.name.split(".")[0] in prohibited for alias in node.names):
            raise ValueError("unsupported agent import")
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            allowed = module == "os" and all(a.name in {"getenv", "environ"} for a in node.names) or module in {"os.path", "urllib.parse"}
            if module.split(".")[0] in prohibited and not allowed:
                raise ValueError("unsupported agent import-from")
            if module in {"profile_support", "strategy_engine", "clarification", "mining_runtime"}:
                raise ValueError("submission still depends on private workspace modules")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec", "__import__", "open"}:
            raise ValueError("unsupported dynamic-code/file call")
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id in {"_DOMAINS", "_DOMAIN_ROUTES", "KNOWN_COLOURS", "NEVER_COLOURS"} for t in targets):
                raise ValueError("fixed product/attribute tables must not enter submission")
    entries = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "agent_main"]
    if len(entries) != 1:
        raise ValueError("submission requires one synchronous agent_main")
    return {"bytes": len(source), "sha256": hashlib.sha256(source).hexdigest(), "safety_limit_bytes": limit, "headroom_bytes": limit-len(source), "utf8": True, "syntax": True, "single_entry_point": True, "local_static_checks": True, "server_acceptance_guaranteed": False}


def bundle(family: str) -> bytes:
    nodes = []
    for filename in ("profile_support.py", "strategy_engine.py", "clarification.py", "mining_runtime.py"):
        tree = ast.parse((ROOT / filename).read_text())
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and (node.module == "__future__" or node.module in {"profile_support", "strategy_engine", "clarification"}):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                if any(isinstance(t, ast.Name) and t.id in {"BUILD_FAMILY", "__all__"} for t in targets):
                    continue
            nodes.append(node)
    header = '"""Private ORO submission. Runtime-derived evidence; no archived agent imports."""\nfrom __future__ import annotations\nBUILD_FAMILY = ' + repr(family) + "\n"
    return (header + ast.unparse(ast.Module(body=nodes, type_ignores=[])) + "\n").encode("utf-8")


def load_development_baselines() -> dict[str, dict]:
    """Verify user-designated frozen baselines without replacing their bytes."""
    manifest = json.loads((ROOT / "miners/baselines.json").read_text())
    rows = manifest.get("entries", [])
    commit = manifest.get("selected_from_commit", "")
    if manifest.get("schema_version") != 1 or len(rows) != len(FAMILIES):
        raise ValueError("development baseline registry must contain exactly three entries")
    if not isinstance(commit, str) or len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
        raise ValueError("development baselines require their original full Git commit")
    baselines = {}
    for row in rows:
        family = row.get("family")
        if family not in FAMILIES or family in baselines:
            raise ValueError("development baseline families must be unique and complete")
        folder = Path("miners") / FAMILIES[family]["directory"]
        expected = folder / "baselines/v1/agent.py"
        if row.get("baseline_id") != family + ".v1" or row.get("artifact") != str(expected) or row.get("original_artifact") != str(folder / "agent.py") or row.get("source_commit") != commit:
            raise ValueError("development baseline identity/path does not match its family")
        path = ROOT / expected
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError("development baseline must be a local preserved file")
        payload = path.read_bytes()
        if len(payload) != row.get("bytes") or hashlib.sha256(payload).hexdigest() != row.get("sha256"):
            raise ValueError("development baseline was modified: " + family)
        preflight_source(payload)
        tree = ast.parse(payload)
        policies = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "BUILD_FAMILY" for target in node.targets)]
        if policies != [family]:
            raise ValueError("development baseline contains the wrong family policy")
        baselines[family] = dict(row)
    return baselines


def main():
    development_baselines = load_development_baselines()
    original = json.loads((ROOT / "winners/manifest.json").read_text())
    sources = {r["agent_version_id"]: {"path": f"winners/agents/{r['agent_version_id']}/agent.py", "sha256": r["sha256"], "name": r["agent_name"]} for r in original["agents"]}
    extra_path = ROOT / "winners/research/additional-source-manifest.json"
    if extra_path.exists():
        for r in json.loads(extra_path.read_text())["records"]:
            if r.get("download_status") == "downloaded":
                sources[r["agent_version_id"]] = {"path": f"winners/research/raw-leaders/{r['agent_version_id']}/agent.py", "sha256": r["sha256"], "name": r["agent_name"]}
    records = []
    for family, spec in FAMILIES.items():
        folder = ROOT / "miners" / spec["directory"]
        folder.mkdir(parents=True, exist_ok=True)
        source = bundle(family)
        preflight = preflight_source(source)
        (folder / "agent.py").write_bytes(source)
        bases = [{"version": version, **sources[version]} for version in spec["bases"]]
        baseline = development_baselines[family]
        role = "development_baseline" if preflight["sha256"] == baseline["sha256"] else "development_candidate"
        enhancements = spec["enhancements"] + COMMON_ENHANCEMENTS
        record = {"family": family, "title": spec["title"], "artifact": str((folder / 'agent.py').relative_to(ROOT)), "role": role, "development_baseline": baseline, "derivation": "Reviewed winner mechanisms independently reimplemented; original winner files are preserved as research baselines. This is not a literal source fork or a measured performance descendant.", "baseline_sources_role": "historical_research_donors", "baseline_sources": bases, "feature_sources": FEATURE_SOURCES, "mechanisms": spec["donors"], "enhancements": enhancements, "preflight": preflight, "practice_evaluated": False, "submitted": False}
        (folder / "registry.json").write_text(json.dumps(record, indent=2, ensure_ascii=False)+"\n")
        (folder / "README.md").write_text(f"# {spec['title']}\n\n이 분류의 향후 갱신은 **`{baseline['baseline_id']}` 기초마이너**에서 출발합니다. 기준본은 [baselines/v1/agent.py](baselines/v1/agent.py)에 원래 바이트 그대로 보존했습니다. 선택한 코드의 Git commit은 `{baseline['source_commit']}`이고 SHA-256은 `{baseline['sha256']}`입니다.\n\n현재 개발·제출 파일은 이 디렉터리의 `agent.py` 한 파일입니다. {len(source):,} UTF-8 bytes이며 안전 한도 {MAX_SOURCE_BYTES:,} bytes보다 작습니다. 상태는 `{role}`입니다. 기준본을 덮어쓰지 말고 공통 소스와 현재 개발 파일을 갱신하여 기준본과 비교합니다. [갱신 규칙](../../notes/development-baselines-ko.md)을 따릅니다.\n\n" + "\n".join("- " + item for item in spec["donors"] + enhancements) + "\n\nchild의 숨은 요구 검출 우월성은 아직 입증되지 않았습니다. 이번 후보는 [공개 근거와 코드 검토](../../winners/notes/child-hidden-needs-ko.md)에서 확인한 질문 절차를 독립적으로 보강한 실험 후보이며, 원본의 학습 계수는 사용하지 않습니다. [세부 요구·통합 수량·가격 대책](../../notes/competition-requirements-and-variants-ko.md)을 함께 봅니다.\n\n`registry.json`의 `development_baseline`은 실제 갱신 기초이고, `baseline_sources`는 역사적 winner 연구 출처이며 `feature_sources`는 추가 기능 검토 출처입니다. 옛 코드 전체를 합친 파일이 아니라 검토한 원리를 독립적으로 재구현한 구현입니다. 고정 상품·속성·단위 사전, 경주/검증자/시간대별 분기는 포함하지 않습니다. 원래 성적이 이 새 구현의 성적을 의미하지 않습니다. 로컬 정적 검사와 오프라인 테스트는 서버의 표절·정책 심사를 보장하지 않습니다. 실제 practice 평가는 아직 하지 않았습니다.\n")
        records.append(record)
        print(f"{family}: {len(source):,} bytes, headroom {preflight['headroom_bytes']:,}")
    (ROOT / "miners/registry.json").write_text(json.dumps({"strategy_count": len(records), "development_baseline_registry": "miners/baselines.json", "source_size_policy": "UTF-8 byte length strictly below 900000, no encoding/compression/exec packing", "entries": records}, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
