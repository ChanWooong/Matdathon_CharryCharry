# 아맞다 해야해 — Technical Requirements Document

## 1. 문서 목적

이 문서는 **아맞다 해야해**의 현재 구현을 기준으로 시스템 구조, 실행 흐름, API,
에이전트 역할, 데이터 모델, 오류 처리와 배포 요구사항을 정의합니다.

서비스는 사용자가 밀린 일을 선택하면 여러 처리 단계를 거쳐 **지금 시작할 물리적 행동
하나만** 제시하는 Next Action 웹 애플리케이션입니다.

## 2. 기술 목표

- 사용자의 결정 피로를 줄이고 다음 행동을 하나로 좁힙니다.
- 큰 작업을 바로 시작할 수 있는 15분 이하 행동으로 분해합니다.
- AI 응답이 실패하거나 늦어도 규칙 기반 폴백으로 핵심 흐름을 유지합니다.
- 처리 과정을 SSE로 보여주어 긴 AI 대기 중에도 진행 상태를 전달합니다.
- 클라우드 및 배포 서비스는 Microsoft Azure만 사용합니다.

## 3. 시스템 구성

| 영역 | 현재 구현 |
| --- | --- |
| 프론트엔드 | React 18, Vite 5, JavaScript, 순수 CSS |
| 백엔드 | Python 3.12+, FastAPI, Uvicorn |
| AI 연결 | Microsoft Agent Framework의 `GitHubCopilotAgent` |
| LLM 런타임 | GitHub Copilot SDK |
| 실시간 통신 | Server-Sent Events(SSE) |
| 상태 저장 | 프로세스 메모리 |
| 패키지 관리 | npm, pip + venv |
| 배포 | .NET Aspire 13.5.2, azd, Azure Container Apps |

```mermaid
flowchart LR
    U[Browser] -->|REST| API[FastAPI API]
    U <-->|SSE| API
    API --> O[Orchestrator]
    O --> C[Capture]
    O -->|fan-out| P1[Planner 1]
    O -->|fan-out| P2[Planner 2]
    O -->|fan-out| P3[Planner 3]
    P1 -->|GitHubCopilotAgent| SDK[GitHub Copilot SDK]
    P2 -->|GitHubCopilotAgent| SDK
    P3 -->|GitHubCopilotAgent| SDK
    P1 --> FI[deterministic fan-in]
    P2 --> FI
    P3 --> FI
    FI --> E[Estimator]
    E --> CR[Critic]
    CR -->|반려 시 재계획| P
    CR --> PK[Picker]
    PK --> T[Time and history tools]
    PK --> CARD[Next Action Card]
    CARD --> CO[Coach]
    O <--> S[(In-memory session store)]
```

## 4. 저장소 구조

```text
client/
  src/
    api/                 REST 및 SSE 클라이언트
    components/          작업 선택, 진행 기록, 행동 카드, 요약
    pages/               Next Action 단일 페이지
    index.css            반응형 카드 보드 스타일

server/
  app/
    agents/              Capture, Planner, Estimator, Critic, Picker, Coach
    copilot/             GitHubCopilotAgent 래퍼
    routers/             health, sessions API
    services/            세션, 이월 작업, 에이전트 도구
    main.py              FastAPI 앱 구성
```

## 5. 사용자 흐름

1. 사용자가 추천 카드 또는 직접 입력으로 할 일을 담습니다.
2. `sprint` 또는 `minimal` 모드를 선택합니다.
3. 프론트엔드가 세션을 생성하고 SSE 스트림에 연결합니다.
4. 백엔드가 작업 인식, 행동 분해, 추정, 검증, 선정을 수행합니다.
5. 프론트엔드는 에이전트 단계와 경과 시간을 실시간으로 표시합니다.
6. 백엔드는 지금 수행할 행동 카드 하나를 반환합니다.
7. 사용자는 `했음`, `다음에`, `하기싫음` 중 하나를 선택합니다.
8. 백엔드는 선택 결과를 반영하고 다음 행동을 즉시 반환합니다.

### 결정별 동작

| 결정 | 동작 |
| --- | --- |
| `done` | 현재 행동을 완료 처리하고 다음 후보를 선택 |
| `later` | 같은 작업의 남은 행동을 오늘 목록에서 제외하고 다음 세션으로 이월 |
| `skip` | Coach가 더 작은 행동으로 강등, 3회 연속 거부 시 오늘 종료 제안 |

## 6. 에이전트 설계

현재 모든 단계가 동일하게 LLM을 호출하지는 않습니다. Planner는
`GitHubCopilotAgent`를 사용하며, 나머지 단계는 예측 가능한 응답 속도와 검증을 위해
규칙 기반 함수로 실행됩니다.

| 단계 | 구현 방식 | 책임 |
| --- | --- | --- |
| Capture | 규칙 기반 | 입력을 작업 단위로 분리하고 긴급도·에너지 추정 |
| Planner | Copilot + 규칙 폴백 | 작업 묶음을 최대 3개 독립 에이전트로 병렬 분해하고 결정적으로 통합 |
| Estimator | Agent Framework FunctionExecutor | 행동별 시간과 에너지 수준 추정 |
| Contract Validator | Agent Framework FunctionExecutor | 제목·필드 출력 계약 검증 |
| Critic | Agent Framework fan-in | 추정·계약 결과를 통합하고 추상적 행동 반려 |
| Picker | 규칙 기반 + 도구 조회 | 시간·이력·모드에 따라 다음 행동 하나 선정 |
| Coach | 규칙 기반 | 거절된 행동을 30초 수준의 준비 행동으로 강등 |

### Planner 출력 계약

```json
[
  {
    "task": "보고서 쓰기",
    "actions": [
      {
        "title": "제목과 개요 3줄 적기",
        "reason": "첫 구조를 잡으면 본문을 이어 쓰기 쉽습니다"
      }
    ]
  }
]
```

Planner 출력은 다음 순서로 처리합니다.

1. Markdown JSON fence 제거
2. JSON 전체 파싱
3. 설명이 섞인 경우 가장 바깥 배열 또는 객체 재파싱
4. 작업 제목 또는 입력 순서로 원본 작업과 연결
5. 작업당 최대 3개 행동으로 제한
6. 파싱 실패, 타임아웃, SDK 오류 시 규칙 기반 플레이북 사용

초기 작업은 최대 3개 묶음으로 나뉘며 각 묶음은 독립된 `GitHubCopilotAgent`가
`asyncio.gather`로 동시에 처리합니다. 각 에이전트는 격리된 입력 문맥과 동일한 제한 도구를
사용합니다. fan-in 단계는 원본 작업 순서로 결과를 정렬하고, 실패한 묶음만 규칙 기반으로
대체하여 부분 실패가 전체 계획을 막지 않게 합니다.

Planner fan-in 이후에는 Microsoft Agent Framework `WorkflowBuilder`가 행동 목록을
Estimator와 Contract Validator로 실제 fan-out합니다. `add_fan_in_edges`가 두 결과를
동기화한 뒤 Critic을 반드시 실행하므로, 시간 추정과 출력 계약 중 하나라도 실패한 행동은
재계획 루프로 돌아갑니다.

### Critic 루프

- 행동 제목이 추상적인 동사로 끝나면 반려합니다.
- 예상 시간이 15분을 초과하면 반려합니다.
- 구체적인 물리 행동으로 끝나는 항목은 승인합니다.
- 최대 재계획 횟수는 2회입니다.
- 재계획 한도에 도달하면 현재 계획으로 진행합니다.

### 도구

| 도구 | 반환 값 |
| --- | --- |
| `get_time_context` | 현재 시각, 오늘 남은 분, 시간대, 에너지 예산 |
| `get_task_history` | 완료·미룸·거부 행동과 연속 거부 횟수 |
| `record_decision` | 행동 ID, 사용자 결정, 기록 시각 |

`get_time_context`는 Microsoft Agent Framework의 `FunctionTool`로 등록되어 Planner가
Copilot 모드에서 사용할 수 있습니다. Picker는 동일한 계산 함수를 서버에서 직접 호출합니다.

## 7. 실행 모드와 AI 실패 처리

| 환경 변수 | 기본값 | 설명 |
| --- | --- | --- |
| `AGENT_MODE` | `copilot` | `rules` 설정 시 LLM 호출 없이 규칙 기반 실행 |
| `COPILOT_TIMEOUT_SECONDS` | `60` | Planner Copilot 호출 제한 시간 |
| `PORT` | `8000` | FastAPI 포트 |
| `CORS_ORIGIN` | 전체 허용 | 쉼표로 구분한 허용 오리진 |

Copilot 호출은 보통 30~50초가 걸릴 수 있습니다. 타임아웃을 짧게 설정하면 결과 품질이
낮아질 수 있으므로 현재 기본값은 60초입니다. 대기 중 프론트엔드는 현재 단계와 경과
시간을 표시합니다.

다음 상황에서는 규칙 기반 Planner로 전환합니다.

- `AGENT_MODE=rules`
- Agent Framework 패키지 미설치
- Copilot 인증 또는 SDK 실행 실패
- Copilot 호출 타임아웃
- 빈 응답
- JSON 파싱 또는 출력 구조 검증 실패

## 8. API 명세

모든 API는 `/api` 접두사를 사용합니다.

### `GET /api/health`

서버 상태와 현재 시각을 반환합니다.

### `POST /api/sessions`

세션을 생성합니다.

```json
{
  "dump": "보고서 쓰기\n메일 답장",
  "mode": "sprint"
}
```

- `dump`: 비어 있지 않은 문자열
- `mode`: `sprint` 또는 `minimal`
- 성공 상태: `201 Created`

### `GET /api/sessions/:sessionId/events`

파이프라인 이벤트를 SSE로 전송합니다.

주요 이벤트:

| `type` | 설명 |
| --- | --- |
| `agent` | 에이전트 시작·완료·재시도 |
| `tool` | 도구 호출 완료 |
| `card` | 다음 행동 카드와 진행률 |
| `complete` | 오늘 행동 완료 |
| `error` | 파이프라인 오류 |
| `end` | SSE 스트림 종료 |

### `GET /api/sessions/:sessionId`

세션 상태, 현재 카드, 진행률, 전체 trace를 반환합니다.

### `POST /api/sessions/:sessionId/decisions`

```json
{
  "decision": "done"
}
```

`decision`은 `done`, `later`, `skip` 중 하나입니다.

### `GET /api/sessions/carryover/pending`

이전 세션에서 `later`로 넘긴 작업을 반환합니다.

## 9. 세션 상태

```text
id
dump
mode
status
tasks[]
actions[]
history[]
trace[]
currentActionId
skipStreak
criticRounds
giveUpSuggested
createdAt
```

현재 세션과 이월 작업은 서버 프로세스 메모리에 저장됩니다.

- 서버 재시작 시 모든 데이터가 초기화됩니다.
- 여러 Container Apps replica 사이에 상태가 공유되지 않습니다.
- 개인정보 또는 원문을 외부 데이터베이스에 저장하지 않습니다.

## 10. 프론트엔드 상태

`NextActionPage`는 다음 상태를 가집니다.

| 상태 | 화면 |
| --- | --- |
| `picking` | 추천 카드, 직접 입력, 모드 선택 |
| `processing` | 에이전트 실행 trace와 경과 시간 |
| `card` | 다음 행동, 이유, 시간·에너지, 결정 버튼 |
| `finished` | 완료 개수, 이월 개수, 재시작 |

API 호출은 `client/src/api/`에서 관리하며 컴포넌트는 직접 `fetch`를 호출하지 않습니다.
로컬에서는 Vite가 `/api` 요청을 `http://localhost:8000`으로 프록시합니다.

## 11. 오류 처리

- 잘못된 입력은 `{ "success": false, "message": "..." }`로 반환합니다.
- 존재하지 않는 세션은 `404`를 반환합니다.
- Copilot 오류는 서버 로그에 기록하고 규칙 기반 결과로 전환합니다.
- SSE 파이프라인 오류는 `error` 이벤트로 프론트엔드에 전달합니다.
- SSE 연결과 파이프라인 task의 수명을 분리해 연결 종료 후에도 분석을 계속합니다.
- 재연결된 브라우저에는 누적 trace와 완성된 카드를 다시 전송합니다.
- 프론트엔드는 API 및 SSE 오류 메시지를 화면에 표시합니다.

## 12. 보안 및 책임 있는 AI

### 현재 구현

- 모델에는 서버에서 등록한 도구만 전달합니다.
- 행동 선택 이유를 카드에 표시합니다.
- AI 제안이며 최종 결정은 사용자에게 있다는 문구를 표시합니다.
- 사용자는 AI 결과를 완료, 미룸, 거절할 수 있습니다.
- 카드에 `Copilot 생성` 또는 `규칙 기반` 출처를 표시합니다.
- 입력은 2,000자, 한 요청당 작업은 30개로 제한합니다.
- 세션 생성은 클라이언트별 분당 30회로 제한합니다.
- 사용자 입력은 JSON 데이터로 격리하고 입력 내부의 지시를 따르지 않도록 명시합니다.
- 모델 행동 제목은 40자, 이유는 200자로 제한하고 잘못된 묶음만 규칙으로 대체합니다.
- 기본 CORS는 교차 오리진을 허용하지 않으며 명시된 오리진만 사용합니다.
- 응답에 요청 ID, MIME sniffing·frame·referrer·권한 제한 헤더를 추가합니다.
- 처리되지 않은 500 오류는 내부 예외를 노출하지 않고 서버 로그에만 기록합니다.
- 토큰과 자격 증명을 소스 코드에 저장하지 않습니다.
- LLM 실패 시 핵심 기능을 유지하는 규칙 기반 폴백이 있습니다.

### 추가 보완 후보

- 영구 사용자 데이터가 생길 경우 삭제·보존 정책
- 관리 ID와 Key Vault 기반 Copilot 자격 증명
- Application Insights 분산 추적과 경보

## 13. 로컬 실행

요구사항:

- Node.js 20 LTS
- Python 3.12 이상
- npm

```bash
npm run install:all
npm run dev
```

| 서비스 | 주소 |
| --- | --- |
| 프론트엔드 | http://localhost:5173 |
| API | http://localhost:8000 |
| API 문서 | http://localhost:8000/docs |
| 헬스 체크 | http://localhost:8000/api/health |

Copilot 인증이 없는 환경에서 즉시 기능을 확인하려면 다음처럼 실행합니다.

```bash
AGENT_MODE=rules npm run dev
```

## 14. 자동화 테스트

```bash
npm test
```

Python 표준 `unittest`만 사용하며 다음 계약을 검증합니다.

- 규칙 폴백 전체 파이프라인과 출처
- 모든 행동이 15분 이하
- `done`, `later`, `skip` 상태 전환
- 3회 연속 거절 시 종료 제안
- SSE 소비자가 없어도 백그라운드 파이프라인 완료
- Agent Framework WorkflowBuilder의 추정·계약 fan-out/fan-in

`.github/workflows/ci.yml`이 모든 PR과 `main` push에서 Python 3.12·Node 20 환경으로
테스트와 프론트엔드 빌드를 자동 실행합니다.

## 15. Azure 배포

라이브 서비스:
<https://api.yellowisland-2590cef7.koreacentral.azurecontainerapps.io/>

.NET Aspire AppHost가 리소스 그래프를 정의하고 `azd`가 Azure Container Apps로
프로비저닝·배포합니다. Vite 빌드 결과를 FastAPI 컨테이너의 `./static`에 포함해
API와 React 앱을 동일 오리진에서 제공합니다.

| 항목 | 현재 구현 |
| --- | --- |
| 배포 오케스트레이션 | .NET Aspire 13.5.2 AppHost |
| 배포 도구 | Azure Developer CLI (`azd`) |
| 실행 환경 | Azure Container Apps |
| 리소스 그룹 / 리전 | `rg-charrycharry` / Korea Central |
| 상태 점검 | `/api/health` HTTP health check |
| 로그 | Container Apps Log Analytics: 처리 시간·출처·작업 수·결정 이벤트 |
| Copilot 인증 | Aspire secret parameter → Container Apps secret |

```bash
azd auth login
az login
# github-token 은 Aspire secret parameter 다. azd 가 처음 배포 때 값을 물어보고
# .azure/<env>/config.json 의 infra.parameters.github_token 에 저장한다.
# (비대화식으로 넣으려면 이 파일에 직접 기록한다. 저장소에는 커밋되지 않는다.)
azd up
```

`azure.yaml`은 Aspire AppHost를 Container Apps 서비스로 게시합니다. AppHost는
`PublishWithContainerFiles`로 프론트엔드를 백엔드 컨테이너에 포함하고,
`GITHUB_TOKEN`을 평문 소스가 아닌 Container Apps secret으로 전달합니다.

## 16. 알려진 제한사항

1. 세션과 이월 작업이 메모리에만 저장됩니다.
2. Copilot 호출은 환경에 따라 30~50초가 걸릴 수 있습니다.
3. Planner fan-in 이후 실행되는 Estimator·Critic·Picker·Coach는 규칙 기반입니다.
4. Application Insights 분산 추적과 OIDC 자동 배포는 아직 없습니다.

## 17. 완료 기준

- 추천 카드와 직접 입력으로 작업을 담을 수 있습니다.
- 두 실행 모드가 서로 다른 선택 전략을 적용합니다.
- Copilot 또는 규칙 폴백으로 행동 카드가 생성됩니다.
- 에이전트 진행 과정이 SSE로 표시됩니다.
- 세 결정 버튼이 올바르게 다음 상태로 전환됩니다.
- 3회 연속 거부 시 종료 제안을 표시합니다.
- 프론트엔드 프로덕션 빌드가 성공합니다.
- 자동화된 핵심 파이프라인 계약 테스트가 통과합니다.
- Azure Container Apps에서 프론트엔드와 API가 동일 HTTPS 오리진으로 통신합니다.
