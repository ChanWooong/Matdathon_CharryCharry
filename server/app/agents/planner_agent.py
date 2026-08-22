"""작업을 물리적 행동으로 분해하는 Planner 에이전트."""

import re
from typing import Any, Callable

from ..services.session_store import create_id

# 작업 유형별 물리적 행동 분해 템플릿.
# coarse는 1차 계획(추상적일 수 있음), fine은 Critic 반려 후의 재계획이다.
PLAYBOOKS: list[dict[str, Any]] = [
    {
        'pattern': re.compile(r'(보고서|기획|문서|자료|글|원고|논문|발표)'),
        'coarse': lambda t: [f'{t} 작성하기'],
        'fine': lambda t: [
            '제목과 목적 한 줄 적기',
            '개요 3줄 쓰기',
            '본론 초안 쓰기',
            '읽어보고 마무리하기',
        ],
    },
    {
        'pattern': re.compile(r'(메일|답장|연락|전화|카톡|문자)'),
        'coarse': lambda t: [f'{t} 처리하기'],
        'fine': lambda t: ['받는 사람과 용건 한 줄 적기', '답장 3줄 쓰기', '보내기 누르기'],
    },
    {
        'pattern': re.compile(r'(장보기|장 보기|구매|쇼핑|주문|결제)'),
        'coarse': lambda t: [f'{t} 완료하기'],
        'fine': lambda t: ['살 것 3개 적기', '장바구니에 담기', '결제 버튼 누르기'],
    },
    {
        'pattern': re.compile(r'(운동|헬스|러닝|산책|요가|스트레칭)'),
        'coarse': lambda t: [f'{t} 하기'],
        'fine': lambda t: ['운동복 꺼내놓기', '10분 걷기', '20분 더 채우기'],
    },
    {
        'pattern': re.compile(r'(청소|정리|설거지|빨래|정돈)'),
        'coarse': lambda t: [f'{t} 하기'],
        'fine': lambda t: ['치울 곳 한 군데만 정하기', '5분 타이머 켜고 치우기', '쓰레기 버리기'],
    },
    {
        'pattern': re.compile(r'(공부|강의|책|읽기|학습|복습)'),
        'coarse': lambda t: [f'{t} 하기'],
        'fine': lambda t: ['자료 첫 페이지 열기', '10분 읽기', '요약 3줄 쓰기'],
    },
    {
        'pattern': re.compile(r'(코드|개발|버그|배포|리팩터|테스트|구현)'),
        'coarse': lambda t: [f'{t} 진행하기'],
        'fine': lambda t: ['재현 조건 한 줄 적기', '가장 작은 수정 1개만 고치기', '실행해서 확인하기'],
    },
    {
        'pattern': re.compile(r'(예약|신청|접수|등록|제출)'),
        'coarse': lambda t: [f'{t} 처리하기'],
        'fine': lambda t: ['필요한 정보 한 줄 적기', '사이트 열기', '제출 버튼 누르기'],
    },
]


def _find_playbook(title: str) -> dict[str, Callable[[str], list[str]]] | None:
    for playbook in PLAYBOOKS:
        if playbook['pattern'].search(title):
            return playbook
    return None


def _fallback_titles(title: str, refine: bool) -> list[str]:
    if not refine:
        return [f'{title} 끝내기']
    return [f'{title} 첫 줄만 적기', f'{title} 10분만 해보기', f'{title} 마무리하기']


def run_planner(
    tasks: list[dict[str, Any]],
    round_index: int = 0,
    rejected_task_ids: list[str] | None = None,
) -> dict[str, Any]:
    """round 0은 1차 계획, round 1 이상은 Critic 반려 후의 재계획이다."""
    actions: list[dict[str, Any]] = []

    for task in tasks:
        should_refine = round_index > 0 and (
            rejected_task_ids is None or task['id'] in rejected_task_ids
        )
        playbook = _find_playbook(task['title'])

        if playbook:
            titles = (playbook['fine'] if should_refine else playbook['coarse'])(task['title'])
        else:
            titles = _fallback_titles(task['title'], should_refine)

        for index, title in enumerate(titles):
            actions.append(
                {
                    'id': create_id('act'),
                    'taskId': task['id'],
                    'taskTitle': task['title'],
                    'title': title,
                    'order': index,
                    'status': 'pending',
                }
            )

    summary = (
        f'{len(actions)}개 행동으로 1차 분해'
        if round_index == 0
        else f'반려된 작업 재분해 → 총 {len(actions)}개 행동'
    )
    return {'actions': actions, 'summary': summary}
