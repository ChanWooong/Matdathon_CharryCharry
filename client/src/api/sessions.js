const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '';

async function request(path, options) {
  const res = await fetch(`${BASE_URL}/api${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  const body = await res.json();

  if (!res.ok || body.success === false) {
    throw new Error(body.message ?? `API 요청 실패 (${res.status})`);
  }
  return body.data;
}

export function createSession({ dump, mode }) {
  return request('/sessions', {
    method: 'POST',
    body: JSON.stringify({ dump, mode }),
  });
}

export function submitDecision({ sessionId, decision }) {
  return request(`/sessions/${sessionId}/decisions`, {
    method: 'POST',
    body: JSON.stringify({ decision }),
  });
}

// 에이전트 진행 상황 SSE 구독. 정리 함수를 돌려준다.
export function streamSession({ sessionId, onEvent, onError }) {
  const source = new EventSource(`${BASE_URL}/api/sessions/${sessionId}/events`);

  source.onmessage = (event) => {
    const parsed = JSON.parse(event.data);
    if (parsed.type === 'end') {
      source.close();
      return;
    }
    onEvent(parsed);
  };

  source.onerror = () => {
    source.close();
    onError?.(new Error('에이전트 연결이 끊겼습니다.'));
  };

  return () => source.close();
}
