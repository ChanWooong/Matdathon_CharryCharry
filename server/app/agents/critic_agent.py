"""추상적인 행동을 반려하는 Critic 에이전트."""

import re
from typing import Any

# "무엇을 하는지"가 아니라 "몸이 뭘 하는지"가 안 보이면 반려한다.
# `하기$` 전체를 잡으면 "재생 버튼 누르기 하기"처럼 정상적인 행동까지 걸리므로
# 실제로 머릿속에서만 일어나는 동사만 나열한다.
ABSTRACT_PATTERN = re.compile(
    r'(끝내기|완료하기|처리하기|진행하기|작성하기|준비하기|알아보기|생각하기|고민하기|'
    r'검토하기|정리하기|신경쓰기|챙기기)$'
)

# 물리적으로 바로 시작할 수 있는 동작 어미.
CONCRETE_PATTERN = re.compile(
    r'(적기|쓰기|열기|누르기|담기|보내기|걷기|읽기|버리기|꺼내놓기|찾아두기|정하기|채우기|'
    r'확인하기|치우기|마무리하기|고치기|해보기)$'
)

# 15분을 넘는 행동은 한 번에 착수하기 어렵다고 본다.
MAX_ACTION_MINUTES = 15


def run_critic(actions: list[dict[str, Any]], estimates: list[dict[str, Any]]) -> dict[str, Any]:
    minutes_by_action = {e['actionId']: e['minutes'] for e in estimates}
    rejections: list[dict[str, Any]] = []

    for action in actions:
        minutes = minutes_by_action.get(action['id'], 0)

        # 시간 상한은 표현과 무관하게 항상 먼저 본다.
        # 구체적인 어미를 먼저 통과시키면 "답장 3줄 쓰기 25분"이 그대로 나간다.
        if minutes > MAX_ACTION_MINUTES:
            rejections.append(
                {
                    'actionId': action['id'],
                    'taskId': action['taskId'],
                    'title': action['title'],
                    'reason': f'{minutes}분짜리 덩어리라 바로 착수하기 어렵습니다',
                }
            )
            continue

        # 시간 계약을 통과한 뒤 물리적으로 바로 시작할 수 있는지 확인한다.
        if CONCRETE_PATTERN.search(action['title']):
            continue

        if ABSTRACT_PATTERN.search(action['title']):
            rejections.append(
                {
                    'actionId': action['id'],
                    'taskId': action['taskId'],
                    'title': action['title'],
                    'reason': '무엇을 하는지는 있는데 몸이 뭘 하는지가 없습니다',
                }
            )

    approved = len(rejections) == 0
    rejected_task_ids = list(dict.fromkeys(r['taskId'] for r in rejections))

    return {
        'approved': approved,
        'rejections': rejections,
        'rejectedTaskIds': rejected_task_ids,
        'summary': (
            f'{len(actions)}개 행동 전부 승인'
            if approved
            else f'{len(rejections)}개 행동 반려 → 재분해 요청'
        ),
    }
