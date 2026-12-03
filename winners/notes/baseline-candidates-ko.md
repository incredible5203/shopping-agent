# 실제 raw 선두 기초마이너 후보: Destroyer와 검색 기능 공여자

기준일은 2026-12-03이다. 공식 incumbent 유지 승수와 당일 raw 성적을 분리한 뒤 추가 후보를 조사했다. 원본 source·metadata는 기존 181개 archive의 manifest를 바꾸지 않고 [추가 연구 manifest](../research/additional-source-manifest.json) 및 `research/raw-leaders/`에 보존했다. 코드 분석은 텍스트·AST에 한정했으며 원본을 import하거나 실행하지 않았다. 아래 성적은 실제 공개결과이고, 기능별 설명은 소스 관찰이며, 기능이 성적을 만든 이유는 제거실험 전까지 가설이다.

## 1. 추가 후보의 가용성과 성적

| 후보 | 정확한 버전 ID | 실제 관측 | 코드 공개 여부 |
| --- | --- | --- | --- |
| Destroyer v1 | `06abd4ae-ccb0-7c12-8000-e2827802cc51` | suite 144 race 10 raw **0.9443**, 당일 window rank **1**, pooled 0.8946, 공식 race rank 12 | **96,903 bytes** 원본 확보 |
| Carmen v1 | `06b0c609-8968-721a-8000-3abf4f3496ce` | suite 160 race 39 raw **0.3445**, 당일 raw 최고, 공식 race rank 2 | 상세 metadata GET 및 artifact POST 모두 **404 `ARTIFACT_NOT_RELEASED`** |
| Elon v3 | `06b0db2f-9b63-76bf-8000-eebc51ae5f2f` | suite 160 race 40 raw **0.2334**, 당일 raw 최고, 공식 race rank 10 | 상세 metadata GET 및 artifact POST 모두 **404 `ARTIFACT_NOT_RELEASED`** |
| Egeskov v1 | `06b0f147-443a-7901-8000-5de524ca88dc` | suite 160 race 41 raw **0.2612**, 당일 raw 최고, 공식 race rank 7 | 상세 metadata GET 및 artifact POST 모두 **404 `ARTIFACT_NOT_RELEASED`** |

미공개 3명의 이름·버전·점수는 공개 race detail에서 확인된다. 상세 metadata GET의 본문은 `Agent version not yet released`, artifact POST 본문은 `Agent code not yet released`이며, 각 응답을 [추가 manifest](../research/additional-source-manifest.json)의 `metadata_error`와 `artifact_error`로 따로 보존했다. 따라서 이 3명을 성적 후보에서 지우지는 않지만, 그들의 구현이나 우승 기능을 추측하여 기초 source로 선언할 수는 없다.

Destroyer 원본 SHA-256은 `0b6acea9898912da9d7a3b71123085ea799dde789c10e779a7bc3dce0fec68ca`다. [공개 metadata](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/metadata.json)는 `suite_id: 146`, `latest_final_score: 0.1`을 반환한다. 이것을 실제 출전이 확인된 **suite 144 race 10**의 0.9443과 섞으면 안 된다. 코드의 version 문자열도 `0.10`이고 API version_number는 1이다. 이름·API 버전·내부 버전·suite metadata·실제 race 연관을 각각 보존한다.

## 2. Destroyer는 어떤 기능에서 실적이 우수했는가

[가족별 공개결과](../research/family-performance.json)의 Destroyer 항목은 suite 144 race 10의 실제 validator 결과다. 가족마다 15개 서로 다른 task를 두 validator가 평가해 **30관측**이 있다. null paid reward도 분모에 유지해 0으로 재구성했으며, 두 run의 재구성 평균 0.9425339·0.9460447은 공개 점수 0.9425·0.9460의 반올림과 일치한다. 30관측을 서로 독립된 30문제로 읽어서는 안 된다.

| 기존 기능 가족 | 명칭 | 평균 유효보상 | 실제 관측이 뒷받침하는 선정 |
| --- | --- | ---: | --- |
| TF1 | intent_decomposition / 의도·요구변경 | 0.933333 | 변경 요구 처리의 강한 후보 |
| TF2 | retrieval_recall / 검색 회수율 | 0.732402 | 상대적 약점, 별도 보강 필요 |
| TF3 | constraint_satisfaction / 조건 만족 | **1.000000** | 조건근거 판독 기초 후보 |
| TF5 | ranking / 다기준 우선순위 | **1.000000** | 명시 우선순위 비교 기초 후보 |
| TF6 | justification / 근거 정당화 | **1.000000** | 사실 필드와 근거 생성 기초 후보 |
| TF7 | recovery / 대체·복구 | **1.000000** | 해당 구계약의 대체절차 기초 후보 |

**범위:** 이 결과는 해당 race의 기존 six-family 계약에서 우수했다는 근거다. TF3·TF5가 모두 perfect였어도 그것이 현재 세계의 모든 단일속성·다중속성 store에서 perfect라는 의미는 아니다. 기능 가족과 요구속성 개수는 다른 축이며, 구버전 시험을 최신 world 성능의 대체값으로 사용하지 않는다.

### 실행 구조

[agent_main:1618](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1618)은 `Episode.run()` 후 finally에서 `close()`를 수행한다. [Episode.run:1135](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1135)은 understand → pick_shape → retrieval/ranking/recovery별 계획 또는 spec 계획으로 분기한다. 모델은 세 가지 역할인 understand, shortlist, decide로 한정되고, 나머지 페이지 읽기·수치비교·절차는 Python이 수행한다. 원본은 1,631행으로 Ken·REIGN보다 작지만, 크기만으로 성능이나 제출 적합성을 판정하지 않는다.

### 우수한 기능과 코드 근거

| 기능 | 소스 위치 | 실제 구현 | 실적과의 연결 가설 |
| --- | --- | --- | --- |
| 속성별 단위와 숫자 문맥 | [figures:121](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L121), `UNDERSTAND_SYSTEM:184` | 8GB+256GB처럼 같은 단위를 쓰는 속성에 marker/pair를 붙이고, 단위별 값 변환을 구조화한다. | 다른 숫자를 같은 속성으로 읽는 오류를 줄여 TF3·TF5에 기여했을 가능성. 변환은 모델이 만들므로 정확성이 자동 보장되지는 않는다. |
| variant/fact/title 근거 구분 | [read_spec:459](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L459), [grade:863](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L863) | variant options, 해당 property label의 fact, 일반 fact+title, title-only, conflict, missing을 구분한다. 첫 선택과 최종 선택의 기준을 달리한다. | 조건 만족·정당화의 강점과 설계상 부합한다. 첫/최종 기준 차이는 구계약에 맞춘 정책이라 현재 일반형에는 그대로 적용하지 않는다. |
| LLM 선택에 결정적 이의 제기 | [choose:934](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L934) | 통과 후보가 있는데 불통과 후보를 선택하면 한 번 재고를 요청하고 근거를 제시한다. | 모델 단독선택보다 명시 조건 준수에 도움이 될 수 있다. 재선택도 불통과면 허용하는 경로가 있어 엄격한 검증을 대체하지 않는다. |
| 사전식 다기준 정렬 | [axis_value:1395](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1395), [ranked:1417](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1417) | 옵션→해당 label의 facts에서 단위값을 읽어 shopper의 axis 순서대로 tuple을 만들고 마지막 가격으로 tie-break한다. 불명확한 axis만 모델에 맡긴다. | TF5 1.0과 부합하는 재사용 가치가 높은 모듈. 현재 task에서 명시하지 않은 가격 tie-break까지 자동 생성해서는 안 된다. |
| 사실 필드에서 직접 claims 생성 | [claims:796](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L796) | property label의 실제 값, 현재 price, stock, brand/model을 복사해 정당화한다. | TF6에서 근거 없는 서술을 줄였을 수 있다. 실제 stock이 unknown인데 true로 고정하는 부분은 보강해야 한다. |
| model/colour 대체 계단 | [named:1513](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1513), [recovery_entry:1554](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1554), [replacement:1577](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1577) | model fact와 colour option을 확인하고 같은 모델·다른 색→다른 모델·원하는 색의 순위를 적용한다. | TF7에서 구계약의 정확한 대체순서를 지킨 설계. 현재는 shopper가 허용한 fallback 순서로 구성해야 한다. |
| 추가 전 페이지·추가 후 재고·다음 turn 주문 | [commit:762](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L762), [finish:777](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L777) | 페이지 열기, add, stock 관측을 묶고 별도 turn에서 cart/order를 보낸다. event 대상 후보도 기록한다. | 절차 누락을 줄이는 공통 코어의 좋은 참고. 순서·batch 허용 여부는 현재 tool 계약을 따라야 한다. |

## 3. 그대로 합치면 안 되는 과적합·충돌

1. **고정된 구 tool 이름과 응답형식.** [상수:30](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L30)은 `search/filter/view/compare/inspect_stock/add_to_cart/place_test_order`를 고정한다. [Store.send:399](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L399)는 turn+calls envelope, [note:642](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L642)는 `product_id`, `sku`, `facts`, `variants`를 고정한다. 이름이 바뀌거나 동적 tool schema인 현재 world에서 이 동작은 보장되지 않는다. **이식:** 공통 schema/role adapter를 통해 의미역할을 바인딩하고 원관측은 evidence에 보존한다.

2. **실제로 발생하지 않은 이벤트를 가정한다.** [usable:757](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L757)은 `key != self.first_add`를 항상 요구한다. `plan_spec:1141`·`plan_retrieval:1205`·`plan_ranking:1312`·`plan_recovery:1456` 모두 첫 add 후 대체후보를 선택하는 구계약용 흐름이다. event가 없어도 첫 최적후보가 재사용되지 않으며 `final_instruction:1188`은 실제 관측과 관계없이 “first choice sold out/price rose”라고 말한다. **이식:** event ledger에 확인된 change가 있을 때만 후보를 무효화한다. no-event면 최선 후보를 유지한다.

3. **이전 race 성공/실패 목록을 일반규칙으로 삼았다.** [KNOWN_COLOURS/NEVER_COLOURS:55](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L55)은 `brown`, `orange`, `maroon`을 배제하고 [plain_colour:1544](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1544)가 실제로 사용한다. [grade:885](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L885)는 intent의 PHP 10 이하 상품을 placeholder라고 배제한다. NOT_NEW도 shopper가 새것을 요구했는지와 무관하게 justification에서 적용한다. 소스 주석은 과거 race 통계를 직접 근거로 든다. **이식:** 색·가격·상태를 store sample과 명시 요구로 판단한다. 이 allow/deny 목록은 우리 마이너에 넣지 않는다.

4. **항상 주문한다.** [close:816](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L816)은 마지막에 주문을 강행할 수 있고, `fallback:833`은 통과 후보가 없어도 usable row를 고른다. [choose:934](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L934)도 불통과 후보를 최종 허용할 수 있다. 현재 공개 요청에는 조건불충족 시 대체 없이 decline을 요구하는 task가 있으므로 계약 충돌이다. **이식:** hard constraints의 증명·주문허용·decline허용을 terminal invariant로 분리한다. 점수가 없을까 두려워 조건을 위반해 사는 정책은 사용하지 않는다.

5. **숫자 없는 새 요구를 놓친다.** [absorb:569](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L569)는 새 메시지에 숫자가 있을 때만 understand를 다시 호출한다. “검정 대신 흰색”, “할랄이어야 함”, “그 브랜드는 제외”가 숫자 없이 오면 `absorbed`만 앞으로 이동해 요구갱신을 놓칠 수 있다. **이식:** 새 메시지 자체가 사건이며 숫자 유무는 parse 여부의 조건이 아니다. 예산도 `min(self.budgets)`를 고정사용하므로 명시적 예산 상향을 반영하지 못한다. 변경 이력을 보존하되 현재 유효값은 최신 명시 정정으로 계산한다.

6. **unknown price/stock을 적합으로 다룬다.** [in_stock:743](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L743)은 false가 아니면 true이며, [affordable:749](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L749)는 price=None도 통과시킨다. `claims`는 `in_stock: true`를 직접 기록한다. **이식:** 후보발견의 provisional 상태와 주문에 필요한 확인 상태를 분리하고 unknown은 필요한 offer/stock 읽기로 해소한다.

7. **숫자 경계와 다가값을 일반화해야 한다.** 현재 `scan`은 변환된 exact equality 중심이고 `axis_value`는 읽힌 값이 여러 개면 `max(found)`를 취한다. 낮을수록 좋은 axis나 충돌값에서는 단순 max가 고객 순서와 어긋날 수 있다. **이식:** exact/min/max/range 관계, 단위와 variant 경로를 보존하고 충돌은 unresolved로 남긴다.

8. **초기 store profile이 없다.** understand record는 shopper의 task shape이고 store의 nature를 few-product evidence로 분류하는 구조는 아니다. pages/facts 구조와 질문이 미리 정해져 있다. **이식:** 처음 몇 개의 유용한 상품에서 schema·실제 속성·검색 동작·가격단위·관계/변경 신호를 조사하고 confidence/unknown/mixed를 가진 별도 store profile을 둔다. task shape와 store profile은 서로 다른 데이터다.

## 4. TF2 검색은 무엇을 보강해야 하는가

Destroyer는 [plan_retrieval:1205](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1205)에서 phrase와 변형질의 2개를 초기 burst로 실행하고, `phrase_items:1227`은 precision을 의식해 개별 페이지를 순차적으로 연다. `phrase_known:1248`은 title와 facts/options의 토큰 포함을 구별하며, `next_phrase_row:1294`는 이미 맞은 상품과 title이 같은 sibling을 먼저 읽는다. 잘 설계된 recall/precision 절충이지만 세 질의 상한, 표본 앞부분, 너무 이른 “같은 종류” 배제, 익숙한 title sibling 우선은 새로운 형태의 유효상품을 놓칠 수 있다.

**C.RONALDO v1 비교:** source는 [기존 원본](../agents/06ab8109-0710-7746-8000-ecd14be745d1/agent.py)이며, TF2 평균은 suite 144 race 6에서 0.755685, race 8에서 0.593276이다. Destroyer race 10의 0.732402와 서로 다른 race이므로 이 값만으로 C.RONALDO가 더 강하다고 말할 수 없다. 같은 race 10 전체 raw는 C.RONALDO 0.8303, Destroyer 0.9443이다. 현재 표본에는 C.RONALDO의 race 10 가족별 결과를 추가 수집하지 않았으므로 동일 race의 TF2 우열은 미확정이다.

소스 차이는 참고할 만하다. C.RONALDO의 [phrase_note:1209](../agents/06ab8109-0710-7746-8000-ecd14be745d1/agent.py#L1209)는 해당 department의 **part·set·pack도 포함**하고 좁은 상품군을 임의로 만들지 않도록 한다. Destroyer의 [judge_phrase_rows:1272](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1272)는 같은 phrase 후보라도 part/accessory를 다른 종류로 배제한다. shopper가 더 좁게 제한하지 않았을 때 후자가 recall을 낮출 수 있다는 구체적인 가설이다. 반대로 요청이 완제품을 명시했다면 accessory 제외가 맞으므로 두 프롬프트를 동시에 붙여서는 안 된다. **정확한 scope를 요구 ledger로 결정해야 한다.**

C.RONALDO는 [first_look:1038](../agents/06ab8109-0710-7746-8000-ecd14be745d1/agent.py#L1038)·`shortlist:1161`에서 exact phrase 검색순서를 우선하고 title 토큰을 넓게 보존하며, `feedback_queries:1254`는 보이는 상품 어휘를 써서 재검색한다. 이 방식도 title 중심이어서 facts-only 검색결과나 색인 차이에는 취약하다. 우승 source의 휴리스틱을 사실로 채택하지 말고 store의 실제 검색 profile에 맞춰 적용해야 한다.

**추가 검색 공여자:** 수집된 TF 가족 표본 중 DarkCoffee v1 `06aaeb8f-cb74-72b0-8000-f5756653c558`는 suite 142 race 5 TF2가 **0.891625**로 가장 높다. hioro suite 140 race 1은 0.886613, love suite 142 race 5는 0.876254다. 이는 수집된 후보 범위의 최대이며 전체 참가자 전수의 TF2 챔피언이라는 뜻은 아니다. 구시험 버전도 달라 최신환경 일반순위로 사용할 수 없다.

DarkCoffee의 [GUIDE:168](../agents/06aaeb8f-cb74-72b0-8000-f5756653c558/agent.py#L168)은 phrase 요청에 넓은 distinct 제품을 원칙으로 하고 초기 2–3개 질의와 category filter를 강조한다. 실제 [_phrase_hold:1262](../agents/06aaeb8f-cb74-72b0-8000-f5756653c558/agent.py#L1262)는 뒤늦은 반복검색을 제한하고 phrase와 무관한 페이지 열기를 막으며, `_execute:1578`에서 이 guard가 호출된다. **재사용할 것은 query 다양성과 검색/열기비용을 구분한 예산 관리다.** 매 store에서 “세 번 검색이 정답”이나 “title에 없으면 무관”이라고 고정하는 부분은 이식하지 않는다.

TF2 보강의 공통 코어는 검색어/조건별 coverage ledger, 페이지/결과 cap, 중복상품 식별, query별 precision·recall 불확실성, 요구 scope와 family 다양성, 새 schema가 나타났을 때의 profile revision이다. 단일속성에서는 짧고 정확하게, 다중속성에서는 필요한 조건과 희소값을 유지하며, 혼합에서는 변경·참조·절차 신호를 보존하도록 같은 코어의 예산과 활성모듈을 달리한다.

## 5. 분류별 기초 선정과 결합 결론

최종 source 연결의 기준은 [miners/registry.json](../../miners/registry.json)이다. 앞 절의 후보 검토와 보강 제안은 조사 범위이며, 아래 표가 실제 세 산출물에 기록된 선정이다. 이는 승자 파일을 상속·복사한 fork가 아니라 검토한 설계 원리를 독립적으로 재구현한 연결이다.

| 준비 분류와 산출물 | registry의 선정 source | 선정한 기능 원리와 보강 방향 |
| --- | --- | --- |
| [single_precision / 단일 속성 정밀형](../../miners/01_single_precision/agent.py) | **C.RONALDO v1 + hioro v4** | C.RONALDO의 관측 어휘·후보 검색 확장과 hioro의 실제 속성·variant 검증을 참고한다. 검증 우선 큐를 사용하며 hard 조건을 순위 벌점으로 약화하지 않고, 동적 속성명·출처·unknown을 보존한다. |
| [multi_optimizer / 다중 속성 최적화형](../../miners/02_multi_optimizer/agent.py) | **Destroyer v1 + C.RONALDO v1** | Destroyer의 조건·순위·근거 분리와 명시 lexicographic axes, C.RONALDO의 후보 회수 범위 보완을 참고한다. hard 조건 교집합을 먼저 확인하고 요청에 있는 목적만 비교하며, 단위 불명은 unknown으로 유지한다. 고정 색상·상품·단위 표와 구시험의 강제 첫추가→대체 가정은 옮기지 않는다. |
| [mixed_adaptive / 혼합 적응형](../../miners/03_mixed_adaptive/agent.py) | **REIGN v2 + Ken v8** | REIGN의 현재 세계 검색·변경·최종 점검과 Ken의 질문계획·부정조건·호환 및 참조 요구를 참고한다. 요구·절차·카트 revision과 최신 근거를 구분하고, 수량 변경 시 승인을 다시 요구하며, 질문과 종료 예산을 함께 예약한다. |

Destroyer의 속성 판독을 단일 정밀형에 적용하거나 Ken의 호환세트 탐색을 다중 최적화형에 추가하는 것은 **추가 실험 후보**로 남긴다. 이 문서에서 검토한 DarkCoffee·다른 legacy source의 검색·절차 원리도 보조 참고자료이며, registry에 없는 기초 source나 구현이 완료된 별도 모듈로 세지 않는다. 한 기능을 다른 분류에 보강할 때에는 기존 요구·검색·승인 정책과 충돌하는지 개별 제거 비교로 확인해야 한다.

Ken의 선정은 다승 수만으로 정당화하지 않는다. [Ken 계보 검토](ken-lineage-ko.md)에서 확인한 공식 race 39·40·41의 3연승은 **동일 v8 소스**이며, 당일 raw `window.rank`는 각각 **5·30·99위**다. REIGN과의 조합 역시 서로 보완할 설계 원리를 선택한 것이며, 두 원본의 점수나 우승 횟수가 새 산출물로 승계된다는 뜻은 아니다.

원본 source는 provenance를 위해 보관하고 독립 구현 산출물과 경로를 구분했다. 세 산출물의 실제 UTF-8 크기·한도 여유·정적 점검은 registry의 `preflight`를 기준으로 삼는다. 현재 `practice_evaluated`와 `submitted`는 모두 false다. 같은 새 세계에서 기초형/보강형 제거 비교를 하지 않았으므로 보강 후 우승이나 점수향상을 주장하지 않는다.
