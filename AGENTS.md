# AGENTS.md

이 문서는 팀원들이 각자 사용하는 AI 코딩 에이전트(GitHub Copilot 등)가 **동일한 프로젝트 맥락과 규칙**을 공유하도록 하기 위한 지침서입니다.
사람이 읽어도 되고, 에이전트가 읽어도 됩니다. 내용이 바뀌면 이 파일을 먼저 업데이트해 주세요.

---

## ⚠️ 필수 제약 조건 (Hard Constraints)

> **🚨 아래 다섯 가지는 해커톤 규칙이며 협상 불가입니다. 위반 시 실격될 수 있습니다.**
> **AI 에이전트는 어떤 작업을 하든 아래 제약을 먼저 확인하고, 위반되는 제안은 하지 마세요.**

### 1️⃣ AI 코딩 도구는 **GitHub Copilot만** 사용

- ✅ 허용: **GitHub Copilot** (Copilot Chat, Copilot CLI, Copilot coding agent 등 Copilot 제품군)
- ❌ 금지: Cursor, Claude Code, ChatGPT, Gemini, Windsurf, Codeium, Tabnine 등 **그 외 모든 AI 코딩 도구**
- 다른 AI 도구용 설정 파일(`.cursorrules`, `.cursor/`, `CLAUDE.md`, `.windsurfrules` 등)을 레포에 추가하지 않습니다.
- 프로젝트 규칙은 이 `AGENTS.md`와 `.github/copilot-instructions.md`로만 관리합니다.

### 2️⃣ 배포·클라우드는 **Azure만** 사용

- ✅ 허용: **Microsoft Azure** 서비스만 (Static Web Apps, App Service, Azure Database, Cosmos DB, Blob Storage, Azure OpenAI 등)
- ❌ 금지: **AWS, GCP, Vercel, Netlify, Render, Railway, Heroku, Fly.io, Cloudflare Pages/Workers, Supabase, Firebase, PlanetScale** 등 Azure 이외의 모든 클라우드/PaaS/BaaS
- 타 클라우드의 SDK·CLI·의존성(`aws-sdk`, `@google-cloud/*`, `firebase`, `@supabase/supabase-js` 등)을 설치하지 않습니다.
- 타 플랫폼 배포 설정 파일(`vercel.json`, `netlify.toml`, `Procfile`, `app.yaml`, `render.yaml`, `firebase.json` 등)을 만들지 않습니다.

### 3️⃣ 결과물은 반드시 **웹 앱**

- ✅ 필수: 브라우저에서 URL로 접속해 사용하는 **웹 애플리케이션**. (React SPA + HTTP API 백엔드)
- ❌ 금지: 네이티브 모바일 앱(React Native, Flutter, Swift, Kotlin), 데스크톱 앱(Electron, Tauri), CLI 전용 도구, 노트북(.ipynb) 데모를 **최종 결과물로** 제출하는 것.
- 데모는 반드시 **배포된 웹 URL**에서 브라우저로 시연할 수 있어야 합니다. 로컬 스크립트 실행 결과만으로는 조건을 만족하지 않습니다.
- 모든 기능은 화면(UI)에서 조작 가능해야 합니다. API만 있고 화면이 없는 기능은 미완성으로 간주합니다.

### 4️⃣ AI 에이전트 구현은 **Microsoft Agent Framework** 필수

- ✅ 필수: **Microsoft Agent Framework** (`microsoft/agent-framework`)로 에이전트/워크플로를 구현합니다.
  - Python: `agent-framework` (본 프로젝트 채택)
  - .NET: `Microsoft.Agents.AI`
- ❌ 금지: LangChain, LlamaIndex, CrewAI, AutoGen(단독), OpenAI Assistants API 직접 호출 등 **다른 에이전트 프레임워크로 대체하는 것**.
- ⚠️ **Agent Framework에는 공식 JavaScript/TypeScript SDK가 없습니다.** 그래서 백엔드는 **Python**입니다. Node로 에이전트 로직을 구현하지 마세요.
- LLM 추론은 **Azure OpenAI**를 Agent Framework의 chat client로 연결해 사용합니다.

### 5️⃣ **Copilot SDK** 사용 필수

- ✅ 필수: **GitHub Copilot SDK**를 애플리케이션 코드에 실제로 통합합니다.
  - Python: `github-copilot-sdk` (본 프로젝트 채택, Python 3.11+)
  - Node/TS: `@github/copilot-sdk`
- 단순히 개발 중에 Copilot을 쓴 것으로는 이 조건을 만족하지 않습니다. **런타임에 SDK가 호출되어야** 합니다.
- Copilot SDK 세션 생성/프롬프트 전송/커스텀 툴 등록 코드는 `server/app/copilot/` 아래에 모읍니다.
- 데모 시나리오 중 **최소 한 개 이상의 기능이 Copilot SDK를 경유**하도록 설계합니다.

**에이전트 체크리스트 — 코드/의존성/설정을 추가하기 전에 매번 확인:**

- [ ] 이 패키지/서비스가 Azure 이외의 클라우드에 종속되지 않는가?
- [ ] Azure App Service / Static Web Apps 환경에서 그대로 동작하는가?
- [ ] 다른 AI 도구 전용 설정을 만들고 있지는 않은가?
- [ ] 이 기능이 **브라우저 화면에서** 사용 가능한가? (웹 앱 조건)
- [ ] 에이전트 로직을 Agent Framework 밖에서 직접 구현하고 있지는 않은가?
- [ ] Copilot SDK 통합이 런타임 코드에 살아있는가?

---

## 1. 프로젝트 개요

- **해커톤 프로젝트입니다.** 최우선 목표는 **정해진 시간 안에 동작하는 데모를 완성하는 것**입니다.
- 완벽한 아키텍처보다 **데모에서 실제로 보여지는 화면과 플로우**가 먼저입니다.
- 확장성/성능 최적화/테스트 커버리지는 데모가 끝난 뒤에 고민합니다.

- **서비스 이름: 아맞다 해야해 (Next Action 에이전트)**
- **한 줄 설명:** 할 일이 많아 못 고르는 사람과 귀찮아서 못 시작하는 사람에게, 에이전트 팀이 **다음 물리적 행동 딱 1개**만 골라주는 서비스.
- **핵심 데모 시나리오**
  1. 밀린 일을 카드에서 골라 담는다 (직접 입력도 가능)
  2. 에이전트 6개가 분해·추정·검증·선정하는 과정이 실시간 스트리밍된다
  3. 행동 카드 1개 + 선정 이유가 뜬다
  4. `했음` → 지연 없이 다음 행동 카드
  5. `하기싫음` → Coach가 30초짜리로 강등

> 상세 기획은 [PROJECT_PLAN.md](./PROJECT_PLAN.md) 참고.

### 에이전트 6개 (`server/app/agents/`)

| 에이전트 | 파일 | 역할 |
| --- | --- | --- |
| Capture | `capture_agent.py` | 덤프를 작업 목록으로 구조화 (마감·에너지 추출) |
| Planner | `planner_agent.py` | 작업을 물리적 행동으로 분해 |
| Estimator | `estimator_agent.py` | 소요시간·에너지 추정 (Planner와 병렬) |
| Critic | `critic_agent.py` | 추상적 행동 반려, 최대 2회 재계획 요구 |
| Picker | `picker_agent.py` | 도구 호출 후 1개 선정 + 이유 명시 (Copilot SDK로 이유 문장 생성) |
| Coach | `coach_agent.py` | "하기싫음" 시 30초 행동으로 강등 |

오케스트레이션(`orchestrator.py`)은 **병렬 fan-out/fan-in · Critic 루프 · 도구 호출 · 동적 핸드오프** 4가지 패턴을 씁니다.

**LLM 호출 범위(`AGENT_MODE`)** — 기본값은 `copilot` 입니다.
`GitHubCopilotAgent`(Agent Framework + Copilot SDK)가 담당하는 것은 두 가지입니다.

| 에이전트 | LLM이 하는 일 | 이유 |
| --- | --- | --- |
| **Planner** | 작업 → 물리적 행동 분해 **+ 행동별 "지금 해야 하는 이유"** | 정규식 템플릿으로는 "유튜브 보기" 같은 임의 입력을 감당할 수 없고, 쪼갤 필요 없는 일까지 3단계로 쪼개는 문제가 있었습니다 |

나머지(Capture·Estimator·Critic·Picker·Coach)는 규칙 기반입니다.

> ⚡ **LLM 호출은 세션당 1회뿐입니다. 이 원칙을 깨지 마세요.**
> 예전에는 Picker가 카드를 넘길 때마다 이유 문장을 LLM으로 만들어서, '했음'을 누를 때마다
> 20~60초씩 멈췄습니다. 지금은 Planner가 **시퀀스 전체와 각 행동의 이유를 한 번에** 만들어
> `action.plannedReason` 에 저장하고, Picker는 그걸 꺼내 쓰기만 합니다(카드 전환 10ms 이하).
> 결정 경로(`apply_decision` → `pick_next`)에는 **절대 LLM 호출을 넣지 마세요.**

- 모든 LLM 호출은 **타임아웃(기본 60초)·예외 시 규칙 기반으로 폴백**합니다. 데모가 멈추면 안 됩니다.
- `AGENT_MODE=rules` 는 네트워크가 막혔을 때 쓰는 **비상 스위치**입니다. 기본값으로 되돌리지 마세요.
- 새 에이전트를 LLM으로 만들 때도 **반드시 규칙 기반 폴백을 함께** 넣습니다.

**행동 크기 기준 (과분해 금지)** — `planner_agent.py`의 프롬프트가 이 기준을 강제합니다.
행동 1개는 "한 번 앉아서 끊지 않고 끝내는 덩어리"입니다.
`받은편지함 열기 / 답장 버튼 누르기 / 전송 버튼 누르기` 처럼 **UI 조작을 각각 행동으로 만들지 않습니다.**
`답장 3줄 써서 보내기` 하나가 맞습니다. 작업당 최대 3개(`MAX_ACTIONS_PER_TASK`), 보통 1~2개입니다.

**"다음에"(`later`)는 루프가 아니라 이월입니다.**
그 작업의 남은 행동 전체를 `deferred` 로 바꿔 오늘 목록에서 빼고,
`services/carryover_store.py` 에 기록해 다음 세션의 할 일 고르기 화면에 자동으로 담아줍니다.
같은 세션에서 미룬 카드를 다시 띄우지 마세요.

---

## 2. 기술 스택

| 영역 | 스택 |
| --- | --- |
| 결과물 형태 | **웹 앱 (브라우저 접속) 고정 · 네이티브/데스크톱/CLI 금지** |
| 프론트엔드 | React 18 + Vite (JavaScript, TS 아님) |
| 백엔드 | **Python + FastAPI** (Agent Framework·Copilot SDK가 Python이므로 고정) |
| AI 에이전트 | **Microsoft Agent Framework (`agent-framework`) 필수** |
| Copilot 연동 | **GitHub Copilot SDK (`github-copilot-sdk`) 필수** |
| LLM | **Azure OpenAI** (Agent Framework의 chat client로 연결) |
| Python 런타임 | **Python 3.12 이상** (Azure App Service 지원 · Agent Framework 3.10+, Copilot SDK 3.11+) |
| Node 런타임 | **Node 20 LTS 고정** (프론트엔드 빌드 전용) |
| 클라우드 | **Microsoft Azure (고정 · 타 클라우드 금지)** |
| 패키지 매니저 | 프론트 **npm** / 백엔드 **pip + requirements.txt** (yarn·pnpm·poetry 금지) |
| 데이터베이스 | <!-- TODO: 필요해지면 Azure 관리형 서비스로. Azure Database for PostgreSQL 또는 Azure Cosmos DB 후보 --> |
| 스타일링 | 순수 CSS (`client/src/index.css`) <!-- TODO: 필요해지면 팀 합의 후 변경 --> |
| 상태 관리 | React 내장 훅 (`useState` / `useContext`) <!-- TODO: 정말 필요할 때만 라이브러리 도입 --> |

> 스택이 확정되면 TODO를 지우고 실제 값으로 채워주세요. 확정 전에는 에이전트가 임의로 라이브러리를 고르지 않습니다.
> 단, **결과물 형태 / 백엔드 언어 / AI 에이전트 / Copilot 연동 / 클라우드**는 해커톤 필수 제약이므로 변경 대상이 아닙니다.

### 배포 (Azure 전용) — **배포 완료됨**

**🌐 배포 URL: https://api.yellowisland-2590cef7.koreacentral.azurecontainerapps.io/**

Aspire AppHost가 리소스 그래프를 정의하고 `azd`가 **Azure Container Apps**로 배포합니다.
FastAPI 컨테이너 하나가 API(`/api/*`)와 빌드된 React 정적 파일을 함께 서빙합니다.

| 항목 | 값 |
| --- | --- |
| 구독 | Azure for Students (`1e7ffbcb-314b-41c5-a6b5-7ac6b16267f9`) |
| 리소스 그룹 | `rg-charrycharry` |
| 리전 | Korea Central |
| 오케스트레이션 | **.NET Aspire 13.5.2** (`aspire/AppHost`) |
| 배포 대상 | **Azure Container Apps** (`api`) |
| 컨테이너 레지스트리 | `acaacrs2m3nsbbid7r4` |
| azd 환경 | `charrycharry` |

Aspire 리소스 구성 (`aspire/AppHost/AppHost.cs`):

- `AddUvicornApp("api", ...)` — FastAPI 백엔드. 외부 공개 엔드포인트 + `/api/health` 헬스체크
- `AddViteApp("web", ...)` — React 프론트엔드. **빌드 전용 리소스**
- `api.PublishWithContainerFiles(web, "./static")` — Vite 빌드 결과를 백엔드 컨테이너 `./static` 으로 복사
- `AddParameter("github-token", secret: true)` — Copilot SDK 토큰. Container Apps 시크릿으로 주입
- `WithDashboard(false)` — Azure for Students 에서 `aspire-dashboard` 프로비저닝이 실패해 꺼둠

- DB가 필요해지면 로컬 파일 DB나 타사 BaaS 대신 **Azure 관리형 서비스**를 사용합니다.
- 프론트엔드는 상대경로 `/api` 를 쓰므로 같은 오리진에서 서빙되어 CORS 설정이 필요 없습니다.

### 런타임 버전 고정

- **백엔드: Python 3.12 이상.** App Service 런타임 지정 시 `PYTHON:3.12` 를 사용합니다.
  - 로컬은 `server/.venv` 가상환경을 사용합니다. 전역 설치하지 마세요.
  - `agent-framework`(3.10+), `github-copilot-sdk`(3.11+) 요구사항을 모두 만족하는 버전입니다.
- **프론트엔드: Node 20 LTS.** 빌드/개발 서버 전용이며, 런타임 서버로 쓰지 않습니다.
  - 루트와 `client/` `package.json`에 `engines`가 명시되어 있습니다.
    ```json
    "engines": { "node": ">=20 <21" }
    ```
  - `.nvmrc`(`20`)로 팀원 간 로컬 환경을 통일합니다. `nvm use` 로 적용하세요.
- Azure App Service가 지원하지 않는 런타임 버전은 사용하지 않습니다.

---

## 3. 디렉터리 구조

실제 레포 구조입니다. 폴더가 추가/변경되면 **이 섹션을 함께 업데이트**해 주세요.

> ✅ **Python 마이그레이션 완료.** 백엔드는 Python + FastAPI 단일 스택이며 `server/src/`(Express)는 삭제됐습니다.
> 프론트엔드 계약(`/api/sessions`, SSE 이벤트 스키마, `{success, data}` 응답)은 그대로 유지됩니다.

```
.
├── client/                     # React 프론트엔드 (Vite, JavaScript)
│   ├── index.html
│   ├── vite.config.js          # dev proxy: /api → http://localhost:8000
│   ├── .env.example
│   ├── package.json
│   └── src/
│       ├── main.jsx            # 진입점
│       ├── App.jsx             # 루트 컴포넌트 (NextActionPage 렌더)
│       ├── index.css
│       ├── api/                # 백엔드 호출 함수 모음 (health.js, sessions.js)
│       ├── components/         # 재사용 UI (TaskPicker, AgentTrace, ActionCard)
│       └── pages/              # 라우트 단위 화면 (NextActionPage)
├── server/                     # Python + FastAPI 백엔드
│   ├── requirements.txt        # fastapi, uvicorn, agent-framework-core, agent-framework-github-copilot
│   ├── .env.example
│   └── app/
│       ├── main.py             # FastAPI 앱 부팅 (uvicorn 진입점, PORT || 8000)
│       ├── routers/            # APIRouter 정의 (health.py, sessions.py)
│       ├── services/           # 비즈니스 로직 (session_store.py, agent_tools.py)
│       ├── agents/             # Agent Framework 에이전트 6개 + orchestrator.py
│       └── copilot/            # GitHub Copilot SDK 클라이언트 (client.py)
├── aspire/
│   └── AppHost/                # .NET Aspire AppHost (배포 리소스 그래프 정의)
│       └── AppHost.cs
├── azure.yaml                  # azd 설정 (Aspire AppHost → Azure Container Apps)
├── package.json                # 루트: concurrently로 client+server 동시 실행
├── .nvmrc                      # Node 20 (프론트엔드 빌드용)
├── .gitignore
├── AGENTS.md
├── PROJECT_PLAN.md             # 기획안 (문제 정의 · 아키텍처 · 데모 시나리오)
└── README.md
```

- 폴더는 **필요해질 때 만듭니다.** 파일 한 개 넣자고 미리 5단계 폴더를 파지 않습니다.
- 프론트엔드는 `client/package.json`, 백엔드는 `server/requirements.txt`로 의존성을 관리합니다.
- 프론트엔드는 **ESM(`"type": "module"`)** 을 사용합니다. `require` 대신 `import`를 쓰세요.
- 에이전트 관련 코드는 `server/app/agents/`, Copilot SDK 관련 코드는 `server/app/copilot/`에 모읍니다. 라우터에 직접 쓰지 마세요.

---

## 4. 개발 명령어

프론트엔드는 **npm**, 백엔드는 **pip + requirements.txt**로 통일합니다. (yarn / pnpm / poetry 사용 금지)

### 최초 1회 설치

```bash
# 프론트엔드
npm run install:all

# 백엔드 (Python 3.12 가상환경)
cd server && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 개발 서버 실행

```bash
# 루트에서 프론트 + 백엔드 동시 실행 (권장)
npm run dev
#   client → http://localhost:5173
#   server → http://localhost:8000  (FastAPI 문서: /docs)

# 개별 실행이 필요할 때
npm run dev:client
cd server && source .venv/bin/activate && uvicorn app.main:app --reload --port 8000
```

- Vite dev server의 `/api` 요청은 `http://localhost:8000`으로 프록시됩니다. 프론트에서 CORS 걱정 없이 `/api/...`로 호출하세요.

### 빌드 / 프로덕션 실행

```bash
# 프론트엔드 프로덕션 빌드 → client/dist
npm run build

# 백엔드 프로덕션 실행 (Azure App Service의 시작 명령과 동일)
cd server && uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### 환경 변수

```bash
# 각 .env.example 을 복사해서 사용합니다. 실제 .env 는 커밋하지 않습니다.
cp server/.env.example server/.env
cp client/.env.example client/.env

# server: PORT, CORS_ORIGIN,
#         AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT  (Agent Framework)
#         GITHUB_TOKEN                                                          (Copilot SDK)
# client: VITE_API_BASE_URL (로컬은 비워두면 Vite proxy가 처리)
```

> 배포 환경에서는 `.env` 대신 **Azure App Service의 Application Settings** /
> **Static Web Apps의 환경 변수(구성)** 에 값을 등록합니다. 키를 코드에 넣지 마세요.

### 배포 (Azure · 필수)

배포는 **Aspire AppHost + azd** 로 합니다. 배포 URL은
https://api.yellowisland-2590cef7.koreacentral.azurecontainerapps.io/ 입니다.

필요한 도구: `.NET SDK 10`, `azd`, `az`, Docker Desktop(실행 중이어야 함).

```bash
# 1) 로그인 (최초 1회)
azd auth login
az login

# 2) 배포 (프로비저닝 + 배포)
azd up

# 코드만 바뀐 경우
azd deploy

# 3) 로컬에서 Aspire 대시보드로 실행해보기
aspire run           # 또는 dotnet run --project aspire/AppHost
```

**Copilot SDK 토큰 주입** — 컨테이너에는 로그인된 Copilot CLI 자격 증명이 없으므로
토큰을 반드시 넣어야 합니다. 없으면 LLM 호출이 전부 규칙 기반으로 폴백합니다.

```bash
# .azure/<env>/config.json 의 infra.parameters.github_token 에 저장됩니다.
# .azure/ 는 gitignore 되어 있으므로 토큰이 커밋되지 않습니다.
# github-token 은 Aspire secret parameter 다. azd 가 처음 배포 때 값을 물어보고
# .azure/<env>/config.json 의 infra.parameters.github_token 에 저장한다.
# (비대화식으로 넣으려면 이 파일에 직접 기록한다. 저장소에는 커밋되지 않는다.)
```

- 배포는 **제출 필수 조건**입니다. 데모 당일에 몰아서 하지 말고 스캐폴드 단계에서 한 번 올려두세요.
- 배포 후에는 반드시 실제 URL에서 세션 하나를 돌려 **`(Copilot)`** 으로 분해되는지 확인하세요.
  `(규칙 기반)` 이 뜨면 토큰이 안 들어간 것입니다.

---

## 5. 코드 컨벤션

### 공통

- 주석은 **왜(why)** 를 설명할 때만 답니다. 코드가 설명하는 내용을 반복하지 않습니다.
- JS(프론트): 들여쓰기 2칸, 세미콜론 사용, 문자열은 작은따옴표(`'`), 변수/함수는 `camelCase`.
- Python(백엔드): 들여쓰기 4칸, PEP 8, 변수/함수는 `snake_case`, 클래스는 `PascalCase`.
- 상수는 양쪽 모두 `UPPER_SNAKE_CASE`.

### 프론트엔드 (React)

- 컴포넌트 파일명과 컴포넌트명은 `PascalCase`로 일치시킵니다. (`UserCard.jsx` → `UserCard`)
- 훅은 `use`로 시작합니다. (`useUserList.js`)
- 함수형 컴포넌트 + 훅만 사용합니다. 클래스 컴포넌트는 쓰지 않습니다.
- 재사용되는 UI는 `components/`, 라우트 단위 화면은 `pages/`.
- API 호출은 컴포넌트에 직접 쓰지 말고 `api/` 안의 함수로 감싸서 씁니다.

### 백엔드 (FastAPI)

- 파일명은 `snake_case`로 통일합니다. (예: `restaurant_router.py`)
- API 경로는 **복수형 명사 + kebab-case**로 씁니다.
  - 좋음: `GET /api/restaurants`, `GET /api/restaurants/{id}`, `POST /api/restaurants`
  - 나쁨: `GET /api/getRestaurantList`
- 모든 API는 `/api` 프리픽스를 붙입니다. (`APIRouter(prefix='/api')`)
- 응답 형식을 통일합니다.
  ```python
  # 성공
  return {'success': True, 'data': result}
  # 실패
  raise HTTPException(status_code=400, detail='에러 메시지')
  ```
- 라우터는 경로 정의만, 실제 로직은 `services/`에 둡니다.
- 에이전트 정의는 `agents/`, Copilot SDK 호출은 `copilot/`에만 둡니다. 라우터에서 프레임워크를 직접 조립하지 않습니다.
- LLM/Copilot 호출은 모두 `async` 로 작성해 요청이 블로킹되지 않게 합니다.

### AI 에이전트 (Microsoft Agent Framework)

- 에이전트는 `server/app/agents/` 안에서 Agent Framework API로 정의합니다.
- chat client는 **Azure OpenAI**를 사용하고, 엔드포인트·키·배포명은 환경 변수로만 주입합니다.
- 툴(function tool)은 순수 함수로 작성해 `services/`의 로직을 호출하는 얇은 래퍼로 둡니다.
- 프레임워크가 제공하는 기능(워크플로, 미들웨어, 스레드)을 직접 재구현하지 않습니다.

### Copilot SDK

- `server/app/copilot/` 안에서 클라이언트/세션 생성을 감싸고, 나머지 코드는 그 래퍼만 씁니다.
- 인증 토큰은 환경 변수(`GITHUB_TOKEN`)로만 주입합니다. 코드에 넣지 않습니다.
- 세션은 사용 후 반드시 정리(`disconnect` / `stop`)합니다.

---

## 6. AI 에이전트를 위한 지침

**해커톤 모드입니다. 빠르고, 단순하고, 동작하는 코드가 정답입니다.**

- **과도한 추상화 금지.** 한 번만 쓰이는 코드에 인터페이스/제네릭/팩토리/디자인 패턴을 넣지 않습니다. 중복이 3번 나오면 그때 묶습니다.
- **데모에 안 보이는 기능은 만들지 않습니다.** 요청받지 않은 로깅 시스템, 권한 체계, 캐싱, 에러 리포팅 등을 "미리" 추가하지 않습니다.
- **새 의존성 추가 전에 반드시 물어봅니다.** 표준 라이브러리나 이미 설치된 패키지로 해결되면 그걸 씁니다.
  추가가 필요하다면 **Azure App Service / Static Web Apps 환경에서 동작 가능한지 먼저 확인**합니다.
  - 타 클라우드(AWS/GCP/Firebase/Supabase 등)에 종속된 SDK는 후보에서 제외합니다.
  - **에이전트 관련 라이브러리는 추가하지 않습니다.** Agent Framework로 해결합니다. (LangChain 등 금지)
  - Python 3.12 / Node 20에서 동작하지 않거나, 네이티브 빌드가 필요한 무거운 패키지는 피합니다.
  - 특정 플랫폼 전용 런타임(Vercel Edge, Cloudflare Workers 등)을 전제로 하는 패키지는 쓰지 않습니다.
- **기존 코드 스타일을 따릅니다.** 새 스타일을 도입하지 말고, 주변 파일을 먼저 읽고 같은 방식으로 씁니다.
- **큰 리팩터링은 먼저 물어봅니다.** 요청 범위 밖의 파일을 건드려야 할 것 같으면 진행 전에 확인합니다.
- **변경은 최소 범위로.** 요청받은 것만 고치고, 눈에 띄는 무관한 문제는 고치지 말고 알려만 줍니다.
- **모르면 추측하지 말고 물어봅니다.** 특히 스택이 TODO로 남아있는 항목(DB 등)은 임의로 정하지 않습니다.
- **[필수 제약 조건](#️-필수-제약-조건-hard-constraints)을 항상 먼저 확인합니다.** 배포/인프라/외부 서비스 관련 제안은 **Azure 범위 안에서만** 합니다.
- **새 기능은 화면까지 만들어야 끝입니다.** API만 만들고 UI를 빼놓지 않습니다. (웹 앱 필수 조건)
- **작업 후 실제로 동작하는지 확인합니다.** 최소한 서버가 뜨는지, 화면이 렌더되는지는 확인합니다.

### 커밋 메시지

Conventional Commits 형식을 씁니다. 제목은 한 줄, 한국어/영어 무관.

```
<type>: <내용>
```

- `feat:` 새 기능
- `fix:` 버그 수정
- `docs:` 문서
- `style:` 포맷팅 (동작 변화 없음)
- `refactor:` 리팩터링
- `chore:` 설정, 패키지 등 기타

예) `feat: 맛집 목록 조회 API 추가`

---

## 7. 하지 말아야 할 것

### 🚫 제약 조건 위반 (최우선 금지)

- ❌ **타 클라우드 SDK·의존성 추가 금지.** `aws-sdk`, `@aws-sdk/*`, `@google-cloud/*`, `firebase`, `firebase-admin`, `@supabase/supabase-js`, `@vercel/*`, `@netlify/*` 등.
- ❌ **Azure 외 플랫폼 배포 설정 파일 생성 금지.** `vercel.json`, `netlify.toml`, `Procfile`, `app.yaml`, `render.yaml`, `railway.json`, `fly.toml`, `firebase.json`, `wrangler.toml` 등.
- ❌ **타 클라우드 관리형 서비스 사용 금지.** DB, 스토리지, 인증, 함수 실행 모두 Azure 서비스로 해결합니다.
- ❌ **GitHub Copilot 외 AI 도구 사용 및 관련 설정 파일 추가 금지.** `.cursorrules`, `.cursor/`, `CLAUDE.md`, `.windsurfrules` 등.
- ❌ **Azure App Service가 지원하지 않는 런타임 버전 사용 금지.** (Python 3.12 이상 / Node 20 고정)
- ❌ **웹 앱이 아닌 형태의 결과물 금지.** React Native / Flutter / Electron / Tauri / CLI 전용 도구 / 노트북 데모.
- ❌ **Agent Framework 외 에이전트 프레임워크 사용 금지.** LangChain, LlamaIndex, CrewAI, OpenAI Assistants API 직접 호출 등.
- ❌ **Copilot SDK 통합 제거·우회 금지.** 런타임에 SDK를 실제로 호출하는 경로가 항상 있어야 합니다.
- ❌ **Azure 배포 생략 금지.** 로컬에서만 도는 데모는 제출 조건을 만족하지 않습니다.

### 🚫 일반 금지

- ❌ **시크릿 하드코딩 금지.** API 키, DB 접속 정보, 토큰은 무조건 `.env`로. `.env`는 커밋하지 않습니다.
  (배포 환경에서는 Azure App Service의 Application Settings / Static Web Apps의 환경 변수를 사용합니다.)
- ❌ **`main` 브랜치에 직접 푸시 금지.** 기능별 브랜치(`feat/xxx`, `fix/xxx`)를 만들고 PR로 머지합니다.
- ❌ **`--force` 푸시 금지.** 특히 공유 브랜치에는 절대 금지.
- ❌ **대규모 파일 재작성 금지.** 파일 전체를 갈아엎지 말고 필요한 부분만 수정합니다.
- ❌ **남의 작업 영역 임의 수정 금지.** 다른 팀원이 작업 중인 파일은 먼저 물어보고 건드립니다.
- ❌ **`node_modules`, 빌드 산출물 커밋 금지.** `.gitignore`를 먼저 확인합니다.
- ❌ **요청하지 않은 패키지 설치/업그레이드 금지.**
- ❌ **동작 확인 없이 "완료" 선언 금지.**

---

<!-- TODO: 팀원 이름과 담당 영역을 여기에 적어두면 협업이 편합니다. -->
