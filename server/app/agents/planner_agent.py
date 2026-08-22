"""작업을 물리적 행동으로 분해하는 Planner 에이전트.

기본 경로는 Copilot SDK 에이전트다. 임의의 입력("유튜브 보기", "낮잠 자기")에도
맞는 행동이 나와야 하고, 쪼갤 필요 없는 일은 1개로 둬야 하는데 정규식 템플릿으로는
불가능하기 때문이다. 호출 실패·타임아웃 시에만 아래 플레이북으로 폴백한다.
"""

import re
from typing import Any, Callable

from ..copilot import ask_copilot_json
from ..services.agent_tools import time_context_tool
from ..services.session_store import create_id

# 한 작업을 몇 개까지 쪼갤지. 이보다 많으면 오늘 할 일이 아니라 목록이 된다.
MAX_ACTIONS_PER_TASK = 4

INSTRUCTIONS = """당신은 미루는 사람을 대신해 '다음 물리적 행동'을 정하는 플래너입니다.
사용자가 던진 할 일을 지금 당장 몸으로 시작할 수 있는 행동으로 바꿉니다.

규칙:
1. 행동은 "몸이 무엇을 하는지"가 보여야 합니다. "정리하기", "알아보기", "준비하기" 같은
   머릿속 동사는 금지입니다. "노트 열기", "제목 한 줄 적기", "재생 버튼 누르기"처럼 씁니다.
2. 첫 행동은 반드시 2분 안에 끝나는 것으로 둡니다. 착수 장벽을 없애는 것이 목적입니다.
3. 쪼갤 필요가 없는 일은 쪼개지 마세요. 여가·휴식·짧은 용무("유튜브 보기", "낮잠 자기",
   "물 마시기")는 행동 1개면 충분합니다. 이런 일을 3단계로 나누면 사용자를 짜증나게 합니다.
4. 한 작업당 행동은 최대 4개입니다.
5. 사용자가 쓴 표현과 맥락을 그대로 살립니다. 문서 작업이 아닌 일에 "첫 줄 적기" 같은
   글쓰기 표현을 붙이지 마세요.
6. 한국어로, 각 행동(title)은 20자 이내로 씁니다.
7. 행동마다 "지금 이걸 하라"고 등을 떠미는 이유(reason)를 한 문장으로 답니다.
   30자 내외로 담백하게, 인사말 없이 씁니다.

출력은 아래 형태의 JSON 배열만 내놓습니다. 설명이나 코드펜스를 붙이지 마세요.
[{"task": "<입력받은 작업 제목 그대로>",
  "actions": [{"title": "행동", "reason": "지금 해야 하는 이유"}]}]"""

# LLM 호출이 실패했을 때만 쓰는 폴백 템플릿.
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
    """어느 플레이북에도 안 걸리는 작업.

    어떤 종류의 일인지 알 수 없으므로 글쓰기 같은 특정 작업을 전제하지 않고,
    쪼개지 않은 채 착수 장벽만 낮춘다.
    """
    if not refine:
        return [f'{title} 끝내기']
    return [f'{title} 지금 5분만 해보기']


def _plan_by_rules(
    tasks: list[dict[str, Any]],
    round_index: int,
    rejected_task_ids: list[str] | None,
) -> list[dict[str, Any]]:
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

        actions.extend(_build_actions(task, _normalize_entries(titles)))

    return actions


def _build_actions(task: dict[str, Any], entries: list[dict[str, str]]) -> list[dict[str, Any]]:
    """entries는 {'title': ..., 'reason': ...} 목록. reason은 없어도 된다."""
    return [
        {
            'id': create_id('act'),
            'taskId': task['id'],
            'taskTitle': task['title'],
            'title': entry['title'],
            # Picker가 카드마다 LLM을 다시 부르지 않도록 이유를 미리 받아둔다.
            'plannedReason': entry.get('reason') or None,
            'order': index,
            'status': 'pending',
        }
        for index, entry in enumerate(entries)
    ]


def _normalize_entries(raw: Any) -> list[dict[str, str]]:
    """모델이 문자열 배열로 돌려주는 경우도 받아준다."""
    entries: list[dict[str, str]] = []

    for item in raw or []:
        if isinstance(item, str):
            title, reason = item.strip(), ''
        elif isinstance(item, dict):
            title = str(item.get('title') or '').strip()
            reason = str(item.get('reason') or '').strip()
        else:
            continue

        if title:
            entries.append({'title': title, 'reason': reason})

    return entries[:MAX_ACTIONS_PER_TASK]


def _parse_plan(payload: Any, tasks: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    """LLM 응답을 행동 목록으로 변환한다. 형태가 어긋나면 None."""
    if not isinstance(payload, list) or not payload:
        return None

    remaining = {task['title']: task for task in tasks}
    actions: list[dict[str, Any]] = []

    for index, entry in enumerate(payload):
        if not isinstance(entry, dict):
            return None

        # 모델이 제목을 살짝 바꿔 돌려주는 경우가 있어 순서로도 매칭한다.
        task = remaining.pop(entry.get('task'), None)
        if task is None:
            task = tasks[index] if index < len(tasks) else None
            if task is None or task['title'] not in remaining:
                continue
            remaining.pop(task['title'], None)

        titles = _normalize_entries(entry.get('actions'))

        if not titles:
            continue

        actions.extend(_build_actions(task, titles))

    return actions or None


async def run_planner(
    tasks: list[dict[str, Any]],
    round_index: int = 0,
    rejected_task_ids: list[str] | None = None,
) -> dict[str, Any]:
    """round 0은 1차 계획, round 1 이상은 Critic 반려 후의 재계획이다."""
    target_tasks = tasks
    if round_index > 0 and rejected_task_ids is not None:
        # 반려되지 않은 작업까지 다시 흔들면 계획이 매번 바뀌어 보인다.
        target_tasks = [t for t in tasks if t['id'] in rejected_task_ids] or tasks

    prompt = _build_prompt(target_tasks, round_index)
    payload = await ask_copilot_json(
        name='Planner',
        instructions=INSTRUCTIONS,
        prompt=prompt,
        # 남은 시간을 알아야 오늘 안에 끝낼 수 있는 크기로 쪼갤 수 있다.
        tools=[time_context_tool],
    )
    actions = _parse_plan(payload, target_tasks) if payload is not None else None
    source = 'Copilot'

    if actions is None:
        actions = _plan_by_rules(target_tasks, round_index, rejected_task_ids)
        source = '규칙 기반'

    if target_tasks is not tasks:
        # 반려되지 않은 작업의 계획은 그대로 살려둔다.
        kept_ids = {t['id'] for t in target_tasks}
        actions = _plan_by_rules([t for t in tasks if t['id'] not in kept_ids], 0, None) + actions

    summary = (
        f'{len(actions)}개 행동으로 1차 분해 ({source})'
        if round_index == 0
        else f'반려된 작업 재분해 → 총 {len(actions)}개 행동 ({source})'
    )
    return {'actions': actions, 'summary': summary}


def _build_prompt(tasks: list[dict[str, Any]], round_index: int) -> str:
    listed = '\n'.join(f'- {task["title"]}' for task in tasks)
    retry_note = (
        '\n\n이전 계획이 "몸이 뭘 하는지 안 보인다"는 이유로 반려됐습니다. '
        '더 구체적인 동작으로 다시 써주세요.'
        if round_index > 0
        else ''
    )
    return f'다음 할 일을 각각 물리적 행동으로 바꿔주세요.\n\n{listed}{retry_note}'
