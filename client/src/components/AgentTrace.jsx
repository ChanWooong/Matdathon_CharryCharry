import { useEffect, useState } from 'react';

const MARKERS = {
  running: '·',
  done: '✓',
  retry: '↺',
};

function markerFor(event) {
  if (event.type === 'tool') return '⌁';
  return MARKERS[event.state] ?? '·';
}

// Planner가 Copilot을 호출하는 동안 최대 1분간 새 이벤트가 없어서,
// 멈춘 것처럼 보이지 않도록 경과 시간을 직접 센다.
function ElapsedSeconds() {
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => setSeconds((value) => value + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  if (seconds < 3) return null;
  return <span className="elapsed"> {seconds}초</span>;
}

export default function AgentTrace({ events }) {
  const lastIndex = events.length - 1;

  return (
    <section className="panel" aria-live="polite" aria-busy="true">
      <p className="eyebrow">AGENT BOARD</p>
      <h2>정리하는 중</h2>
      <ul className="trace">
        {events.map((event, index) => {
          const isWaiting = index === lastIndex && event.state === 'running';

          return (
            <li key={index} className={`${event.state ?? event.type}${isWaiting ? ' waiting' : ''}`}>
              <span className="marker">{markerFor(event)}</span>
              <div>
                <p>
                  {event.agent && <strong>{event.agent}</strong>}
                  {event.agent && ' '}
                  {event.message}
                  {isWaiting && <ElapsedSeconds key={index} />}
                </p>
                {event.detail && (
                  <ul className="detail">
                    {event.detail.map((line, i) => (
                      <li key={i}>{line}</li>
                    ))}
                  </ul>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
