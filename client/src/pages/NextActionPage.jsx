import { useCallback, useEffect, useRef, useState } from 'react';
import TaskPicker from '../components/TaskPicker.jsx';
import AgentTrace from '../components/AgentTrace.jsx';
import ActionCard from '../components/ActionCard.jsx';
import TodaySummary from '../components/TodaySummary.jsx';
import { createSession, streamSession, submitDecision } from '../api/sessions.js';

export default function NextActionPage() {
  const [phase, setPhase] = useState('picking');
  const [sessionId, setSessionId] = useState(null);
  const [events, setEvents] = useState([]);
  const [card, setCard] = useState(null);
  const [progress, setProgress] = useState(null);
  const [finishMessage, setFinishMessage] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [carryover, setCarryover] = useState([]);
  const closeStreamRef = useRef(null);
  const lastSubmitRef = useRef(null);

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
      setPhase('picking');
      return;
    }
    setEvents((prev) => (
      event.at && prev.some((entry) => entry.at === event.at)
        ? prev
        : [...prev, event]
    ));
  }, []);

  async function handleSubmit({ dump, mode }) {
    lastSubmitRef.current = { dump, mode };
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
        // 연결이 끊기면 처리 화면에 머무르지 않고 다시 시도할 수 있게 돌려보낸다.
        onError: (err) => {
          setError(err.message);
          setPhase('picking');
        },
        onOpen: () => setError(null),
      });
    } catch (err) {
      setError(err.message);
      setPhase('picking');
    }
  }

  function handleRetry() {
    closeStreamRef.current?.();
    if (lastSubmitRef.current) handleSubmit(lastSubmitRef.current);
  }

  async function handleDecision(decision) {
    setBusy(true);
    try {
      const result = await submitDecision({ sessionId, decision });
      setProgress(result.progress);
      setCarryover(result.carryover ?? []);

      if (result.card) {
        setCard(result.card);
      } else {
        setFinishMessage(result.message ?? '오늘 할 일을 다 비웠습니다.');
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
    setPhase('picking');
    setSessionId(null);
    setEvents([]);
    setCard(null);
    setProgress(null);
    setFinishMessage(null);
    setCarryover([]);
    setError(null);
  }

  return (
    <main className="app">
      <header className="topbar">
        <div className="brand-mark" aria-hidden="true">✓</div>
        <div className="brand-copy">
          <h1>아맞다 해야해</h1>
          <p className="subtitle">할 일을 관리하지 않습니다. 다음 하나만 골라줍니다.</p>
        </div>
      </header>

      <div className="page-shell">
        {phase === 'picking' && (
          <section className="hero">
            <div className="hero-meta">
              <p className="eyebrow">YOUR NEXT MOVE</p>
              <span>ISSUE 01 / TODAY</span>
            </div>
            <h2>머릿속에 걸린 일을<br />전부 꺼내 놓으세요.</h2>
            <div className="hero-footer">
              <p>보드에 할 일을 모으면 AI 에이전트가 지금 시작할 단 하나를 골라드려요.</p>
              <span className="hero-stamp" aria-hidden="true">ONE<br />THING<br />NOW</span>
            </div>
          </section>
        )}

        {error && (
          <p className="error" role="alert" aria-live="assertive">
            {error}
            {lastSubmitRef.current && (
              <button type="button" className="retry" onClick={handleRetry}>
                다시 시도
              </button>
            )}
          </p>
        )}

        {(phase === 'card' || phase === 'finished') && <TodaySummary progress={progress} />}

        {phase === 'picking' && <TaskPicker onSubmit={handleSubmit} disabled={busy} />}

        {phase === 'processing' && <AgentTrace events={events} />}

        {phase === 'card' && card && (
          <>
            <ActionCard card={card} progress={progress} onDecision={handleDecision} busy={busy} />
            <button type="button" className="link" onClick={handleReset}>
              처음부터 다시
            </button>
          </>
        )}

        {phase === 'finished' && (
          <section className="panel finish-card">
            <span className="finish-icon" aria-hidden="true">✓</span>
            <h2>{finishMessage}</h2>
            {progress && <p className="meta">오늘 {progress.done}개 했습니다</p>}
            {carryover.length > 0 && (
              <p className="note">
                다음으로 넘긴 {carryover.length}개는 다시 시작할 때 미리 담아둘게요.
              </p>
            )}
            <button type="button" className="primary wide" onClick={handleReset}>
              다시 시작
            </button>
          </section>
        )}
      </div>
    </main>
  );
}
