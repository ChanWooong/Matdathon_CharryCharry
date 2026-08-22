# Matdathon_CharryCharry

**아맞다 해야해** — "오늘 뭐 하지?"를 없애는 Next Action 에이전트.
할 일을 관리하지 않습니다. **결정과 착수를 대신합니다.**

React(Vite) 프론트엔드 + Node.js/Express 백엔드.

> 🤖 AI 코딩 에이전트를 사용한다면 **[AGENTS.md](./AGENTS.md)를 먼저 읽어주세요.**
> 프로젝트 규칙과 **필수 제약 조건(GitHub Copilot 전용 / Azure 전용)** 이 정리되어 있습니다.

밀린 일을 카드에서 골라 담으면 에이전트 6개(Capture / Planner / Estimator / Critic / Picker / Coach)가
분해·추정·검증·선정을 거쳐 **다음 물리적 행동 1개**만 남깁니다.
상세 기획은 [PROJECT_PLAN.md](./PROJECT_PLAN.md) 참고.

## 요구 사항

- **Node.js 20 LTS** (Azure App Service 지원 버전) — `.nvmrc` 제공
- **npm** (yarn / pnpm 사용 금지)

```bash
nvm use   # .nvmrc 의 Node 20 사용
```

## 설치

```bash
git clone https://github.com/ChanWooong/Matdathon_CharryCharry.git
cd Matdathon_CharryCharry

# 루트 + client + server 의존성 한 번에 설치
npm run install:all
```

## 환경 변수

```bash
cp server/.env.example server/.env
cp client/.env.example client/.env
```

| 위치 | 키 | 설명 |
| --- | --- | --- |
| `server/.env` | `PORT` | 서버 포트 (기본 3000). Azure에서는 자동 주입되므로 설정하지 않음 |
| `server/.env` | `CORS_ORIGIN` | 허용 오리진 (기본 `http://localhost:5173`) |
| `client/.env` | `VITE_API_BASE_URL` | 백엔드 주소. 로컬은 비워두면 Vite proxy가 처리 |

실제 `.env` 파일은 **커밋하지 않습니다.**

## 개발 서버 실행

```bash
npm run dev
```

- 프론트엔드: http://localhost:5173
- 백엔드: http://localhost:3000

`npm run dev` 하나로 둘 다 실행됩니다. 개별 실행은 `npm run dev:client` / `npm run dev:server`.

브라우저에서 http://localhost:5173 을 열면 할 일 고르기 화면이 뜹니다.
카드에서 할 일을 담고 모드를 고른 뒤 **다음에 할 것 하나만 받기**를 누르면
에이전트 진행 과정이 스트리밍되고 행동 카드 1개가 나옵니다.

## API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `GET` | `/api/health` | 서버 상태 확인 → `{ "status": "ok", "timestamp": "..." }` |
| `POST` | `/api/sessions` | 덤프 제출 → `{ sessionId, mode }`. body: `{ dump, mode: "sprint" \| "minimal" }` |
| `GET` | `/api/sessions/:sessionId` | 세션 현황 + 현재 행동 카드 + 에이전트 기록 |
| `GET` | `/api/sessions/:sessionId/events` | 에이전트 진행 상황 SSE 스트림 (`EventSource`) |
| `POST` | `/api/sessions/:sessionId/decisions` | 반응 전달 → 다음 카드. body: `{ decision: "done" \| "later" \| "skip" }` |

```bash
curl http://localhost:3000/api/health

SID=$(curl -s -X POST http://localhost:3000/api/sessions \
  -H 'Content-Type: application/json' \
  -d '{"dump":"보고서 오늘까지\n메일 답장\n장보기\n운동","mode":"sprint"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["data"]["sessionId"])')

curl -N "http://localhost:3000/api/sessions/$SID/events"

curl -X POST "http://localhost:3000/api/sessions/$SID/decisions" \
  -H 'Content-Type: application/json' -d '{"decision":"done"}'
```

### 모드

| 모드 | 동작 |
| --- | --- |
| `sprint` (과속) | 끝나는 즉시 다음 행동 제시. 짧은 행동을 우선해 완료 개수를 늘림 |
| `minimal` (최소) | 오늘 작업 1개로 좁히고, 착수 장벽이 가장 낮은 행동만 제시 |

`하기싫음`을 누르면 Coach가 30초짜리로 강등하고, 3회 연속 거부하면 오늘은 접자고 제안합니다.

## 빌드 / 프로덕션 실행

```bash
npm run build   # 프론트엔드 빌드 → client/dist
npm start       # 백엔드 프로덕션 실행
```

## 프로젝트 구조

```
client/   React + Vite 프론트엔드 (할 일 고르기 → 진행 스트리밍 → 행동 카드)
server/   Express 백엔드 (routes / controllers / services / agents)
```

자세한 구조와 코드 컨벤션은 [AGENTS.md](./AGENTS.md)를 참고하세요.

## 배포

배포는 **Azure만** 사용합니다. (타 클라우드/PaaS 사용 금지 — 해커톤 필수 제약)

| 대상 | 서비스 |
| --- | --- |
| 프론트엔드 | Azure Static Web Apps |
| 백엔드 | Azure App Service (Linux, `NODE:20-lts`) |
| DB (필요 시) | Azure Database for PostgreSQL / Azure Cosmos DB |

<!-- TODO: 실제 배포 절차와 리소스 정보를 확정 후 추가해주세요. -->
