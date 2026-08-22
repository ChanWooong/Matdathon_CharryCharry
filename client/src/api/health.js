// 백엔드 API 기본 경로.
// 개발 중에는 Vite proxy가 /api 를 로컬 Express 서버로 넘긴다.
// 배포(Azure) 시에는 VITE_API_BASE_URL 로 App Service 주소를 주입한다.
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '';

async function request(path, options) {
  const res = await fetch(`${BASE_URL}/api${path}`, options);
  if (!res.ok) {
    throw new Error(`API 요청 실패 (${res.status})`);
  }
  return res.json();
}

export function fetchHealth() {
  return request('/health');
}
