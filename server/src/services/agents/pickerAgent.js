import { getTimeContext, getTaskHistory } from '../agentTools.js';

const ENERGY_RANK = { low: 1, medium: 2, high: 3 };

// 작업마다 순서가 있으므로, 각 작업에서 아직 안 끝난 첫 행동만 후보가 된다.
function eligibleActions(session) {
  const byTask = new Map();

  for (const action of session.actions) {
    if (action.status !== 'pending') continue;
    const current = byTask.get(action.taskId);
    if (!current || action.order < current.order) {
      byTask.set(action.taskId, action);
    }
  }

  return [...byTask.values()];
}

function scoreAction(action, { session, timeContext, history }) {
  const reasons = [];
  let score = 0;

  score += action.urgency * 10;
  if (action.urgency >= 3) reasons.push('오늘 마감이라 가장 급합니다');
  else if (action.urgency === 0) reasons.push('급하지 않지만 지금 처리 가능합니다');

  if (action.minutes <= timeContext.remainingMinutesToday) {
    score += 5;
  } else {
    score -= 20;
    reasons.push('남은 시간 안에 넣기 빠듯합니다');
  }

  if (session.mode === 'minimal') {
    // 최소 모드에서는 착수 장벽이 가장 낮은 것만 고른다.
    score += (4 - ENERGY_RANK[action.energy]) * 12;
    score -= action.minutes * 1.5;
    if (action.energy === 'low') reasons.push('지금 에너지로도 바로 시작할 수 있습니다');
  } else {
    // 과속 모드에서는 짧게 끊어 완료 개수를 늘린다.
    score -= action.minutes * 0.4;
    if (ENERGY_RANK[action.energy] > ENERGY_RANK[timeContext.energyBudget]) {
      score -= 8;
    }
    if (action.minutes <= 5) reasons.push(`${action.minutes}분이면 끝나서 흐름이 안 끊깁니다`);
  }

  if (history.laterActionIds.includes(action.id)) {
    score -= 8;
    reasons.push('아까 미뤘던 행동이라 뒤로 밀었습니다');
  }

  return { score, reasons };
}

// 도구로 사실을 조회한 뒤 딱 1개를 고르고, 왜 골랐는지를 남긴다.
export function runPicker({ session, now = new Date() }) {
  const timeContext = getTimeContext(now);
  const history = getTaskHistory(session);
  const toolCalls = [
    { name: 'get_time_context', result: timeContext },
    { name: 'get_task_history', result: history },
  ];

  const candidates = eligibleActions(session);

  if (candidates.length === 0) {
    return {
      action: null,
      toolCalls,
      summary: '남은 행동이 없습니다',
    };
  }

  let best = null;
  for (const action of candidates) {
    const scored = scoreAction(action, { session, timeContext, history });
    if (!best || scored.score > best.score) {
      best = { action, ...scored };
    }
  }

  const reason =
    best.reasons[0] ??
    `${timeContext.timeOfDay}에 ${best.action.minutes}분이면 감당할 수 있습니다`;

  return {
    action: best.action,
    reason,
    timeContext,
    toolCalls,
    candidateCount: candidates.length,
    summary: `후보 ${candidates.length}개 중 1개 선정`,
  };
}
