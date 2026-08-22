// "무엇을 하는지"가 아니라 "몸이 뭘 하는지"가 안 보이면 반려한다.
const ABSTRACT_PATTERN = /(끝내기|완료하기|처리하기|진행하기|준비하기|알아보기|생각하기|작성하기|하기)$/;

// 물리적으로 바로 시작할 수 있는 동작 어미.
const CONCRETE_PATTERN = /(적기|쓰기|열기|누르기|담기|보내기|걷기|읽기|버리기|꺼내놓기|찾아두기|정하기|채우기|확인하기|치우기|마무리하기|고치기|해보기)$/;

// 15분을 넘는 행동은 한 번에 착수하기 어렵다고 본다.
const MAX_ACTION_MINUTES = 15;

export function runCritic({ actions, estimates }) {
  const minutesByAction = new Map(estimates.map((e) => [e.actionId, e.minutes]));
  const rejections = [];

  for (const action of actions) {
    const minutes = minutesByAction.get(action.id) ?? 0;

    // 구체적인 동작 어미로 끝나면 통과. 추상 패턴보다 먼저 본다.
    if (CONCRETE_PATTERN.test(action.title)) continue;

    if (ABSTRACT_PATTERN.test(action.title)) {
      rejections.push({
        actionId: action.id,
        taskId: action.taskId,
        title: action.title,
        reason: '무엇을 하는지는 있는데 몸이 뭘 하는지가 없습니다',
      });
      continue;
    }

    if (minutes > MAX_ACTION_MINUTES) {
      rejections.push({
        actionId: action.id,
        taskId: action.taskId,
        title: action.title,
        reason: `${minutes}분짜리 덩어리라 바로 착수하기 어렵습니다`,
      });
    }
  }

  const approved = rejections.length === 0;
  const rejectedTaskIds = [...new Set(rejections.map((r) => r.taskId))];

  return {
    approved,
    rejections,
    rejectedTaskIds,
    summary: approved
      ? `${actions.length}개 행동 전부 승인`
      : `${rejections.length}개 행동 반려 → 재분해 요청`,
  };
}
