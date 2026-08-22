const MARKERS = {
  running: '·',
  done: '✓',
  retry: '↺',
};

function markerFor(event) {
  if (event.type === 'tool') return '⌁';
  return MARKERS[event.state] ?? '·';
}

export default function AgentTrace({ events }) {
  return (
    <section className="panel">
      <h2>정리하는 중</h2>
      <ul className="trace">
        {events.map((event, index) => (
          <li key={index} className={event.state ?? event.type}>
            <span className="marker">{markerFor(event)}</span>
            <div>
              <p>
                {event.agent && <strong>{event.agent}</strong>}
                {event.agent && ' '}
                {event.message}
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
        ))}
      </ul>
    </section>
  );
}
