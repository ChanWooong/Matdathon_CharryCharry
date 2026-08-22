const ENERGY_LABEL = {
  low: '가볍게',
  medium: '보통',
  high: '집중 필요',
};

export default function ActionCard({ card, progress, onDecision, busy }) {
  return (
    <section className="panel action">
      <div className="action-labels">
        <div className="action-pin" aria-hidden="true">NEXT</div>
        <span className="source-badge">
          {card.source === 'copilot' ? 'Copilot 생성' : card.source === 'mixed' ? 'Copilot + 폴백' : '규칙 기반'}
        </span>
      </div>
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
        <button type="button" className="later" onClick={() => onDecision('later')} disabled={busy}>
          다음에
        </button>
        <button type="button" className="skip" onClick={() => onDecision('skip')} disabled={busy}>
          하기싫음
        </button>
      </div>

      <p className="hint">"다음에"를 누르면 오늘 목록에서 빼고 다음번에 미리 담아둡니다.</p>

      <p className="ai-notice">
        {card.source === 'copilot' ? 'AI가 생성한 행동을 규칙으로 검증했습니다.' : card.source === 'mixed' ? '일부 AI 결과를 안전한 규칙으로 보완했습니다.' : 'AI 연결 실패에 대비한 규칙 기반 제안입니다.'}
        {' '}결정은 본인이 합니다.
      </p>
    </section>
  );
}
