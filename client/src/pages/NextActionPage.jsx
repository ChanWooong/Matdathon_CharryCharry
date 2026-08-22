import { useCallback, useEffect, useRef, useState } from 'react';
import DumpForm from '../components/DumpForm.jsx';
import AgentTrace from '../components/AgentTrace.jsx';
import ActionCard from '../components/ActionCard.jsx';
import { createSession, streamSession, submitDecision } from '../api/sessions.js';

export default function NextActionPage() {
  const [phase, setPhase] = useState('dump');
  const [sessionId, setSessionId] = useState(null);
  const [events, setEvents] = useState([]);
  const [card, setCard] = useState(null);
  const [progress, setProgress] = useState(null);
  const [finishMessage, setFinishMessage] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const closeStreamRef = useRef(null);

  useEffect(() => () => closeStreamRef.current?.(), []);

  const handleEvent = useCallback((event) => {
    if (event.type === 'card') {
      setCard(event.card);
      setProgress(event.progress);
      setPhase('card');
      return;
    }
    if (event.type === 'complete') {
      setFinishMessage(event.message);
      setPhase('finished');
      return;
    }
    if (event.type === 'error') {
      setError(event.message);
      setPhase('dump');
      return;
    }
    setEvents((prev) => [...prev, event]);
  }, []);

  async function handleSubmit({ dump, mode }) {
    setError(null);
    setEvents([]);
    setCard(null);
    setFinishMessage(null);
    setPhase('processing');

    try {
      const session = await createSession({ dump, mode });
      setSessionId(session.sessionId);
      closeStreamRef.current = streamSession({
        sessionId: session.sessionId,
        onEvent: handleEvent,
        onError: (err) => setError(err.message),
      });
    } catch (err) {
      setError(err.message);
      setPhase('dump');
    }
  }

  async function handleDecision(decision) {
    setBusy(true);
    try {
      const result = await submitDecision({ sessionId, decision });
      setProgress(result.progress);

      if (result.card) {
        setCard(result.card);
      } else {
        setFinishMessage(result.message ?? '오늘 할 행동을 모두 비웠습니다.');
        setPhase('finished');
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function handleReset() {
    closeStreamRef.current?.();
    setPhase('dump');
    setSessionId(null);
    setEvents([]);
    setCard(null);
    setProgress(null);
    setFinishMessage(null);
    setError(null);
  }

  return (
    <main className="app">
      <h1>지금 이거만</h1>
      <p className="subtitle">할 일을 관리하지 않습니다. 결정과 착수를 대신합니다.</p>

      {error && <p className="status error">❌ {error}</p>}

      {phase === 'dump' && <DumpForm onSubmit={handleSubmit} disabled={busy} />}

      {phase === 'processing' && <AgentTrace events={events} />}

      {phase === 'card' && card && (
        <>
          <ActionCard
            card={card}
            progress={progress}
            onDecision={handleDecision}
            busy={busy}
          />
          <button type="button" className="link" onClick={handleReset}>
            처음부터 다시 던지기
          </button>
        </>
      )}

      {phase === 'finished' && (
        <section className="card finished">
          <h2>🏁 {finishMessage}</h2>
          {progress && (
            <p className="meta">
              <span>
                오늘 {progress.done}개 완료
              </span>
            </p>
          )}
          <button type="button" className="primary" onClick={handleReset}>
            다시 던지기
          </button>
        </section>
      )}
    </main>
  );
}
