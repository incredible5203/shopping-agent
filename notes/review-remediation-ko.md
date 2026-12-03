> **Historical remediation record:** This document describes the `b7d8c6c` implementation following the original `5e7da36` audit. The [Wesley review decisions](wesley-review-decisions.md) supersede claims that the affected areas are fully resolved. The 344-test result and artifact hashes remain valid for that snapshot; the newly specified fixes are not implemented by the review change.

# 세 후보의 리뷰 정정과 코드 보강

2026-12-03 작업이다. 사용자 리뷰의 대상은 commit `5e7da36`의 131KB 후보였다. 각 `REVIEW.md`에는 원문을 역사적 감사 기록으로 보존하고 재현에 따른 정정과 이번 반영 결과를 별도로 추가했다. 세 동결 v1과 [기초마이너 등록부](../miners/baselines.json)는 변경하지 않았다.

| 리뷰 항목 | 현재 개발 후보의 처리 |
|---|---|
| S1 | 모델 patch를 먼저 검사하고 별도 상태에 적용한 뒤 성공한 변경만 반영한다. 잘못된 patch가 기존 요구·절차를 일부 지운 채 남지 않는다. |
| S2·S3·S16 | 추론만 제한 재시도하며 계획 오류는 제한 복구한다. 변경 도구는 재전송하지 않는다. 기존 270초/8초 여유를 유지하고 종료 구간에는 필수 절차·검증된 종료 작업을 우선한다. 근거 없는 주문·거절로 종료를 강제하지 않는다. |
| S4·S5 | 메시지 재계획 상태와 cart 미확인 상태를 나눈다. 구매 검사는 부작용 없는 preview이며 승인된 상품·SKU·수량·요구·비용 fingerprint와 대조한다. cart가 없는 직접 구매는 검증된 `procedure_actions.lines` 제안을 승인 대상으로 사용한다. |
| S6 | 미확정값 해소와 고객 요구 변경을 구별한다. `rule_corrections`는 최초 요청, `rule_updates`는 실제 후속 고객 답변을 인용해야 한다. 값 변경은 요구·승인 revision도 갱신한다. |
| S7·S8 | 실제 단위를 보존하는 접두 금액을 처리한다. 소수점·쉼표는 관측된 숫자 형식에서만 해석하며 통화 별칭을 추정하지 않는다. 정확 eq/ne를 유지하고 실제 관측에 있는 단위 관계·참조 상품을 연결한다. 고정 동의어·상품·단위 표는 넣지 않는다. |
| S9·S10 | 관찰 변경 뒤 남은 선택 대안을 재계획한다. `opening`은 환경 출처로 전달한다. 인용된 근거와 최근 관찰로 문맥을 제한하고 도구 스키마 중복을 줄인다. 매장 문구를 고객 지시로 승격하지 않는다. |
| S11 | 고객 요구 변경은 매장 사실을 stale로 만들지 않는다. 확인된 매장 변경은 정확한 SKU·필드의 시점 원장으로 처리하여 옛 상세 정보가 stale을 해제하지 못한다. 범위 불명확한 매장 사건에는 보수적인 전체 무효화를 유지한다. |
| S12 | 새 후보 견적이 전역 요구 revision을 올리지 않는다. 복수 견적을 각 범위에서 유지하고 선택 주문의 비용 변경은 그 주문의 승인을 무효화한다. 옛 관찰을 새 revision에 재결합하는 것은 계속 차단한다. |
| S13·S14 | 구매/거절 절차의 적용 범위를 구별한다. 증명된 빈 검색, 품절·예산 초과를 거절 검사에 반영한다. 기존 적격 후보가 있으면 새 빈 검색만으로 거절하지 않는다. 설명에 checkout이 등장했다는 이유만으로 cart 도구를 종료 도구로 취급하지 않는다. |
| S15 | 같은 품목·SKU·수량의 구매 적격성을 순위 계산에 적용한다. variant 부모 metadata 행을 구매 후보에서 제외하고 실제 최상 동률을 모두 허용한다. 전역 최적성의 범위 증거는 제거하지 않는다. |
| S17·S18 | 실제 근거와 함께 프로필 label을 보존·재검토하고 새 영역을 감지한다. 질문 표시와 내부 키를 분리하고 실제 unhelpful 답에 한해 재표현을 한 번 허용한다. 매 시도는 질문·승인·종료 예산을 다시 검사한다. |
| S19·절차 개정 | 다른 속성 답변으로 기존 조건의 값·op·단위·hard 여부를 바꾸지 못하게 한다. 철회와 절차 삭제·완화에는 대상 필드/절차를 지정한 별도 실제 개정 근거가 필요하다. |

세 계열 모두 planner가 실제 family·작업 순서·표본 목표를 받는다. 표본 목표는 남은 자원에 따른 안내다. 오래 대기한 관측 질문은 반복적인 선택 검증보다 먼저 처리할 수 있지만 필수 작업은 항상 앞선다. 다중형은 실제 비교 기준 필드의 질문과 현재 partial cart의 판매자·전체 비용을 연결한다. 혼합형은 요구·사실·승인 상태를 분리한다.

원 코드에도 시간 여유는 있었고 S6의 진단은 patch마다 초기화됐다. S12도 같은 견적의 실제 새 응답으로 여러 후보를 다시 유효하게 할 수 있었으므로 “항상 하나만 가능”은 과장이었다. `Jet Black`과 `black`의 관계는 정확 비교 자체가 아니라 요청별 의미 연결 문제다. Pareto frontier의 원소 허용은 추가 선택 기준이 없을 때 계산 오류가 아니다. 동일 근거 재열람에는 label이 보존될 수 있었고 캐시 미조회가 후보 비교의 부재를 뜻하지도 않았다.

자연어 의미·필드·절차 범위 추출에는 모델 의존이 남는다. 인용문 존재만으로 의미까지 증명하는 것은 아니다. 현재 변경은 명시적인 대상·출처·질문 맥락과 관측 값을 요구하며 불확실할 때 기존 조건을 보존한다. 의미가 다른 단위를 임의로 같다고 하거나 모든 비동일 문자열을 unknown으로 바꾸지 않는다.

전역 장바구니 조합 탐색, 일반 호환 그래프, 모든 세계의 도구 의미 해석, 일반 서버 시간 TTL·원자적 결제 상한은 완성하지 않았다. 최적성·불가능성 근거가 부족하면 해당 종료를 허용하지 않으며 제한 복구가 실패하면 미완료로 끝날 수 있다.

최신 테스트·소스 해시는 [offline-validation.json](offline-validation.json), 현재 바이트·출처는 [miners/registry.json](../miners/registry.json), 통합 출처 검증은 [strategy-delivery-validation.json](strategy-delivery-validation.json)을 기준으로 한다. 과거 child 통합 기록은 [당시 기록](child-integration-and-validation-ko.md)으로 보존한다. practice·유료 추론·실전 제출 및 winner 코드 실행은 하지 않았다.

최종 오프라인 검사: **344개 통과**. 이전 226개에 리뷰 회귀 118개를 추가했다.

| 제출 후보 | UTF-8 bytes | 내부 한도 여유 |
|---|---:|---:|
| [single_precision](../miners/01_single_precision/agent.py) | 172,791 | 727,209 |
| [multi_optimizer](../miners/02_multi_optimizer/agent.py) | 172,790 | 727,210 |
| [mixed_adaptive](../miners/03_mixed_adaptive/agent.py) | 172,789 | 727,211 |
