# AGENTS.md

이 문서는 팀원들이 각자 사용하는 AI 코딩 에이전트(GitHub Copilot 등)가 **동일한 프로젝트 맥락과 규칙**을 공유하도록 하기 위한 지침서입니다.
사람이 읽어도 되고, 에이전트가 읽어도 됩니다. 내용이 바뀌면 이 파일을 먼저 업데이트해 주세요.

---

## ⚠️ 필수 제약 조건 (Hard Constraints)

> **🚨 이 두 가지는 해커톤 규칙이며 협상 불가입니다. 위반 시 실격될 수 있습니다.**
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

**에이전트 체크리스트 — 코드/의존성/설정을 추가하기 전에 매번 확인:**

- [ ] 이 패키지/서비스가 Azure 이외의 클라우드에 종속되지 않는가?
- [ ] Azure App Service / Static Web Apps 환경에서 그대로 동작하는가?
- [ ] 다른 AI 도구 전용 설정을 만들고 있지는 않은가?

---

## 1. 프로젝트 개요

- **해커톤 프로젝트입니다.** 최우선 목표는 **정해진 시간 안에 동작하는 데모를 완성하는 것**입니다.
- 완벽한 아키텍처보다 **데모에서 실제로 보여지는 화면과 플로우**가 먼저입니다.
- 확장성/성능 최적화/테스트 커버리지는 데모가 끝난 뒤에 고민합니다.

- **서비스 이름: 지금 이거만 (Next Action 에이전트)**
- **한 줄 설명:** 할 일이 많아 못 고르는 사람과 귀찮아서 못 시작하는 사람에게, 에이전트 팀이 **다음 물리적 행동 딱 1개**만 골라주는 서비스.
- **핵심 데모 시나리오**
  1. 머릿속을 텍스트박스에 그대로 던진다 ("보고서, 메일 답장, 장보기, 운동…")
  2. 에이전트 6개가 분해·추정·검증·선정하는 과정이 실시간 스트리밍된다
  3. 행동 카드 1개 + 선정 이유가 뜬다
  4. `했음` → 지연 없이 다음 행동 카드
  5. `하기싫음` → Coach가 30초짜리로 강등

> 상세 기획은 [PROJECT_PLAN.md](./PROJECT_PLAN.md) 참고.

### 에이전트 6개 (`server/src/services/agents/`)

| 에이전트 | 파일 | 역할 |
| --- | --- | --- |
| Capture | `captureAgent.js` | 덤프를 작업 목록으로 구조화 (마감·에너지 추출) |
| Planner | `plannerAgent.js` | 작업을 물리적 행동으로 분해 |
| Estimator | `estimatorAgent.js` | 소요시간·에너지 추정 (Planner와 병렬) |
| Critic | `criticAgent.js` | 추상적 행동 반려, 최대 2회 재계획 요구 |
| Picker | `pickerAgent.js` | 도구 호출 후 1개 선정 + 이유 명시 |
| Coach | `coachAgent.js` | "하기싫음" 시 30초 행동으로 강등 |

오케스트레이션(`orchestrator.js`)은 **병렬 fan-out/fan-in · Critic 루프 · 도구 호출 · 동적 핸드오프** 4가지 패턴을 씁니다.
에이전트 판단 로직은 현재 **규칙 기반**입니다. LLM으로 교체할 때는 각 `run*Agent()` 함수 내부만 바꾸면 되고, 입출력 형태는 그대로 둡니다.

---

## 2. 기술 스택

| 영역 | 스택 |
| --- | --- |
| 프론트엔드 | React 18 + Vite (JavaScript, TS 아님) |
| 백엔드 | Node.js + Express 4 (ESM) |
| Node 런타임 | **Node 20 LTS 고정** (Azure App Service 지원 버전) |
| 클라우드 | **Microsoft Azure (고정 · 타 클라우드 금지)** |
| 패키지 매니저 | **npm** (팀 전체 통일, yarn/pnpm 금지) |
| 데이터베이스 | <!-- TODO: 필요해지면 Azure 관리형 서비스로. Azure Database for PostgreSQL 또는 Azure Cosmos DB 후보 --> |
| 스타일링 | 순수 CSS (`client/src/index.css`) <!-- TODO: 필요해지면 팀 합의 후 변경 --> |
| 상태 관리 | React 내장 훅 (`useState` / `useContext`) <!-- TODO: 정말 필요할 때만 라이브러리 도입 --> |

> 스택이 확정되면 TODO를 지우고 실제 값으로 채워주세요. 확정 전에는 에이전트가 임의로 라이브러리를 고르지 않습니다.

### 배포 (Azure 전용)

| 대상 | 기본 후보 |
| --- | --- |
| React 프론트엔드 | **Azure Static Web Apps** |
| Node.js + Express 백엔드 | **Azure App Service** (Linux, Node LTS) |
| 데이터베이스 (필요 시) | **Azure Database for PostgreSQL** 또는 **Azure Cosmos DB** |
| 파일/이미지 저장 (필요 시) | **Azure Blob Storage** |

<!-- TODO: 최종 배포 방식 확정 후 여기에 실제 리소스 이름/리전/배포 절차를 적어주세요. -->
<!-- TODO: Azure 구독/리소스 그룹 정보와 배포 담당자를 명시해주세요. -->

- 위는 **기본 후보**일 뿐이며 최종 선택은 팀이 결정합니다. 다만 **선택지는 Azure 서비스 안에서만** 고릅니다.
- DB가 필요해지면 로컬 파일 DB나 타사 BaaS 대신 **Azure 관리형 서비스**를 사용합니다.

### Node 런타임 버전 고정

- 로컬과 배포 환경의 Node 버전을 **Node 20 LTS**로 맞춥니다. (Azure App Service 지원 런타임)
- 루트 / `client/` / `server/` 세 `package.json` 모두에 `engines`가 명시되어 있습니다.
  ```json
  "engines": { "node": ">=20 <21" }
  ```
- `.nvmrc`(`20`)로 팀원 간 로컬 환경을 통일합니다. `nvm use` 로 적용하세요.
- Azure가 지원하지 않는 최신/홀수 버전 Node 기능은 사용하지 않습니다.
- App Service 런타임 지정 시 `NODE:20-lts` 를 사용합니다.

---

## 3. 디렉터리 구조

실제 레포 구조입니다. 폴더가 추가/변경되면 **이 섹션을 함께 업데이트**해 주세요.

```
.
├── client/                     # React 프론트엔드 (Vite, JavaScript)
│   ├── index.html
│   ├── vite.config.js          # dev proxy: /api → http://localhost:3000
│   ├── .env.example
│   └── src/
│       ├── main.jsx            # 진입점
│       ├── App.jsx             # 루트 컴포넌트 (NextActionPage 렌더)
│       ├── index.css
│       ├── api/                # 백엔드 호출 함수 모음 (health.js, sessions.js)
│       ├── components/         # 재사용 UI (DumpForm, AgentTrace, ActionCard)
│       └── pages/              # 라우트 단위 화면 (NextActionPage)
├── server/                     # Node.js + Express 백엔드 (ESM)
│   ├── .env.example
│   └── src/
│       ├── index.js            # 서버 부팅 (process.env.PORT || 3000)
│       ├── app.js              # Express 앱 구성 (CORS, JSON, 라우터)
│       ├── routes/             # Express 라우터 (index.js, healthRoutes.js, sessionRoutes.js)
│       ├── controllers/        # 요청 처리 로직 (healthController.js, sessionsController.js)
│       ├── middlewares/        # 공통 미들웨어 (errorHandler.js)
│       └── services/           # 비즈니스 로직
│           ├── sessionStore.js     # 에이전트 공유 세션 상태 (인메모리)
│           ├── agentTools.js       # Picker가 호출하는 도구 3종
│           ├── orchestrator.js     # 병렬 fan-out · Critic 루프 · 핸드오프
│           └── agents/             # 에이전트 6개
├── package.json                # 루트: concurrently로 client+server 동시 실행
├── .nvmrc                      # Node 20
├── .gitignore
├── AGENTS.md
├── PROJECT_PLAN.md             # 기획안 (문제 정의 · 아키텍처 · 데모 시나리오)
└── README.md
```

- 폴더는 **필요해질 때 만듭니다.** 파일 한 개 넣자고 미리 5단계 폴더를 파지 않습니다.
- `client/`, `server/`, 그리고 루트가 각각 독립된 `package.json`을 가집니다.
- 프론트엔드/백엔드 모두 **ESM(`"type": "module"`)** 을 사용합니다. `require` 대신 `import`를 쓰세요.

---

## 4. 개발 명령어

패키지 매니저는 **npm**으로 통일합니다. (yarn / pnpm 사용 금지)

### 최초 1회 설치

```bash
# 루트에서 한 번에 (루트 + client + server)
npm run install:all
```

### 개발 서버 실행

```bash
# 루트에서 프론트 + 백엔드 동시 실행 (권장)
npm run dev
#   client → http://localhost:5173
#   server → http://localhost:3000

# 개별 실행이 필요할 때
npm run dev:client
npm run dev:server
```

- Vite dev server의 `/api` 요청은 `http://localhost:3000`으로 프록시됩니다. 프론트에서 CORS 걱정 없이 `/api/...`로 호출하세요.

### 빌드 / 프로덕션 실행

```bash
# 프론트엔드 프로덕션 빌드 → client/dist
npm run build

# 백엔드 프로덕션 실행 (Azure App Service의 시작 명령과 동일)
npm start
```

### 환경 변수

```bash
# 각 .env.example 을 복사해서 사용합니다. 실제 .env 는 커밋하지 않습니다.
cp server/.env.example server/.env
cp client/.env.example client/.env

# server: PORT, CORS_ORIGIN
# client: VITE_API_BASE_URL (로컬은 비워두면 Vite proxy가 처리)
```

> 배포 환경에서는 `.env` 대신 **Azure App Service의 Application Settings** /
> **Static Web Apps의 환경 변수(구성)** 에 값을 등록합니다.

### 배포 (Azure)

```bash
# TODO: Azure CLI 로그인 및 배포 명령어를 확정 후 채워주세요.
# 예) az login
# 예) az webapp up --runtime "NODE:20-lts" --sku B1   # 백엔드 (App Service)
# 예) Static Web Apps 는 GitHub Actions 연동으로 자동 배포
```

---

## 5. 코드 컨벤션

### 공통

- 들여쓰기 2칸, 세미콜론 사용, 문자열은 작은따옴표(`'`)로 통일합니다.
- 변수/함수는 `camelCase`, 상수는 `UPPER_SNAKE_CASE`.
- 주석은 **왜(why)** 를 설명할 때만 답니다. 코드가 설명하는 내용을 반복하지 않습니다.

### 프론트엔드 (React)

- 컴포넌트 파일명과 컴포넌트명은 `PascalCase`로 일치시킵니다. (`UserCard.jsx` → `UserCard`)
- 훅은 `use`로 시작합니다. (`useUserList.js`)
- 함수형 컴포넌트 + 훅만 사용합니다. 클래스 컴포넌트는 쓰지 않습니다.
- 재사용되는 UI는 `components/`, 라우트 단위 화면은 `pages/`.
- API 호출은 컴포넌트에 직접 쓰지 말고 `api/` 안의 함수로 감싸서 씁니다.

### 백엔드 (Express)

- 파일명은 `camelCase` 또는 `kebab-case` 중 하나로 통일합니다. (예: `userRoutes.js`)
- API 경로는 **복수형 명사 + kebab-case**로 씁니다.
  - 좋음: `GET /api/restaurants`, `GET /api/restaurants/:id`, `POST /api/restaurants`
  - 나쁨: `GET /api/getRestaurantList`
- 모든 API는 `/api` 프리픽스를 붙입니다.
- 응답 형식을 통일합니다.
  ```js
  // 성공
  res.json({ success: true, data: result });
  // 실패
  res.status(400).json({ success: false, message: '에러 메시지' });
  ```
- 라우터는 경로 정의만, 실제 로직은 컨트롤러에 둡니다.

---

## 6. AI 에이전트를 위한 지침

**해커톤 모드입니다. 빠르고, 단순하고, 동작하는 코드가 정답입니다.**

- **과도한 추상화 금지.** 한 번만 쓰이는 코드에 인터페이스/제네릭/팩토리/디자인 패턴을 넣지 않습니다. 중복이 3번 나오면 그때 묶습니다.
- **데모에 안 보이는 기능은 만들지 않습니다.** 요청받지 않은 로깅 시스템, 권한 체계, 캐싱, 에러 리포팅 등을 "미리" 추가하지 않습니다.
- **새 의존성 추가 전에 반드시 물어봅니다.** 표준 라이브러리나 이미 설치된 패키지로 해결되면 그걸 씁니다.
  추가가 필요하다면 **Azure App Service / Static Web Apps 환경에서 동작 가능한지 먼저 확인**합니다.
  - 타 클라우드(AWS/GCP/Firebase/Supabase 등)에 종속된 SDK는 후보에서 제외합니다.
  - 네이티브 빌드가 필요하거나 Node LTS 버전과 호환되지 않는 패키지는 피합니다.
  - 특정 플랫폼 전용 런타임(Vercel Edge, Cloudflare Workers 등)을 전제로 하는 패키지는 쓰지 않습니다.
- **기존 코드 스타일을 따릅니다.** 새 스타일을 도입하지 말고, 주변 파일을 먼저 읽고 같은 방식으로 씁니다.
- **큰 리팩터링은 먼저 물어봅니다.** 요청 범위 밖의 파일을 건드려야 할 것 같으면 진행 전에 확인합니다.
- **변경은 최소 범위로.** 요청받은 것만 고치고, 눈에 띄는 무관한 문제는 고치지 말고 알려만 줍니다.
- **모르면 추측하지 말고 물어봅니다.** 특히 스택이 TODO로 남아있는 항목(DB, 패키지 매니저 등)은 임의로 정하지 않습니다.
- **[필수 제약 조건](#️-필수-제약-조건-hard-constraints)을 항상 먼저 확인합니다.** 배포/인프라/외부 서비스 관련 제안은 **Azure 범위 안에서만** 합니다.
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
- ❌ **Azure App Service가 지원하지 않는 Node 버전 사용 금지.**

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
