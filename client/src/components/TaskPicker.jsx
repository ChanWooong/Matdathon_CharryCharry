import { useEffect, useState } from 'react';
import { fetchCarryover } from '../api/sessions.js';

// 처음 온 사람이 빈 화면 앞에서 막히지 않도록 자주 나오는 일을 미리 깔아둔다.
const SUGGESTIONS = [
  '보고서 쓰기',
  '메일 답장',
  '장보기',
  '운동',
  '방 청소',
  '설거지',
  '빨래',
  '공부',
  '전화하기',
  '예약하기',
  '코드 수정',
  '자료 정리',
];

export default function TaskPicker({ onSubmit, disabled }) {
  const [tasks, setTasks] = useState([]);
  const [draft, setDraft] = useState('');
  const [mode, setMode] = useState('sprint');
  const [carryover, setCarryover] = useState([]);

  // 지난번에 '다음에'로 넘긴 일은 다시 고를 필요 없이 미리 담아둔다.
  useEffect(() => {
    let cancelled = false;

    fetchCarryover()
      .then((data) => {
        if (cancelled) return;
        const pending = data.tasks ?? [];
        setCarryover(pending);
        setTasks((prev) => {
          const merged = [...prev];
          pending.forEach((item) => {
            if (!merged.includes(item.title)) merged.push(item.title);
          });
          return merged;
        });
      })
      .catch(() => {});

    return () => {
      cancelled = true;
    };
  }, []);

  function addTask(title) {
    const trimmed = title.trim();
    if (trimmed.length === 0 || tasks.includes(trimmed)) return;
    setTasks((prev) => [...prev, trimmed]);
  }

  function removeTask(title) {
    setTasks((prev) => prev.filter((task) => task !== title));
  }

  function handleAdd(event) {
    event.preventDefault();
    addTask(draft);
    setDraft('');
  }

  function handleSubmit() {
    if (tasks.length === 0) return;
    onSubmit({ dump: tasks.join('\n'), mode });
  }

  const remaining = SUGGESTIONS.filter((item) => !tasks.includes(item));
  const carriedTitles = new Set(carryover.map((item) => item.title));

  return (
    <div className="picker">
      <section className="panel suggestion-panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">QUICK PINS</p>
            <h2>뭐가 밀려 있나요?</h2>
          </div>
          <span>{remaining.length}개 추천</span>
        </div>
        <p className="hint">눌러서 담으세요. 순서는 상관없습니다.</p>

        {carryover.length > 0 && (
          <p className="carryover-note">
            지난번에 미룬 {carryover.length}개를 미리 담아뒀습니다.
          </p>
        )}

        <div className="suggestion-board">
          {remaining.map((item, index) => (
            <button
              key={item}
              type="button"
              className="chip"
              onClick={() => addTask(item)}
              disabled={disabled}
            >
              <span className="chip-number">{String(index + 1).padStart(2, '0')}</span>
              <strong>{item}</strong>
              <span className="pin-action" aria-hidden="true">+</span>
            </button>
          ))}
        </div>

        <form className="add-row" onSubmit={handleAdd}>
          <span aria-hidden="true">⌕</span>
          <label className="sr-only" htmlFor="custom-task">직접 할 일 입력</label>
          <input
            id="custom-task"
            type="text"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="보드에 직접 할 일 추가하기"
            aria-label="할 일 직접 추가"
            maxLength={120}
            disabled={disabled}
          />
          <button type="submit" disabled={disabled || draft.trim().length === 0}>
            추가
          </button>
        </form>
      </section>

      <div className="picker-grid">
        {tasks.length > 0 && (
        <section className="panel selected-panel">
          <h2>담은 일 {tasks.length}개</h2>
          <ul className="task-list">
            {tasks.map((task) => (
              <li key={task}>
                <span>
                  {task}
                  {carriedTitles.has(task) && <em className="tag">지난번에 미룸</em>}
                </span>
                <button
                  type="button"
                  className="remove"
                  onClick={() => removeTask(task)}
                  aria-label={`${task} 빼기`}
                  disabled={disabled}
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        </section>
        )}

      <section className="panel mode-panel">
        <h2>지금 상태는요?</h2>
        <div className="modes">
          <button
            type="button"
            className={mode === 'sprint' ? 'mode selected' : 'mode'}
            aria-pressed={mode === 'sprint'}
            onClick={() => setMode('sprint')}
            aria-pressed={mode === 'sprint'}
            disabled={disabled}
          >
            <strong>달릴 수 있음</strong>
            <span>끝나면 바로 다음 걸 줍니다</span>
          </button>
          <button
            type="button"
            className={mode === 'minimal' ? 'mode selected' : 'mode'}
            aria-pressed={mode === 'minimal'}
            onClick={() => setMode('minimal')}
            aria-pressed={mode === 'minimal'}
            disabled={disabled}
          >
            <strong>다 귀찮음</strong>
            <span>오늘 딱 하나만 줍니다</span>
          </button>
        </div>
      </section>
      </div>

      <button
        type="button"
        className="primary wide"
        onClick={handleSubmit}
        disabled={disabled || tasks.length === 0}
      >
        {tasks.length === 0 ? '할 일을 담아주세요' : '다음에 할 것 하나만 받기'}
      </button>
    </div>
  );
}
