# 마이너의 실제 공개 버전 갱신 이력

[전체 계보 JSON](../research/miner-version-lineage.json)과 [재생성 스크립트](../research/build_miner_lineage.py)는 이름이 아닌 공개 `agent_id`로 묶은 조사 결과다. 원래 우승 archive 181개와 추가 raw 동점 선두 source 152개, 총 **333개 고유 버전**의 원본 SHA-256·UTF-8 bytes를 모두 확인했다. 코드는 실행·import하지 않았다.

공개 agent entity는 **317개**, 복수 버전이 실제로 보관된 entity는 **12개(28개 버전, 관측 전이 16개)**다. 이 복수 버전 집합에서 이름 변경 사례는 0건이다. 따라서 이름이 같은 반복 우승과 실제 코드 갱신을 구분할 수 있다. 이번 자료의 agent_id 누락은 0개이며, 스크립트는 누락 시 이름·hotkey로 합치지 않고 버전별 미확인 그룹으로 남긴다.

## 실제로 확인된 복수 버전

정렬은 버전번호→원문 제출시각→버전 ID다. 화살표는 **인접한 관측 버전** 사이의 비교이며, 빠진 번호의 소스나 그 사이 개발 과정을 복원했다는 뜻이 아니다. 함수 수는 완전한 FunctionDef/AsyncFunctionDef AST의 고유 해시 기준이다. `유지 / +추가 / −제거`는 해시 집합의 변화이며 기능 증감이나 실행경로의 변화로 곧바로 해석할 수 없다.

| 공개 agent_id | 이름 · 확인 버전(source) | 실제 코드 변화: 유지 / +추가 / −제거 | 공식 완료 race 승자 연관 / raw 동점 선두 연관 |
| --- | --- | --- | --- |
| `66a1e7b3-2b10-4647-a6a6-e1310248a36d` | [Adrien v2](../research/raw-leaders/06a048b3-65f9-79e7-8000-f65108d91690/agent.py); [Adrien v3](../agents/06a07aab-e3cd-73e8-8000-390b8dffbdf5/agent.py) | v2→v3: 2 / +265 / −313 | 1 / 2 |
| `254caebb-7376-449f-8e73-7068ad582e0c` | [Bno8 v19](../agents/06a70820-fcd6-7e61-8000-8d4fe11e6e3a/agent.py); [Bno8 v25](../agents/06a76dac-74eb-74d6-8000-c871e4c55d49/agent.py) | v19→v25: 725 / +0 / −0 **원본 동일** | 4 / 2 |
| `118a1f95-996f-4d3d-b69e-00ecebb0573c` | [CHIDORI v6](../research/raw-leaders/06ae8ad7-6bc7-74ec-8000-111c92beb13f/agent.py); [CHIDORI v11](../agents/06af2157-d650-7d40-8000-519949f07ca0/agent.py) | v6→v11: 0 / +404 / −164 | 1 / 1 |
| `24fc8f78-3983-4292-adcd-3def46340c2d` | [hiro v2](../research/raw-leaders/06aeb79b-8c70-7823-8000-74ea0f703d72/agent.py); [hiro v19](../research/raw-leaders/06b09cc3-a033-70aa-8000-d57213684441/agent.py) | v2→v19: 0 / +571 / −202 | 0 / 2 |
| `c1fb4911-e8e0-4f61-804e-e21d37908322` | [K.MBAPPE v9](../agents/06ace5cf-2d44-78f5-8000-c7881c3aa14f/agent.py); [K.MBAPPE v10](../research/raw-leaders/06ad1127-7195-71b7-8000-835c551d0282/agent.py); [K.MBAPPE v11](../research/raw-leaders/06ad65e2-9cd3-74bf-8000-48119890cc69/agent.py); [K.MBAPPE v33](../agents/06b01de0-23cf-7a79-8000-6d6e432ae174/agent.py) | v9→v10: 269 / +102 / −71; v10→v11: 211 / +373 / −160; v11→v33: 0 / +407 / −584 | 2 / 4 |
| `293e8440-79e3-4a10-bf0d-d85ca198fb4b` | [Lord-Voldemort v1](../research/raw-leaders/06ae37a7-1174-73c2-8000-185aad85d9f6/agent.py); [Lord-Voldemort v4](../research/raw-leaders/06ae8bc6-0d30-79f8-8000-247eb2ae4848/agent.py) | v1→v4: 0 / +136 / −312 | 0 / 2 |
| `b193d7a6-e72b-42b7-95be-26a79d138ce6` | [love v3](../agents/06aa03af-ea04-722e-8000-4cae6d748140/agent.py); [love v11](../research/raw-leaders/06ab00f4-ae6a-7bb3-8000-fcdc0a0a0bee/agent.py); [love v20](../agents/06ae7117-da3e-790e-8000-b5a6bd34251d/agent.py) | v3→v11: 0 / +89 / −578; v11→v20: 0 / +127 / −89 | 2 / 1 |
| `c6ee5798-4c87-4c7e-8d74-278d185a373b` | [MUSK v7](../agents/06a60b52-9217-7970-8000-1c34ca5f9201/agent.py); [MUSK v8](../agents/06a6636c-72fc-7478-8000-a1715309c9be/agent.py) | v7→v8: 477 / +4 / −4 | 2 / 0 |
| `616a100b-a201-4ddb-a420-0523ebcb89ee` | [my wife v16](../agents/06a49d49-12bf-7f86-8000-377bdceb86c5/agent.py); [my wife v42](../agents/06a6c28a-f814-77b6-8000-06431b25e9e7/agent.py) | v16→v42: 35 / +601 / −235 | 3 / 2 |
| `8b358b84-a185-4920-acd0-094c78dde61c` | [power v10](../research/raw-leaders/06a6e1c9-2b06-7e1c-8000-0f15c8af088e/agent.py); [power v19](../agents/06a81dcd-2ce8-7259-8000-2b8a1478efa3/agent.py) | v10→v19: 54 / +530 / −524 | 2 / 1 |
| `8fa5e648-9fdc-499a-9198-d9e1e9bfe92d` | [tengen v1](../research/raw-leaders/06acbd8a-8b46-7252-8000-5a647823b004/agent.py); [tengen v2](../agents/06ace74a-2461-7dcd-8000-6a9059f53774/agent.py) | v1→v2: 114 / +22 / −11 | 1 / 1 |
| `70cc4cb6-b524-43e2-9996-c9798b62a988` | [YouKnowIt v5](../agents/06a1c33a-18a8-748e-8000-f2cc51456165/agent.py); [YouKnowIt v37](../agents/06a552d7-3920-79f0-8000-60f3c46758e7/agent.py); [YouKnowIt v41](../research/raw-leaders/06a5a4fb-0da6-7d3a-8000-f78a5033d612/agent.py) | v5→v37: 0 / +222 / −366; v37→v41: 210 / +16 / −12 | 2 / 3 |

각 버전의 원문 제출·공개시각, 정확한 버전 ID·이름·hotkey, SHA-256·bytes, 공식 승자·emissions top·raw 동점 선두의 개별 연관 기록은 JSON에 모두 보존했다. 전이별로 추가·제거 함수의 qualified name·소스 행·해시와, 같은 선언 이름에서 내용 해시가 바뀐 목록도 제공한다. 함수명·상수·인자·본문은 해시에 포함되고 행번호·주석·공백은 제외된다. 함수 외 상수·클래스 선언·모듈 코드 차이는 별도의 전체 module AST 해시로 확인한다.

## 같은 버전번호·코드·이름을 혼동하지 않는다

- **Bno8 v19→v25는 원본 bytes와 SHA-256이 완전히 같다.** 관측된 버전번호는 바뀌었지만 코드 갱신으로 볼 수 없다. 제출·등록 맥락까지 같다는 뜻은 아니다.
- **K.MBAPPE v9/10/11/33, YouKnowIt v5/37/41, love v3/11/20** 등은 같은 공개 agent_id에서 여러 실제 source가 확인된다. 표의 전이는 이 관측 소스 사이에 한정하며 생략된 버전의 변화는 알 수 없다.
- **Ken은 v8 한 소스만 확인된다.** 공식 race 39·40·41의 3연승은 동일 agent_version_id이며, 당일 raw `window.rank`는 5·30·99위다. 비공개 v1–v7의 갱신을 이름이나 다른 마이너와의 코드 유사성으로 추측하지 않는다. [Ken 상세 계보·약점 분석](ken-lineage-ko.md)을 함께 본다.
- **동일 이름은 동일 agent_id의 증거가 아니고, 동일 소스도 동일 운영자의 증거가 아니다.** entity가 다르면 이름·hotkey·해시가 유사해도 이 계보에서 합치지 않는다. 같은 agent_id 역시 공개 agent entity의 연속성이지 자연인·운영팀 신원에 대한 판단이 아니다.

333개 source의 서로 다른 SHA-256은 **330개**다. 동일 SHA 그룹은 3개이며, 서로 다른 agent_id 사이의 동일 source 그룹은 2개다:

- `47d4fc117e38a944623354e72ec4866dbf7f898cb3a014f76c655d2295b6b5d7`: Bno8 v25 (`254caebb-7376-449f-8e73-7068ad582e0c`); Bno8 v19 (`254caebb-7376-449f-8e73-7068ad582e0c`).
- `802e6aac58b57e089527b5a3c885a69c8ae3bc63b06ba3f9b7090a57446b4783`: tower v1 (`e763f11f-2cc9-45cc-b4b9-9fdcafa2fab7`); emerald v1 (`53bf4d8a-8e34-42a5-8dd2-36f859d96fe2`).
- `c8fcbd4491db73be6a446b94bd67fbedd35f9ebb64cb3e30c18a45a361c79960`: pride v1 (`b70dd496-7822-4621-8c30-584a0fdb9b38`); temper v1 (`d16bca58-1db3-43e1-a502-cd865059caa3`).

## 승수와 갱신의 한계

보관 source에 연결된 공식 완료 race 승자 기록은 **227건**, emissions top 사건은 **175건**, raw 동점 선두 연관은 **281건**이다. 서로 다른 정의이므로 더하거나 바꿔 쓰지 않는다. 한 버전이 여러 race에 등장한 것을 여러 코드 갱신으로 세지 않았으며, 여러 suite를 합친 연관 수를 실력순위로 사용하지 않는다.

raw 선두 중 상세 metadata/코드가 아직 공개되지 않은 **3개 버전(Carmen·Elon·Egeskov)**은 source 계보 333개에 넣지 않았다. JSON의 별도 `unavailable_raw_leaders`에 공개 이름·버전번호·race 연관만 보존하며 agent_id를 이름에서 만들어내지 않는다.

이 조사는 실제로 확보한 코드가 바뀌었는지와 어느 선언이 달라졌는지 확인하는 근거다. AST 차이만으로 개선·퇴보·우승 원인을 판정할 수 없다. 변경 기능의 효과는 같은 새 세계·동일 조건의 기초형/보강형 비교와 기능 제거 실험으로 측정해야 한다.

재생성: `python3 winners/research/build_miner_lineage.py` (`private/oro`에서 실행). JSON·원본 해시만 재검증하려면 `--check`를 사용한다. 네트워크나 승자 코드 실행은 필요하지 않다.
