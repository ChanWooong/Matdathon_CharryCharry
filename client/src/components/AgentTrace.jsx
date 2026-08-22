const STATE_ICONS = {
  running: '⏳',
  done: '✅',
  retry: '🔁',
};

function iconFor(event) {
  if (event.type === 'tool') return '🔧';
  if (event.type === 'card') return '🎯';
  if (event.type === 'complete') return '🏁';
  if (event.type === 'error') return '❌';
  return STATE_ICONS[event.state] ?? '•';
}

export default function AgentTrace({ events }) {
  if (events.length === 0) return null;

  return (
    <section className="card trace">
      <h2>에이전트 작업 중</h2>
      <ul>
        {events.map((event, index) => (
          <li key={index} className={`trace-item ${event.state ?? event.type}`}>
            <span className="trace-icon">{iconFor(event)}</span>
            <div>
              <p className="trace-line">
                {event.agent && <strong>{event.agent}</strong>}
                {event.agent && ' — '}
                {event.message}
              </p>
              {event.detail && (
                <ul className="trace-detail">
                  {event.detail.map((line, i) => (
                    <li key={i}>{line}</li>
                  ))}
                </ul>
              )}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
