"""행동의 소요 시간과 에너지를 추정하는 규칙 기반 Estimator."""

import re
from typing import Any

# 앞쪽 규칙이 우선한다. minutes가 None이면 문구에서 숫자를 뽑아 쓴다.
MINUTE_RULES: list[tuple[re.Pattern[str], int | None]] = [
    (re.compile(r'(꺼내놓기|열기|찾아두기|정하기|버튼|누르기)'), 1),
    (re.compile(r'(한\s*줄|첫\s*줄|제목)'), 2),
    (re.compile(r'(3줄|세\s*줄|담기|보내기|버리기)'), 5),
    (re.compile(r'(\d+)\s*분'), None),
    (re.compile(r'(초안|본론|작성|마무리|요약)'), 25),
    (re.compile(r'(끝내기|완료|처리|진행)'), 60),
]

HIGH_ENERGY = re.compile(r'(초안|본론|작성|구현|수정|운동|채우기|공부|읽기)')
LOW_ENERGY = re.compile(r'(적기|열기|꺼내놓기|정하기|찾아두기|누르기|버리기|담기)')
MAX_ACTION_MINUTES = 15


def _estimate_minutes(title: str) -> int:
    for pattern, minutes in MINUTE_RULES:
        match = pattern.search(title)
        if not match:
            continue
        if minutes is None:
            return min(int(match.group(1)), MAX_ACTION_MINUTES)
        return min(minutes, MAX_ACTION_MINUTES)
    return MAX_ACTION_MINUTES


def _estimate_energy(title: str, minutes: int) -> str:
    if LOW_ENERGY.search(title) and minutes <= 5:
        return 'low'
    if HIGH_ENERGY.search(title) or minutes >= 25:
        return 'high'
    return 'medium'


def run_estimator(actions: list[dict[str, Any]]) -> dict[str, Any]:
    estimates = []
    for action in actions:
        minutes = _estimate_minutes(action['title'])
        estimates.append(
            {
                'actionId': action['id'],
                'minutes': minutes,
                'energy': _estimate_energy(action['title'], minutes),
            }
        )

    total_minutes = sum(e['minutes'] for e in estimates)
    return {
        'estimates': estimates,
        'summary': f'{len(estimates)}개 행동 추정 (합계 {total_minutes}분)',
    }
