// 행동 문구에서 소요 시간과 에너지를 추정한다. Planner와 병렬로 실행된다.
const MINUTE_RULES = [
  { pattern: /(꺼내놓기|열기|찾아두기|정하기|버튼|누르기)/, minutes: 1 },
  { pattern: /(한\s*줄|첫\s*줄|제목)/, minutes: 2 },
  { pattern: /(3줄|세\s*줄|담기|보내기|버리기)/, minutes: 5 },
  { pattern: /(\d+)\s*분/, minutes: null },
  { pattern: /(초안|본론|작성|마무리|요약)/, minutes: 25 },
  { pattern: /(끝내기|완료|처리|진행)/, minutes: 60 },
];

const HIGH_ENERGY = /(초안|본론|작성|구현|수정|운동|채우기|공부|읽기)/;
const LOW_ENERGY = /(적기|열기|꺼내놓기|정하기|찾아두기|누르기|버리기|담기)/;

function estimateMinutes(title) {
  for (const rule of MINUTE_RULES) {
    const match = title.match(rule.pattern);
    if (!match) continue;
    if (rule.minutes === null) return Number(match[1]);
    return rule.minutes;
  }
  return 15;
}

function estimateEnergy(title, minutes) {
  if (LOW_ENERGY.test(title) && minutes <= 5) return 'low';
  if (HIGH_ENERGY.test(title) || minutes >= 25) return 'high';
  return 'medium';
}

export function runEstimator({ actions }) {
  const estimates = actions.map((action) => {
    const minutes = estimateMinutes(action.title);
    return {
      actionId: action.id,
      minutes,
      energy: estimateEnergy(action.title, minutes),
    };
  });

  const totalMinutes = estimates.reduce((sum, e) => sum + e.minutes, 0);

  return {
    estimates,
    summary: `${estimates.length}개 행동 추정 (합계 ${totalMinutes}분)`,
  };
}
