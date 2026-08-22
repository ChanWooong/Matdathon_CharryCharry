# Matdathon_CharryCharry

**아맞다 해야해** — "오늘 뭐 하지?"를 없애는 Next Action 에이전트.
할 일을 관리하지 않습니다. **결정과 착수를 대신합니다.**

Pinterest에서 영감을 받은 반응형 카드 보드 UI의 React(Vite) 프론트엔드 + Python/FastAPI 백엔드.
에이전트 오케스트레이션은 **Microsoft Agent Framework**, 문장 생성은 **GitHub Copilot SDK**를 사용합니다.
배포는 **.NET Aspire + azd → Azure Container Apps**.

**🌐 배포된 데모: https://api.yellowisland-2590cef7.koreacentral.azurecontainerapps.io/**

> 🤖 AI 코딩 에이전트를 사용한다면 **[AGENTS.md](./AGENTS.md)를 먼저 읽어주세요.**
> 프로젝트 규칙과 **필수 제약 조건(GitHub Copilot 전용 / Azure 전용)** 이 정리되어 있습니다.

밀린 일을 카드에서 골라 담으면 에이전트 6개(Capture / Planner / Estimator / Critic / Picker / Coach)가
분해·추정·검증·선정을 거쳐 **다음 물리적 행동 1개**만 남깁니다.
작업 묶음은 최대 3개의 독립 Copilot Planner가 병렬로 분해하므로 "유튜브 보기" 같은 임의의 입력도 맥락에 맞게 처리하고,
쪼갤 필요가 없는 일은 억지로 나누지 않습니다.
**오늘의 시퀀스는 처음 한 번(30~50초)에 전부 만들어지고**, 이후 카드 전환은 즉시 넘어갑니다.
상세 기획은 [PROJECT_PLAN.md](./PROJECT_PLAN.md), 기술 설계는 [TRD.md](./TRD.md) 참고.

## 요구 사항

- **Node.js 20 LTS** (프론트엔드 빌드용) — `.nvmrc` 제공
- **Python 3.12 이상** (FastAPI 백엔드 및 Azure Container Apps 컨테이너)
- **npm** (yarn / pnpm 사용 금지) / **pip + venv** (백엔드)

```bash
nvm use          # .nvmrc 의 Node 20 사용
python3 --version  # 3.12 이상인지 확인
```

## 설치

```bash
git clone https://github.com/ChanWooong/Matdathon_CharryCharry.git
cd Matdathon_CharryCharry

# 루트 + client(npm) + server(venv + pip) 의존성 한 번에 설치
npm run install:all
```

`install:all` 은 `server/.venv` 가상환경을 만들고 `server/requirements.txt` 를 설치합니다.
백엔드만 다시 설치하려면 `npm run install:server`.

## 환경 변수

```bash
cp server/.env.example server/.env
cp client/.env.example client/.env
```

| 위치 | 키 | 설명 |
| --- | --- | --- |
| `server/.env` | `PORT` | 서버 포트 (기본 8000). Azure에서는 자동 주입되므로 설정하지 않음 |
| `server/.env` | `CORS_ORIGIN` | 허용 오리진 (기본 `http://localhost:5173`) |
| `client/.env` | `VITE_API_BASE_URL` | 백엔드 주소. 로컬은 비워두면 Vite proxy가 처리 |
| `server/.env` | `AGENT_MODE` | `copilot`(기본) 또는 `rules`. `copilot` 이면 Planner가 행동 분해와 이유 문장을 Copilot SDK로 생성 |
| `server/.env` | `COPILOT_TIMEOUT_SECONDS` | Copilot 호출 타임아웃 (기본 60초). 초과하면 규칙 기반 결과로 폴백 |

실제 `.env` 파일은 **커밋하지 않습니다.**

## 개발 서버 실행

```bash
npm run dev
```

- 프론트엔드: http://localhost:5173
- 백엔드: http://localhost:8000 (FastAPI 문서: http://localhost:8000/docs)

`npm run dev` 하나로 둘 다 실행됩니다. 개별 실행은 `npm run dev:client` / `npm run dev:server`.

브라우저에서 http://localhost:5173 을 열면 추천 할 일을 핀처럼 고르는 카드 보드가 뜹니다.
보드에서 할 일을 담고 모드를 고른 뒤 **다음에 할 것 하나만 받기**를 누르면
에이전트 진행 과정이 스트리밍되고 행동 카드 1개가 나옵니다.

> **평가·데모 안내:** 첫 실행에서는 Copilot이 오늘의 전체 행동 시퀀스를 생성하므로
> 보통 30~50초가 걸립니다. 화면의 에이전트 단계와 경과 시간이 계속 갱신되며,
> 생성 이후 `했음`·`다음에`·`하기싫음`에 따른 카드 전환은 즉시 처리됩니다.

SSE 연결이 잠시 끊겨도 백엔드 분석은 계속되며 브라우저가 자동 재연결해 누적 진행 상황과
완성된 카드를 복구합니다.

## 자동화 테스트

```bash
npm test
```

외부 LLM 호출 없이 규칙 폴백 모드에서 전체 파이프라인, 15분 행동 계약,
완료·미룸·거절, 3회 거절 종료 제안, SSE 소비자 없는 백그라운드 완료와
Agent Framework 네이티브 fan-out/fan-in을 검증합니다. 같은 검증은 모든 PR과
`main` push에서 GitHub Actions로 자동 실행됩니다.

## API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `GET` | `/api/health` | 서버 상태 확인 → `{ "status": "ok", "timestamp": "..." }` |
| `POST` | `/api/sessions` | 덤프 제출 → `{ sessionId, mode }`. body: `{ dump, mode: "sprint" \| "minimal" }` |
| `GET` | `/api/sessions/:sessionId` | 세션 현황 + 현재 행동 카드 + 에이전트 기록 |
| `GET` | `/api/sessions/:sessionId/events` | 에이전트 진행 상황 SSE 스트림 (`EventSource`) |
| `POST` | `/api/sessions/:sessionId/decisions` | 반응 전달 → 다음 카드. body: `{ decision: "done" \| "later" \| "skip" }` |
| `GET` | `/api/sessions/carryover/pending` | 지난 세션에서 미룬 작업 목록 |

### "다음에"의 동작

`later`를 누르면 그 작업은 **오늘 목록에서 통째로 빠지고** 다음 세션으로 이월됩니다.
같은 세션 안에서 다시 돌아오지 않으므로 카드가 루프를 돌지 않고,
다음에 할 일 고르기 화면을 열면 자동으로 목록에 담겨 있습니다.
(해커톤 단계라 이월 기록은 서버 메모리에 보관되며 서버를 재시작하면 사라집니다.)

```bash
curl http://localhost:8000/api/health

SID=$(curl -s -X POST http://localhost:8000/api/sessions \
  -H 'Content-Type: application/json' \
  -d '{"dump":"보고서 오늘까지\n메일 답장\n장보기\n운동","mode":"sprint"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["data"]["sessionId"])')

curl -N "http://localhost:8000/api/sessions/$SID/events"

curl -X POST "http://localhost:8000/api/sessions/$SID/decisions" \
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
npm start       # 백엔드 프로덕션 실행 (uvicorn, $PORT || 8000)
```

## 테스트

```bash
cd server
pip install -r requirements-dev.txt   # 최초 1회
pytest -q
```

Critic의 15분 상한, 입력 검증, 프롬프트 인젝션 방어에 대한 회귀 테스트가 들어 있습니다.
`.github/workflows/ci.yml`이 PR마다 서버 테스트와 클라이언트 빌드를 돌립니다.

## 프로젝트 구조

```
client/         React + Vite 프론트엔드 (할 일 고르기 → 진행 스트리밍 → 행동 카드)
server/         FastAPI 백엔드 (app/routers · services · agents · copilot)
aspire/AppHost/ .NET Aspire AppHost (배포 리소스 그래프)
azure.yaml      azd 설정
```

자세한 구조와 코드 컨벤션은 [AGENTS.md](./AGENTS.md)를 참고하세요.

## 배포

**Azure Container Apps에 배포되어 있습니다.**
🌐 https://api.yellowisland-2590cef7.koreacentral.azurecontainerapps.io/

배포는 **Azure만** 사용합니다. (타 클라우드/PaaS 사용 금지 — 해커톤 필수 제약)

**.NET Aspire** AppHost가 리소스 그래프를 정의하고 **azd**가 Azure Container Apps로 배포합니다.
FastAPI 컨테이너 하나가 API(`/api/*`)와 빌드된 React 정적 파일을 함께 서빙합니다.

| 항목 | 값 |
| --- | --- |
| 오케스트레이션 | .NET Aspire 13.5.2 (`aspire/AppHost`) |
| 배포 대상 | Azure Container Apps (`api`) |
| 리소스 그룹 / 리전 | `rg-charrycharry` / Korea Central |

필요한 도구: `.NET SDK 10`, `azd`, `az`, Docker Desktop(실행 중).

```bash
azd auth login && az login          # 최초 1회

# Copilot SDK 토큰 주입 (없으면 LLM이 규칙 기반으로 폴백됩니다)
# github-token 은 Aspire secret parameter 다. azd 가 처음 배포 때 값을 물어보고
# .azure/<env>/config.json 의 infra.parameters.github_token 에 저장한다.
# (비대화식으로 넣으려면 이 파일에 직접 기록한다. 저장소에는 커밋되지 않는다.)

azd up                              # 프로비저닝 + 배포
azd deploy                          # 코드만 바뀌었을 때
```

로컬에서 Aspire 대시보드로 띄우려면 `dotnet run --project aspire/AppHost`.
