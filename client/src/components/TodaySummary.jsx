function formatMinutes(minutes) {
  if (!minutes) return '0분';
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (!hours) return `${rest}분`;
  return rest ? `${hours}시간 ${rest}분` : `${hours}시간`;
}

export default function TodaySummary({ progress }) {
  if (!progress) return null;

  const { done, total, totalMinutes = 0, doneMinutes = 0, remainingMinutes = 0 } = progress;
  const ratio = totalMinutes ? Math.round((doneMinutes / totalMinutes) * 100) : 0;

  return (
    <section className="summary">
      <div className="summary-row">
        <span>
          오늘 남은 일 <strong>{formatMinutes(remainingMinutes)}</strong>
        </span>
        <span className="summary-sub">
          {done}/{total}개 · 전체 {formatMinutes(totalMinutes)}
        </span>
      </div>
      <div
        className="summary-bar"
        role="progressbar"
        aria-valuenow={ratio}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`오늘 할 일 ${ratio}% 진행`}
      >
        <div className="summary-fill" style={{ width: `${ratio}%` }} />
      </div>
    </section>
  );
}
