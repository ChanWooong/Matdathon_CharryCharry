import { useEffect, useState } from 'react';
import { fetchHealth } from './api/health.js';

export default function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch((err) => setError(err.message));
  }, []);

  return (
    <main className="app">
      <h1>Matdathon CharryCharry</h1>
      <p className="subtitle">React + Express 뼈대가 정상 동작 중입니다.</p>

      <section className="card">
        <h2>백엔드 연동 상태</h2>
        {error && <p className="status error">❌ 연결 실패: {error}</p>}
        {!error && !health && <p className="status">⏳ 확인 중...</p>}
        {health && (
          <>
            <p className="status ok">✅ 연결됨 (status: {health.status})</p>
            <pre>{JSON.stringify(health, null, 2)}</pre>
          </>
        )}
      </section>
    </main>
  );
}
