# Matdathon_CharryCharry

해커톤 프로젝트. React(Vite) 프론트엔드 + Node.js/Express 백엔드.

> 🤖 AI 코딩 에이전트를 사용한다면 **[AGENTS.md](./AGENTS.md)를 먼저 읽어주세요.**
> 프로젝트 규칙과 **필수 제약 조건(GitHub Copilot 전용 / Azure 전용)** 이 정리되어 있습니다.

<!-- TODO: 서비스 이름과 한 줄 설명을 채워주세요. -->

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

브라우저에서 http://localhost:5173 을 열면 백엔드 `/api/health` 응답이 화면에 표시됩니다.
✅ 표시가 뜨면 프론트–백엔드 연동이 정상입니다.

## 빌드 / 프로덕션 실행

```bash
npm run build   # 프론트엔드 빌드 → client/dist
npm start       # 백엔드 프로덕션 실행
```

## API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `GET` | `/api/health` | 서버 상태 확인 → `{ "status": "ok", "timestamp": "..." }` |

```bash
curl http://localhost:3000/api/health
```

## 프로젝트 구조

```
client/   React + Vite 프론트엔드
server/   Express 백엔드 (routes / controllers / middlewares)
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
