"""덤프 → Capture → Planner fan-out/fan-in → Estimator → Critic → Picker → 행동 카드.

독립 Planner 병렬 실행 · Critic 루프 · 도구 조회 · 동적 Coach 핸드오프를 사용한다.
"""

import asyncio
import logging
import time
from typing import Any, Callable

from ..copilot import copilot_enabled
from ..services.agent_tools import record_decision
from ..services.carryover_store import defer_task
from ..services.session_store import now_iso
from .capture_agent import run_capture
from .coach_agent import run_coach
from .critic_agent import MAX_ACTION_MINUTES
from .picker_agent import run_picker
from .planner_agent import run_planner
from .validation_workflow import run_validation_workflow

# Critic이 재계획을 요구할 수 있는 최대 횟수.
MAX_CRITIC_ROUNDS = 2

# 데모에서 병렬 실행과 단계 전환이 눈에 보이도록 하는 최소한의 지연.
STEP_DELAY_SECONDS = 0.35

Emit = Callable[[dict[str, Any]], None]
logger = logging.getLogger(__name__)


def _merge_estimates(
    actions: list[dict[str, Any]],
    estimates: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    estimate_by_action = {e['actionId']: e for e in estimates}
    task_by_id = {t['id']: t for t in tasks}

    merged = []
    for action in actions:
        estimate = estimate_by_action.get(action['id'])
        task = task_by_id.get(action['taskId'])
        merged.append(
            {
                **action,
                'minutes': estimate['minutes'] if estimate else 15,
                'energy': estimate['energy'] if estimate else 'medium',
                'urgency': task['urgency'] if task else 1,
            }
        )
    return merged


def _cap_minutes(actions: list[dict[str, Any]]) -> list[str]:
    """15분을 넘는 행동을 상한으로 깎고, 무엇을 깎았는지 돌려준다."""
    capped = []
    for action in actions:
        if action.get('minutes', 0) > MAX_ACTION_MINUTES:
            capped.append(f"\"{action['title']}\" {action['minutes']}분 → {MAX_ACTION_MINUTES}분")
            action['minutes'] = MAX_ACTION_MINUTES
    return capped


def _make_emitter(session: dict[str, Any], emit: Emit) -> Emit:
    def trace(event: dict[str, Any]) -> None:
        entry = {**event, 'at': now_iso()}
        session['trace'].append(entry)
        emit(entry)

    return trace


def to_card(session: dict[str, Any]) -> dict[str, Any] | None:
    action = next(
        (a for a in session['actions'] if a['id'] == session['currentActionId']), None
    )
    if action is None:
        return None

    return {
        'actionId': action['id'],
        'title': action['title'],
        'taskTitle': action['taskTitle'],
        'minutes': action['minutes'],
        'energy': action['energy'],
        'reason': action.get('reason'),
        'demotedFrom': action.get('demotedFrom'),
        'source': action.get('generationSource', session.get('generationSource', 'rules')),
    }


def build_progress(session: dict[str, Any]) -> dict[str, int]:
    # parked(최소 모드에서 접어둔 것)와 deferred('다음에'로 넘긴 것)는 오늘 몫이 아니다.
    off_today = {'parked', 'deferred'}
    today_actions = [a for a in session['actions'] if a['status'] not in off_today]
    done = [a for a in today_actions if a['status'] == 'done']
    remaining = [a for a in today_actions if a['status'] == 'pending']

    def total_minutes(actions: list[dict[str, Any]]) -> int:
        return sum(int(a.get('minutes') or 0) for a in actions)

    return {
        'done': len(done),
        'remaining': len(remaining),
        'total': len(today_actions),
        # 오늘 전체가 몇 분짜리인지 보여줘야 "이 정도면 할 만하네"가 된다.
        'totalMinutes': total_minutes(today_actions),
        'doneMinutes': total_minutes(done),
        'remainingMinutes': total_minutes(remaining),
    }


async def run_pipeline(session: dict[str, Any], emit: Emit) -> dict[str, Any]:
    started_at = time.perf_counter()
    trace = _make_emitter(session, emit)
    session['status'] = 'running'

    trace({'type': 'agent', 'agent': 'Capture', 'state': 'running', 'message': '덤프 구조화 중...'})
    capture = run_capture(session['dump'])
    session['tasks'] = capture['tasks']
    await asyncio.sleep(STEP_DELAY_SECONDS)
    trace(
        {
            'type': 'agent',
            'agent': 'Capture',
            'state': 'done',
            'message': capture['summary'],
            'detail': [t['title'] for t in capture['tasks']],
        }
    )

    if not capture['tasks']:
        session['status'] = 'empty'
        trace({'type': 'error', 'message': '인식된 작업이 없습니다. 다시 적어주세요.'})
        return session

    round_index = 0
    rejected_task_ids: list[str] | None = None
    merged: list[dict[str, Any]] = []
    plan_result: dict[str, Any] | None = None

    while round_index <= MAX_CRITIC_ROUNDS:
        trace(
            {
                'type': 'agent',
                'agent': 'Planner fan-out → Estimator',
                'state': 'running',
                'message': (
                    ('독립 Planner들이 병렬 분해하는 중... (최대 1분)' if copilot_enabled() else '규칙 기반 분해·추정 중...')
                    if round_index == 0
                    else f'재계획 {round_index}회차 실행 중...'
                ),
            }
        )

        # 독립 작업 묶음은 Planner 내부에서 fan-out/fan-in하고, 결과를 추정 단계로 넘긴다.
        plan_result = await run_planner(
            session['tasks'],
            round_index,
            rejected_task_ids,
            previous_actions=plan_result['actions'] if plan_result else None,
        )
        session['generationSource'] = (
            'copilot'
            if plan_result['source'] == 'Copilot'
            else 'mixed'
            if plan_result['source'] == 'Copilot + 규칙 기반'
            else 'rules'
        )

        async def delayed(value: Any) -> Any:
            await asyncio.sleep(STEP_DELAY_SECONDS)
            return value

        validation_result = await run_validation_workflow(plan_result['actions'])
        estimate_result = await delayed(validation_result['estimate'])

        trace(
            {
                'type': 'agent',
                'agent': 'Planner fan-in → Estimator',
                'state': 'done',
                'message': f"{plan_result['summary']} · {estimate_result['summary']}",
                'detail': [a['title'] for a in plan_result['actions']],
            }
        )

        trace({'type': 'agent', 'agent': 'Critic', 'state': 'running', 'message': '행동 검증 중...'})
        critic = validation_result['critic']
        await asyncio.sleep(STEP_DELAY_SECONDS)

        merged = _merge_estimates(
            plan_result['actions'], estimate_result['estimates'], session['tasks']
        )

        if critic['approved']:
            trace(
                {'type': 'agent', 'agent': 'Critic', 'state': 'done', 'message': critic['summary']}
            )
            break

        session['criticRounds'] = round_index + 1

        if round_index == MAX_CRITIC_ROUNDS:
            # 한도를 다 써도 15분을 넘는 행동이 남으면 그대로 내보내지 않고 잘라낸다.
            # "지금 15분 안에 할 수 있는 것 하나"가 이 제품의 약속이라 어기면 안 된다.
            capped = _cap_minutes(merged)
            trace(
                {
                    'type': 'agent',
                    'agent': 'Critic',
                    'state': 'done',
                    'message': (
                        f'재계획 한도({MAX_CRITIC_ROUNDS}회) 도달 → '
                        f'{MAX_ACTION_MINUTES}분 상한을 적용해 진행'
                        if capped
                        else f'재계획 한도({MAX_CRITIC_ROUNDS}회) 도달 → 현재 계획으로 진행'
                    ),
                    'detail': capped or None,
                }
            )
            break

        trace(
            {
                'type': 'agent',
                'agent': 'Critic',
                'state': 'retry',
                'message': critic['summary'],
                'detail': [f"\"{r['title']}\" — {r['reason']}" for r in critic['rejections']],
            }
        )

        rejected_task_ids = critic['rejectedTaskIds']
        round_index += 1

    session['actions'] = merged

    # 최소 모드에서는 오늘 할 일을 1개 작업으로 좁힌다.
    if session['mode'] == 'minimal':
        sorted_tasks = sorted(session['tasks'], key=lambda t: t['urgency'], reverse=True)
        top_task_id = sorted_tasks[0]['id'] if sorted_tasks else None
        session['actions'] = [
            action if action['taskId'] == top_task_id else {**action, 'status': 'parked'}
            for action in session['actions']
        ]
        trace(
            {
                'type': 'agent',
                'agent': 'Orchestrator',
                'state': 'done',
                'message': '최소 모드 → 오늘은 작업 1개만 남김',
            }
        )

    await pick_next(session, trace)
    session['status'] = 'ready'
    logger.info(
        'pipeline_completed session_id=%s mode=%s source=%s tasks=%d actions=%d duration_ms=%d',
        session['id'],
        session['mode'],
        session.get('generationSource', 'rules'),
        len(session['tasks']),
        len(session['actions']),
        round((time.perf_counter() - started_at) * 1000),
    )
    return session


async def pick_next(session: dict[str, Any], trace: Emit) -> dict[str, Any] | None:
    """Picker 호출 + 결과를 세션에 반영. 결정 처리 후에도 재사용한다."""
    trace(
        {
            'type': 'agent',
            'agent': 'Picker',
            'state': 'running',
            'message': 'get_time_context() 호출...',
        }
    )
    picked = await run_picker(session)

    for call in picked['toolCalls']:
        trace(
            {
                'type': 'tool',
                'agent': 'Picker',
                'name': call['name'],
                'message': f"{call['name']}() 완료",
            }
        )

    if picked['action'] is None:
        session['currentActionId'] = None
        session['status'] = 'completed'
        trace(
            {'type': 'agent', 'agent': 'Picker', 'state': 'done', 'message': picked['summary']}
        )
        trace({'type': 'complete', 'message': '오늘 할 행동을 모두 비웠습니다.'})
        return None

    picked['action']['reason'] = picked['reason']
    session['currentActionId'] = picked['action']['id']

    trace(
        {
            'type': 'agent',
            'agent': 'Picker',
            'state': 'done',
            'message': f"{picked['summary']} — {picked['reason']}",
        }
    )
    trace({'type': 'card', 'card': to_card(session), 'progress': build_progress(session)})

    return picked['action']


async def apply_decision(session: dict[str, Any], decision: str) -> dict[str, Any]:
    """사용자의 반응에 따라 Coach로 라우팅하거나 바로 다음 행동을 고른다."""
    trace = _make_emitter(session, lambda _event: None)
    action = next(
        (a for a in session['actions'] if a['id'] == session['currentActionId']), None
    )

    if action is None:
        return {'card': None, 'giveUp': False}

    record_decision(session, action['id'], decision)
    logger.info(
        'decision_recorded session_id=%s action_id=%s decision=%s',
        session['id'],
        action['id'],
        decision,
    )

    if decision == 'done':
        action['status'] = 'done'
        session['skipStreak'] = 0
    elif decision == 'later':
        # 같은 세션에서 다시 돌리면 무한 루프처럼 느껴진다.
        # 오늘 목록에서 통째로 빼고 다음 세션 목록에 얹어둔다.
        deferred = 0
        for candidate in session['actions']:
            if candidate['taskId'] == action['taskId'] and candidate['status'] == 'pending':
                candidate['status'] = 'deferred'
                deferred += 1

        defer_task(action['taskTitle'])
        session['skipStreak'] = 0
        trace(
            {
                'type': 'agent',
                'agent': 'Orchestrator',
                'state': 'done',
                'message': f"\"{action['taskTitle']}\" 오늘 목록에서 빼고 다음으로 넘겼습니다 "
                f'(행동 {deferred}개)',
            }
        )
    elif decision == 'skip':
        session['skipStreak'] += 1
        action['status'] = 'skipped'

        coached = run_coach(session, action)
        trace(
            {'type': 'agent', 'agent': 'Coach', 'state': 'done', 'message': coached['summary']}
        )

        if coached['giveUp']:
            session['giveUpSuggested'] = True
            session['currentActionId'] = None
            return {'card': None, 'giveUp': True, 'message': coached['message']}

        coached['action']['reason'] = '하기 싫을 땐 30초짜리부터. 이건 거절할 이유가 없습니다.'
        session['actions'].append(coached['action'])
        session['currentActionId'] = coached['action']['id']

        return {'card': to_card(session), 'giveUp': False}

    await pick_next(session, trace)
    return {'card': to_card(session), 'giveUp': False}
