""""하기싫음"을 받으면 30초짜리 최소 행동으로 강등하는 Coach 에이전트."""

import re
from typing import Any, Callable

from ..services.session_store import create_id

# 3번 연속 거부하면 오늘은 접자고 제안한다.
GIVE_UP_THRESHOLD = 3

DEMOTIONS: list[tuple[re.Pattern[str], Callable[[dict[str, Any]], str]]] = [
    (re.compile(r'(쓰기|적기|작성)'), lambda a: f"{a['taskTitle']} 파일 열고 제목만 적기"),
    (re.compile(r'(읽기|공부|학습)'), lambda a: '첫 문단만 읽기'),
    (re.compile(r'(전화|연락|보내기)'), lambda a: '연락처만 찾아두기'),
    (re.compile(r'(운동|걷기|채우기|스트레칭)'), lambda a: '운동복만 꺼내놓기'),
    (re.compile(r'(치우기|청소|정리|설거지)'), lambda a: '눈앞의 물건 1개만 제자리에 놓기'),
    (re.compile(r'(담기|결제|주문|구매)'), lambda a: '살 것 1개만 적기'),
    (re.compile(r'(수정|구현|코드|배포|고치기)'), lambda a: '파일만 열어두기'),
]


def _demote_title(action: dict[str, Any]) -> str:
    # 이미 한 번 강등된 행동이면 더 낮출 곳이 없으므로 준비 동작만 남긴다.
    if action.get('demotedFrom'):
        return f"{action['taskTitle']} 화면만 켜두기"

    for pattern, make_title in DEMOTIONS:
        if pattern.search(action['title']):
            return make_title(action)
    return f"{action['taskTitle']} 관련 물건 1개만 꺼내두기"


def run_coach(session: dict[str, Any], action: dict[str, Any]) -> dict[str, Any]:
    if session['skipStreak'] >= GIVE_UP_THRESHOLD:
        return {
            'action': None,
            'giveUp': True,
            'message': '오늘은 여기까지 해도 괜찮습니다. 내일 다시 시작하죠.',
            'summary': f"{session['skipStreak']}회 거부 → 오늘 포기 제안",
        }

    demoted = {
        'id': create_id('act'),
        'taskId': action['taskId'],
        'taskTitle': action['taskTitle'],
        'title': _demote_title(action),
        'order': action['order'] - 0.5,
        'status': 'pending',
        'minutes': 1,
        'energy': 'low',
        'urgency': action['urgency'],
        'demotedFrom': action['title'],
    }

    return {
        'action': demoted,
        'giveUp': False,
        'summary': f"\"{action['title']}\" → 30초짜리로 강등",
    }
