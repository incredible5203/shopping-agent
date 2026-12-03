#!/usr/bin/env python3
"""Build a reproducible public-version lineage without executing miner source.

Read the preserved 181-version winner manifest and the separately collected
raw-leader source manifest. Verify every archived source's exact SHA-256 and
UTF-8 byte length. Group only by public agent_id; missing identities remain
separate. AST parsing is limited to versions in multi-version groups.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "research/miner-version-lineage.json"
NOTE = ROOT / "notes/miner-version-history-ko.md"
IDENTITY_FIELDS = (
    "agent_version_id", "agent_id", "agent_name", "miner_hotkey",
    "version_number", "suite_id", "submitted_at", "released_at",
    "code_available_at", "latest_final_score",
)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def static_functions(source: bytes) -> dict[str, Any]:
    """Hash full function ASTs, including names, arguments, bodies and decorators.

    Attributes such as line/column positions are excluded. All definitions,
    including nested, overwritten and possibly unreachable ones, are indexed.
    No import, compile, eval or execution of the archived program occurs.
    """
    tree = ast.parse(source.decode("utf-8"))
    hashes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_name: dict[str, set[str]] = defaultdict(set)

    def walk(node: ast.AST, scope: tuple[str, ...] = ()) -> None:
        scoped = isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        name = scope + (node.name,) if scoped else scope
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            digest = sha256(ast.dump(node, include_attributes=False).encode("utf-8"))
            qualified = ".".join(name)
            hashes[digest].append({"qualified_name": qualified, "line": node.lineno, "end_line": node.end_lineno})
            by_name[qualified].add(digest)
        for child in ast.iter_child_nodes(node):
            walk(child, name)

    walk(tree)
    return {
        "module_ast_sha256": sha256(ast.dump(tree, include_attributes=False).encode("utf-8")),
        "definition_count": sum(map(len, hashes.values())),
        "unique_function_hash_count": len(hashes),
        "hashes": dict(hashes),
        "by_name": dict(by_name),
    }


def version_sort(record: dict[str, Any]) -> tuple[Any, ...]:
    number = record.get("version_number")
    valid = isinstance(number, int) and not isinstance(number, bool)
    return (0 if valid else 1, number if valid else 0, record.get("submitted_at") or "", record["agent_version_id"])


def build(expected_versions: int = 333) -> dict[str, Any]:
    original_path = ROOT / "manifest.json"
    raw_path = ROOT / "research/raw-leader-source-manifest.json"
    original, raw = read_json(original_path), read_json(raw_path)
    versions: dict[str, dict[str, Any]] = {}
    source_bytes: dict[str, bytes] = {}
    original_ids = set()

    def add(metadata: dict[str, Any], row: dict[str, Any], source_path: str, origin: str, metadata_path: str) -> None:
        identifier = metadata["agent_version_id"]
        if identifier in versions:
            raise ValueError(f"duplicate archived version: {identifier}")
        path = ROOT / source_path
        data = path.read_bytes()
        data.decode("utf-8")
        digest = sha256(data)
        if row.get("sha256") != digest or row.get("bytes") != len(data):
            raise ValueError(f"source checksum/size mismatch: {identifier}")
        public = {field: metadata.get(field) for field in IDENTITY_FIELDS}
        versions[identifier] = {
            **public,
            "archive_origin": origin,
            "source_path": source_path,
            "metadata_path": metadata_path,
            "sha256": digest,
            "bytes": len(data),
            "recorded_winner_associations": [],
            "emissions_top_associations": [],
            "raw_tied_top_associations": [],
        }
        source_bytes[identifier] = data

    for metadata in original["agents"]:
        identifier = metadata["agent_version_id"]
        original_ids.add(identifier)
        add(metadata, metadata, f"agents/{identifier}/agent.py", "original_winner_archive", f"agents/{identifier}/metadata.json")

    for row in raw["records"]:
        identifier = row["agent_version_id"]
        if row["status"] == "downloaded":
            metadata = row["metadata"]
            if metadata.get("agent_version_id") != identifier:
                raise ValueError(f"raw-leader metadata identity mismatch: {identifier}")
            source_path = row["source_path"]
            metadata_path = str(Path(source_path).parent / "metadata.json")
            saved = read_json(ROOT / metadata_path)
            if any(saved.get(field) != metadata.get(field) for field in IDENTITY_FIELDS):
                raise ValueError(f"saved raw-leader metadata mismatch: {identifier}")
            add(metadata, row, source_path, "additional_raw_leader", metadata_path)
        elif row["status"] == "original_archive":
            if identifier not in original_ids:
                raise ValueError(f"unknown original-archive association: {identifier}")
            if row.get("sha256") != versions[identifier]["sha256"]:
                raise ValueError(f"raw-leader/original checksum mismatch: {identifier}")

    if len(versions) != expected_versions:
        raise ValueError(f"expected {expected_versions} unique archived versions, found {len(versions)}")

    for race in original["races"]:
        if race["status"] != "RACE_COMPLETE":
            continue
        identifier = race.get("winner_agent_version_id")
        if identifier not in versions:
            raise ValueError(f"recorded winner source not archived: {identifier}")
        versions[identifier]["recorded_winner_associations"].append({
            field: race.get(field) for field in (
                "race_id", "suite_id", "race_number", "winner_agent_name",
                "winner_score", "race_completed_at",
            )
        })
    for event in original["top_history"]:
        versions[event["agent_version_id"]]["emissions_top_associations"].append(event)
    unavailable = []
    for row in raw["records"]:
        identifier = row["agent_version_id"]
        if identifier not in versions:
            unavailable.append({
                "agent_version_id": identifier,
                "agent_name": row.get("identity", {}).get("agent_name"),
                "version_number": row.get("identity", {}).get("version_number"),
                "status": row["status"],
                "raw_tied_top_associations": row.get("races", []),
                "note": "Not part of the archived-source lineage; no identity was inferred from the name.",
            })
            continue
        associations = row.get("races", [])
        if len({association["race_id"] for association in associations}) != len(associations):
            raise ValueError(f"duplicate raw tied-top race association: {identifier}")
        versions[identifier]["raw_tied_top_associations"] = associations

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in versions.values():
        for field in ("recorded_winner", "emissions_top", "raw_tied_top"):
            record[field + "_count"] = len(record[field + "_associations"])
        agent_id = record.get("agent_id")
        # A missing public identity is deliberately NOT replaced with name/hotkey/SHA.
        group_key = str(agent_id) if agent_id else "unattributed_version:" + record["agent_version_id"]
        grouped[group_key].append(record)

    groups, ast_cache = [], {}
    for group_key, records in grouped.items():
        records.sort(key=version_sort)
        transitions = []
        if len(records) > 1:
            for record in records:
                identifier = record["agent_version_id"]
                try:
                    result = static_functions(source_bytes[identifier])
                except SyntaxError as error:
                    raise ValueError(f"cannot compare function ASTs for {identifier}: {error}") from error
                ast_cache[identifier] = result
                record["static_function_summary"] = {key: result[key] for key in ("module_ast_sha256", "definition_count", "unique_function_hash_count")}
            for before, after in zip(records, records[1:]):
                previous = ast_cache[before["agent_version_id"]]
                current = ast_cache[after["agent_version_id"]]
                first, second = set(previous["hashes"]), set(current["hashes"])
                kept, added, removed = first & second, second - first, first - second
                if len(kept) + len(removed) != len(first) or len(kept) + len(added) != len(second):
                    raise ValueError("function-hash transition invariant failed")
                same_names = set(previous["by_name"]) & set(current["by_name"])
                changed_names = sorted(name for name in same_names if previous["by_name"][name] != current["by_name"][name])
                transitions.append({
                    "from_version_id": before["agent_version_id"],
                    "to_version_id": after["agent_version_id"],
                    "from_version_number": before.get("version_number"),
                    "to_version_number": after.get("version_number"),
                    "same_source_sha256": before["sha256"] == after["sha256"],
                    "same_module_ast": previous["module_ast_sha256"] == current["module_ast_sha256"],
                    "byte_delta": after["bytes"] - before["bytes"],
                    "kept_unique_function_hashes": len(kept),
                    "added_unique_function_hashes": len(added),
                    "removed_unique_function_hashes": len(removed),
                    "kept_function_hashes": sorted(kept),
                    "added_functions": [{"sha256": digest, "definitions": current["hashes"][digest]} for digest in sorted(added)],
                    "removed_functions": [{"sha256": digest, "definitions": previous["hashes"][digest]} for digest in sorted(removed)],
                    "same_named_declarations_with_changed_hashes": changed_names,
                    "scope": "Adjacent observed public versions only; intervening unarchived versions and runtime behavior are unknown.",
                })
        groups.append({
            "group_key": group_key,
            "agent_id": records[0].get("agent_id"),
            "identity_resolved": bool(records[0].get("agent_id")),
            "observed_names": list(dict.fromkeys(record.get("agent_name") for record in records)),
            "observed_hotkeys": list(dict.fromkeys(record.get("miner_hotkey") for record in records)),
            "version_count": len(records),
            "distinct_source_sha256_count": len({record["sha256"] for record in records}),
            "recorded_winner_count": sum(record["recorded_winner_count"] for record in records),
            "emissions_top_count": sum(record["emissions_top_count"] for record in records),
            "raw_tied_top_count": sum(record["raw_tied_top_count"] for record in records),
            "versions": records,
            "observed_transitions": transitions,
        })
    groups.sort(key=lambda group: (str(group["observed_names"][0]).casefold(), group["group_key"]))

    identical: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in versions.values():
        identical[record["sha256"]].append({field: record.get(field) for field in ("agent_version_id", "agent_id", "agent_name", "version_number", "source_path")})
    identical_groups = [{"sha256": digest, "cross_agent_ids": len({record["agent_id"] for record in records}) > 1, "versions": records} for digest, records in sorted(identical.items()) if len(records) > 1]
    version_list = [record for group in groups for record in group["versions"]]
    summary = {
        "archived_unique_versions": len(version_list),
        "original_winner_archive_versions": len(original["agents"]),
        "additional_raw_leader_versions": sum(record["archive_origin"] == "additional_raw_leader" for record in version_list),
        "agent_id_groups": len(groups),
        "missing_agent_id_versions": sum(not record.get("agent_id") for record in version_list),
        "multi_version_groups": sum(group["version_count"] > 1 for group in groups),
        "versions_in_multi_version_groups": sum(group["version_count"] for group in groups if group["version_count"] > 1),
        "observed_version_transitions": sum(len(group["observed_transitions"]) for group in groups),
        "multi_version_groups_with_name_changes": sum(len(group["observed_names"]) > 1 for group in groups if group["version_count"] > 1),
        "distinct_source_sha256": len(identical),
        "same_source_sha256_groups": len(identical_groups),
        "same_source_sha256_cross_agent_id_groups": sum(group["cross_agent_ids"] for group in identical_groups),
        "source_hashes_and_sizes_verified": len(version_list),
        "recorded_winner_associations": sum(record["recorded_winner_count"] for record in version_list),
        "emissions_top_associations": sum(record["emissions_top_count"] for record in version_list),
        "archived_raw_tied_top_associations": sum(record["raw_tied_top_count"] for record in version_list),
        "unavailable_raw_leader_versions": len(unavailable),
        "unavailable_raw_tied_top_associations": sum(len(record["raw_tied_top_associations"]) for record in unavailable),
        "source_executed": False,
    }
    if len({record["agent_version_id"] for record in version_list}) != expected_versions:
        raise ValueError("output does not contain the expected number of unique version IDs")
    return {
        "schema_version": "oro.public_miner_version_lineage.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "All archived sources from the original winner archive plus downloaded raw tied-score leaders in the preserved December 3, 2026 race scope; not every submitted miner version.",
        "method": {
            "identity": "Group by exact public agent_id only. Names, hotkeys and identical source hashes never substitute for a missing agent_id or merge different agent_ids.",
            "ordering": "version_number, then submitted_at as preserved, then agent_version_id; no timezone is invented for offset-free timestamps.",
            "source_fingerprint": "SHA-256 of exact downloaded bytes; UTF-8 byte size verified against each source manifest.",
            "function_fingerprint": "SHA-256 of ast.dump(FunctionDef or AsyncFunctionDef, include_attributes=False), preserving names, arguments, decorators, return annotations and complete bodies. Duplicate identical definitions count once. Nested, shadowed and unreachable definitions are included.",
            "change_limit": "Added/removed hashes can reflect a rename or any literal/body change, not new/deleted capabilities. Function hashes omit module-level statements; same_module_ast separately compares the entire parsed module. No source was imported or executed, and no operator identity or score causality is inferred.",
            "association_counts": "Recorded completed-race winner, emissions-top event and raw tied-score maximum are separate records. Counts across suites are not comparative performance scores.",
        },
        "input_manifests": [{"path": str(path.relative_to(ROOT)), "sha256": sha256(path.read_bytes())} for path in (original_path, raw_path)],
        "summary": summary,
        "groups": groups,
        "same_source_sha256_groups": identical_groups,
        "unavailable_raw_leaders": unavailable,
    }


def note_link(path: str) -> str:
    return os.path.relpath(ROOT / path, NOTE.parent)


def escape(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_note(data: dict[str, Any]) -> str:
    summary = data["summary"]
    lines = [
        "# 마이너의 실제 공개 버전 갱신 이력",
        "",
        "[전체 계보 JSON](../research/miner-version-lineage.json)과 [재생성 스크립트](../research/build_miner_lineage.py)는 이름이 아닌 공개 `agent_id`로 묶은 조사 결과다. 원래 우승 archive 181개와 추가 raw 동점 선두 source 152개, 총 **333개 고유 버전**의 원본 SHA-256·UTF-8 bytes를 모두 확인했다. 코드는 실행·import하지 않았다.",
        "",
        f"공개 agent entity는 **{summary['agent_id_groups']}개**, 복수 버전이 실제로 보관된 entity는 **{summary['multi_version_groups']}개({summary['versions_in_multi_version_groups']}개 버전, 관측 전이 {summary['observed_version_transitions']}개)**다. 이 복수 버전 집합에서 이름 변경 사례는 {summary['multi_version_groups_with_name_changes']}건이다. 따라서 이름이 같은 반복 우승과 실제 코드 갱신을 구분할 수 있다. 이번 자료의 agent_id 누락은 0개이며, 스크립트는 누락 시 이름·hotkey로 합치지 않고 버전별 미확인 그룹으로 남긴다.",
        "",
        "## 실제로 확인된 복수 버전",
        "",
        "정렬은 버전번호→원문 제출시각→버전 ID다. 화살표는 **인접한 관측 버전** 사이의 비교이며, 빠진 번호의 소스나 그 사이 개발 과정을 복원했다는 뜻이 아니다. 함수 수는 완전한 FunctionDef/AsyncFunctionDef AST의 고유 해시 기준이다. `유지 / +추가 / −제거`는 해시 집합의 변화이며 기능 증감이나 실행경로의 변화로 곧바로 해석할 수 없다.",
        "",
        "| 공개 agent_id | 이름 · 확인 버전(source) | 실제 코드 변화: 유지 / +추가 / −제거 | 공식 완료 race 승자 연관 / raw 동점 선두 연관 |",
        "| --- | --- | --- | --- |",
    ]
    for group in data["groups"]:
        if group["version_count"] < 2:
            continue
        versions = "; ".join(f"[{escape(record.get('agent_name'))} v{record.get('version_number')}]({note_link(record['source_path'])})" for record in group["versions"])
        changes = []
        for transition in group["observed_transitions"]:
            same = " **원본 동일**" if transition["same_source_sha256"] else ""
            changes.append(f"v{transition['from_version_number']}→v{transition['to_version_number']}: {transition['kept_unique_function_hashes']} / +{transition['added_unique_function_hashes']} / −{transition['removed_unique_function_hashes']}{same}")
        lines.append(f"| `{group['agent_id']}` | {versions} | {'; '.join(changes)} | {group['recorded_winner_count']} / {group['raw_tied_top_count']} |")
    lines += [
        "",
        "각 버전의 원문 제출·공개시각, 정확한 버전 ID·이름·hotkey, SHA-256·bytes, 공식 승자·emissions top·raw 동점 선두의 개별 연관 기록은 JSON에 모두 보존했다. 전이별로 추가·제거 함수의 qualified name·소스 행·해시와, 같은 선언 이름에서 내용 해시가 바뀐 목록도 제공한다. 함수명·상수·인자·본문은 해시에 포함되고 행번호·주석·공백은 제외된다. 함수 외 상수·클래스 선언·모듈 코드 차이는 별도의 전체 module AST 해시로 확인한다.",
        "",
        "## 같은 버전번호·코드·이름을 혼동하지 않는다",
        "",
        "- **Bno8 v19→v25는 원본 bytes와 SHA-256이 완전히 같다.** 관측된 버전번호는 바뀌었지만 코드 갱신으로 볼 수 없다. 제출·등록 맥락까지 같다는 뜻은 아니다.",
        "- **K.MBAPPE v9/10/11/33, YouKnowIt v5/37/41, love v3/11/20** 등은 같은 공개 agent_id에서 여러 실제 source가 확인된다. 표의 전이는 이 관측 소스 사이에 한정하며 생략된 버전의 변화는 알 수 없다.",
        "- **Ken은 v8 한 소스만 확인된다.** 공식 race 39·40·41의 3연승은 동일 agent_version_id이며, 당일 raw `window.rank`는 5·30·99위다. 비공개 v1–v7의 갱신을 이름이나 다른 마이너와의 코드 유사성으로 추측하지 않는다. [Ken 상세 계보·약점 분석](ken-lineage-ko.md)을 함께 본다.",
        "- **동일 이름은 동일 agent_id의 증거가 아니고, 동일 소스도 동일 운영자의 증거가 아니다.** entity가 다르면 이름·hotkey·해시가 유사해도 이 계보에서 합치지 않는다. 같은 agent_id 역시 공개 agent entity의 연속성이지 자연인·운영팀 신원에 대한 판단이 아니다.",
        "",
        f"333개 source의 서로 다른 SHA-256은 **{summary['distinct_source_sha256']}개**다. 동일 SHA 그룹은 {summary['same_source_sha256_groups']}개이며, 서로 다른 agent_id 사이의 동일 source 그룹은 {summary['same_source_sha256_cross_agent_id_groups']}개다:",
        "",
    ]
    for group in data["same_source_sha256_groups"]:
        entries = "; ".join(f"{escape(record['agent_name'])} v{record['version_number']} (`{record['agent_id']}`)" for record in group["versions"])
        lines.append(f"- `{group['sha256']}`: {entries}.")
    lines += [
        "",
        "## 승수와 갱신의 한계",
        "",
        f"보관 source에 연결된 공식 완료 race 승자 기록은 **{summary['recorded_winner_associations']}건**, emissions top 사건은 **{summary['emissions_top_associations']}건**, raw 동점 선두 연관은 **{summary['archived_raw_tied_top_associations']}건**이다. 서로 다른 정의이므로 더하거나 바꿔 쓰지 않는다. 한 버전이 여러 race에 등장한 것을 여러 코드 갱신으로 세지 않았으며, 여러 suite를 합친 연관 수를 실력순위로 사용하지 않는다.",
        "",
        f"raw 선두 중 상세 metadata/코드가 아직 공개되지 않은 **{summary['unavailable_raw_leader_versions']}개 버전(Carmen·Elon·Egeskov)**은 source 계보 333개에 넣지 않았다. JSON의 별도 `unavailable_raw_leaders`에 공개 이름·버전번호·race 연관만 보존하며 agent_id를 이름에서 만들어내지 않는다.",
        "",
        "이 조사는 실제로 확보한 코드가 바뀌었는지와 어느 선언이 달라졌는지 확인하는 근거다. AST 차이만으로 개선·퇴보·우승 원인을 판정할 수 없다. 변경 기능의 효과는 같은 새 세계·동일 조건의 기초형/보강형 비교와 기능 제거 실험으로 측정해야 한다.",
        "",
        "재생성: `python3 winners/research/build_miner_lineage.py` (`private/oro`에서 실행). JSON·원본 해시만 재검증하려면 `--check`를 사용한다. 네트워크나 승자 코드 실행은 필요하지 않다.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-versions", type=int, default=333)
    parser.add_argument("--check", action="store_true", help="Validate existing outputs against local source/manifests without rewriting.")
    args = parser.parse_args()
    data = build(args.expected_versions)
    note = render_note(data)
    if args.check:
        saved = read_json(OUTPUT)
        saved.pop("generated_at_utc", None)
        comparable = dict(data)
        comparable.pop("generated_at_utc", None)
        if saved != comparable or NOTE.read_text(encoding="utf-8") != note:
            raise ValueError("lineage outputs are stale or inconsistent; rerun without --check")
    else:
        OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        NOTE.write_text(note, encoding="utf-8")
    print(json.dumps({"checked" if args.check else "generated": str(OUTPUT.relative_to(ROOT)), **data["summary"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
