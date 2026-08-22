// Picker 에이전트가 호출하는 도구들.
// 모델이 시각이나 이력을 추측하지 않고 실제 값을 조회하도록 분리했다.

// 하루의 활동 종료 시각. 이 시각을 넘기면 남은 시간을 0으로 본다.
const DAY_END_HOUR = 23;

export function getTimeContext(now = new Date()) {
  const hour = now.getHours();
  const remainingMinutesToday = Math.max(
    0,
    (DAY_END_HOUR - hour) * 60 - now.getMinutes()
  );

  let timeOfDay = '밤';
  if (hour < 6) timeOfDay = '새벽';
  else if (hour < 12) timeOfDay = '오전';
  else if (hour < 18) timeOfDay = '오후';
  else if (hour < 22) timeOfDay = '저녁';

  // 늦은 시각일수록 무거운 일을 감당하기 어렵다고 본다.
  let energyBudget = 'high';
  if (hour < 6 || hour >= 22) energyBudget = 'low';
  else if (hour >= 18) energyBudget = 'medium';

  return {
    now: now.toISOString(),
    hour,
    timeOfDay,
    remainingMinutesToday,
    energyBudget,
  };
}

export function getTaskHistory(session) {
  const doneCount = session.history.filter((h) => h.decision === 'done').length;
  const laterActionIds = session.history
    .filter((h) => h.decision === 'later')
    .map((h) => h.actionId);
  const skippedActionIds = session.history
    .filter((h) => h.decision === 'skip')
    .map((h) => h.actionId);

  return {
    doneCount,
    laterActionIds,
    skippedActionIds,
    skipStreak: session.skipStreak,
    totalDecisions: session.history.length,
  };
}

export function recordDecision(session, { actionId, decision }) {
  const entry = { actionId, decision, at: new Date().toISOString() };
  session.history.push(entry);
  return entry;
}
