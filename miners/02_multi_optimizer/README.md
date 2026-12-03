# 다중 속성 최적화형

이 분류의 향후 갱신은 **`multi_optimizer.v1` 기초마이너**에서 출발합니다. 기준본은 [baselines/v1/agent.py](baselines/v1/agent.py)에 원래 바이트 그대로 보존했습니다. 선택한 코드의 Git commit은 `4be7bf0ee261759b2513196b6f79a5c7cce5b8c1`이고 SHA-256은 `346255585cab66a1287bafc30c9b7188cde4b6d108c8525d038abb7e9eed48a9`입니다.

현재 개발·제출 파일은 이 디렉터리의 `agent.py` 한 파일입니다. 172,790 UTF-8 bytes이며 안전 한도 900,000 bytes보다 작습니다. 상태는 `development_candidate`입니다. 기준본을 덮어쓰지 말고 공통 소스와 현재 개발 파일을 갱신하여 기준본과 비교합니다. [갱신 규칙](../../notes/development-baselines-ko.md)을 따릅니다.

- Destroyer: 조건·순위·근거 단계 분리
- C.RONALDO: 후보 회수 범위 보완
- 하드 조건 교집합 후 요청 순서 비교
- 단위 불명은 unknown
- Decimal 장바구니·쿠폰 계산
- 고정 색상·상품·단위 표 제거
- 4개 초기 표본과 비교 우선 큐
- 실제 관측 속성 키·요청 힌트·품목 간 질문 배분과 답변 출처 원장
- 필수 승인 예산을 보존하는 단일 속성 질문
- 현재 가격·수량별 eligible/excluded/pending 후보 분리
- 선언된 최종 비용의 정확한 장바구니·revision 결합 및 낡은 검색 가격 복원 차단
- 계획 패치의 원자적 검증과 속성·절차별 개정 권한
- 부작용 없는 구매 검사와 정확한 승인 대상 snapshot
- 구매 적격성 후 순위·동률 처리 및 구매/거절 절차 분리
- 복수 견적 유지와 상품·SKU·필드별 변경 시점 검사
- 추론 전용 제한 재시도·근거 보존 문맥·종료 시간 배분
- 프로필 재분류·읽기 쉬운 질문·제한 재질문·관측된 참조와 단위 연결

child의 숨은 요구 검출 우월성은 아직 입증되지 않았습니다. 이번 후보는 [공개 근거와 코드 검토](../../winners/notes/child-hidden-needs-ko.md)에서 확인한 질문 절차를 독립적으로 보강한 실험 후보이며, 원본의 학습 계수는 사용하지 않습니다. [세부 요구·통합 수량·가격 대책](../../notes/competition-requirements-and-variants-ko.md)을 함께 봅니다.

`registry.json`의 `development_baseline`은 실제 갱신 기초이고, `baseline_sources`는 역사적 winner 연구 출처이며 `feature_sources`는 추가 기능 검토 출처입니다. 옛 코드 전체를 합친 파일이 아니라 검토한 원리를 독립적으로 재구현한 구현입니다. 고정 상품·속성·단위 사전, 경주/검증자/시간대별 분기는 포함하지 않습니다. 원래 성적이 이 새 구현의 성적을 의미하지 않습니다. 로컬 정적 검사와 오프라인 테스트는 서버의 표절·정책 심사를 보장하지 않습니다. 실제 practice 평가는 아직 하지 않았습니다.
