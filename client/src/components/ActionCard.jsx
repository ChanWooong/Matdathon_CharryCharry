const ENERGY_LABEL = {
  low: '가볍게',
  medium: '보통',
  high: '집중 필요',
};

export default function ActionCard({ card, progress, onDecision, busy }) {
  return (
    <section className="panel action">
      <p className="from">{card.taskTitle}</p>
      <h2 className="action-title">{card.title}</h2>

      <p className="meta">
        {card.minutes}분 · {ENERGY_LABEL[card.energy] ?? card.energy}
        {progress && ` · 오늘 ${progress.done}/${progress.total}`}
      </p>

      {card.demotedFrom && <p className="note">"{card.demotedFrom}"에서 낮췄습니다</p>}

      <p className="reason">{card.reason}</p>

      <div className="decisions">
        <button type="button" className="primary" onClick={() => onDecision('done')} disabled={busy}>
          했음
        </button>
        <button type="button" onClick={() => onDecision('later')} disabled={busy}>
          다음에
        </button>
        <button type="button" onClick={() => onDecision('skip')} disabled={busy}>
          하기싫음
        </button>
      </div>

      <p className="ai-notice">AI가 고른 제안입니다. 결정은 본인이 합니다.</p>
    </section>
  );
}
