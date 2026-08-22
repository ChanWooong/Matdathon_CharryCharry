import { useState } from 'react';

const PLACEHOLDER = `머릿속을 그대로 쏟아내세요. 정리하지 않아도 됩니다.

보고서 오늘까지
메일 답장
장보기
운동`;

export default function DumpForm({ onSubmit, disabled }) {
  const [dump, setDump] = useState('');
  const [mode, setMode] = useState('sprint');

  function handleSubmit(event) {
    event.preventDefault();
    if (dump.trim().length === 0) return;
    onSubmit({ dump, mode });
  }

  return (
    <form className="card dump-form" onSubmit={handleSubmit}>
      <h2>머릿속을 비우세요</h2>

      <textarea
        className="dump-input"
        value={dump}
        onChange={(event) => setDump(event.target.value)}
        placeholder={PLACEHOLDER}
        rows={10}
        disabled={disabled}
      />

      <div className="mode-picker">
        <button
          type="button"
          className={mode === 'sprint' ? 'mode active' : 'mode'}
          onClick={() => setMode('sprint')}
        >
          과속 모드
          <span>끝나면 바로 다음 행동</span>
        </button>
        <button
          type="button"
          className={mode === 'minimal' ? 'mode active' : 'mode'}
          onClick={() => setMode('minimal')}
        >
          최소 모드
          <span>오늘 딱 하나만</span>
        </button>
      </div>

      <button type="submit" className="primary" disabled={disabled || dump.trim().length === 0}>
        다음 행동 받기
      </button>
    </form>
  );
}
