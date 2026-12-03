# 분류별 갱신 기초마이너

사용자 지시에 따라 작성한 세 마이너 자체를 각각의 **개발 기초 v1**으로 지정했다. 기준 코드는 Git commit `4be7bf0ee261759b2513196b6f79a5c7cce5b8c1`에 들어 있는 세 제출 파일의 정확한 바이트다. 이후 갱신은 해당 분류의 기초에서 출발한다.

| 분류 | 고정 기초 ID | 보존한 기준본 | 현재 개발·제출 출력 |
|---|---|---|---|
| 단일 속성 정밀형 | `single_precision.v1` | [기준본](../miners/01_single_precision/baselines/v1/agent.py) | [agent.py](../miners/01_single_precision/agent.py) |
| 다중 속성 최적화형 | `multi_optimizer.v1` | [기준본](../miners/02_multi_optimizer/baselines/v1/agent.py) | [agent.py](../miners/02_multi_optimizer/agent.py) |
| 혼합 적응형 | `mixed_adaptive.v1` | [기준본](../miners/03_mixed_adaptive/baselines/v1/agent.py) | [agent.py](../miners/03_mixed_adaptive/agent.py) |

[miners/baselines.json](../miners/baselines.json)에 고정 기초의 경로·SHA-256·UTF-8 바이트 수·원래 출력 경로·소스 commit을 보존했다. 각 분류의 `registry.json`에서 `development_baseline`이 이 기준을 가리킨다. 기존 `baseline_sources`는 역사적 winner 연구 출처이며 `historical_research_donors`로 구분했다.

현재 출력은 관측 속성 질문 원장과 현재 비용·후보 분리를 보강한 **실험적 개발 후보**다. 동결 v1의 바이트·ID·선정 commit은 유지한다. child도 [질문 기능 연구 출처](../winners/notes/child-hidden-needs-ko.md)이며 새 개발 기초가 아니다. 현재 후보의 역할·SHA·바이트는 [현재 등록부](../miners/registry.json)가 기준이다. 세 계열에 공통 기능을 연결했으며 추가 계열은 만들지 않았다. [구체 요구·통합·추가 수량 분석](competition-requirements-and-variants-ko.md)의 권고도 기존 3개 유지, 추가 0개다.

## 갱신 방법

1. 해당 분류의 v1을 기준으로 문제와 보강할 기능을 정한다. 다른 분류의 기능을 넣을 때에는 기존 하드 조건·순위·질문 예산·절차·변경 대응과의 충돌을 기록한다.
2. 공통 소스인 `profile_support.py`, `strategy_engine.py`, `clarification.py`, `mining_runtime.py`와 필요한 가족 정책을 수정하고 `python3 prepare_miners.py`로 현재 출력물을 만든다. 생성 파일만 직접 고쳐 재생성 시 변경이 사라지는 작업은 피한다.
3. 기준본과 후보의 기능 차이, 회귀 결과, 같은 조건에서의 비교 평가 여부, 실제 파일 바이트 수를 기록한다. 공통 코드 변경은 세 분류에 미치는 영향을 함께 검증한다.
4. `python3 verify_strategy_delivery.py`로 v1의 SHA·크기·원래 Git blob 일치, 후보의 출발 기초와 현재 빌드 일치, 파일 크기를 확인한다. Git 원본 commit을 읽을 수 있는 저장소에서 실행한다.

`prepare_miners.py`는 고정 기준본을 읽어 검증하며 다시 쓰지 않는다. 기준본이 없거나 변경되면 패키징을 중단한다. 현재 출력이 기준본과 같으면 `role=development_baseline`, 달라지면 `role=development_candidate`로 기록하고 같은 v1 부모를 유지한다. 파일 크기 제한은 각 제출용 `agent.py`에 적용하며 보관 기준본을 이어 붙이지 않는다.

v1은 향후 후보가 생겨도 비교 대상으로 보존한다. 새 기준으로 승격할 때에는 별도 버전과 선정 근거·검증 결과를 기록하며, 재빌드가 기존 기초의 ID·SHA·commit을 자동으로 바꾸지 않게 한다. 현재 지정은 개발 출발점의 선택이며 실제 practice 성적이나 성능 향상을 입증한 기록은 아니다.

**v1 등록 당시의 역사적 검증**은 전체 오프라인 테스트 156개 통과였다. 그때 추가한 3개 회귀는 재빌드의 기준본 보존, 기준본 변조 시 출력 갱신 중단, 변경 후보의 v1 부모 유지·후보 상태 기록을 확인했다. 이 숫자는 현재 보강 후보의 최신 테스트 수가 아니다. 당시 보존한 세 기준본의 원래 Git blob·크기·실행 코드는 유지하며, 달라진 현재 후보는 별도로 검증한다.

이번 질문 보강은 실제 관측 필드·상품별 부분 답변·no preference를 분리하고, 비용 보강은 현재 SKU·수량·revision에 맞는 증거와 내부 eligible/excluded/pending을 분리한다. 명시적인 구매 절차는 실제 도구·인자·메시지에 결합하며 선택적 질문이 요구를 바꿀 때의 재승인 자원을 남겨야 한다. 이 기능들의 존재나 오프라인 통과가 child의 원래 성적 또는 숨은 요구 탐지율을 승계한다는 뜻은 아니다.
