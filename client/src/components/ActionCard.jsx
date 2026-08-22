const ENERGY_LABEL = {
  low: '가볍게',
  medium: '보통',
  high: '집중 필요',
};

export default function ActionCard({ card, progress, onDecision, busy }) {
  return (
    <section className="card action-card">
      <p className="eyebrow">{card.taskTitle}</p>
      <h2 className="action-title">{card.title}</h2>

      <p className="meta">
        <span>{card.minutes}분</span>
        <span>{ENERGY_LABEL[card.energy] ?? card.energy}</span>
        {progress && (
          <span>
            오늘 {progress.done}/{progress.total} 완료
          </span>
        )}
      </p>

      {card.demotedFrom && (
        <p className="demoted">Coach가 "{card.demotedFrom}"에서 낮췄습니다</p>
      )}

      <p className="reason">🎯 {card.reason}</p>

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

      <p className="ai-notice">AI가 생성한 제안입니다. 선택은 항상 사용자가 합니다.</p>
    </section>
  );
}
