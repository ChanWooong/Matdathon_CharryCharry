"""도구로 사실을 조회한 뒤 다음 행동 1개를 고르는 Picker 에이전트.

선정은 규칙 기반 점수로 결정한다. '왜 골랐는지' 문장은 Planner가 시퀀스를 만들 때
행동마다 미리 받아두므로(`plannedReason`), 카드를 넘길 때마다 LLM을 다시 부르지 않는다.
덕분에 '했음/다음에/하기싫음' 이후 다음 카드는 즉시 뜬다.
"""

from datetime import datetime
from typing import Any

from ..services.agent_tools import get_task_history, get_time_context

ENERGY_RANK = {'low': 1, 'medium': 2, 'high': 3}


def _eligible_actions(session: dict[str, Any]) -> list[dict[str, Any]]:
    """작업마다 순서가 있으므로, 각 작업에서 아직 안 끝난 첫 행동만 후보가 된다."""
    by_task: dict[str, dict[str, Any]] = {}

    for action in session['actions']:
        if action['status'] != 'pending':
            continue
        current = by_task.get(action['taskId'])
        if current is None or action['order'] < current['order']:
            by_task[action['taskId']] = action

    return list(by_task.values())


def _score_action(
    action: dict[str, Any],
    session: dict[str, Any],
    time_context: dict[str, Any],
    history: dict[str, Any],
) -> tuple[float, list[str]]:
    reasons: list[str] = []
    score = 0.0

    score += action['urgency'] * 10
    if action['urgency'] >= 3:
        reasons.append('오늘 마감이라 가장 급합니다')
    elif action['urgency'] == 0:
        reasons.append('급하지 않지만 지금 처리 가능합니다')

    if action['minutes'] <= time_context['remainingMinutesToday']:
        score += 5
    else:
        score -= 20
        reasons.append('남은 시간 안에 넣기 빠듯합니다')

    if session['mode'] == 'minimal':
        # 최소 모드에서는 착수 장벽이 가장 낮은 것만 고른다.
        score += (4 - ENERGY_RANK[action['energy']]) * 12
        score -= action['minutes'] * 1.5
        if action['energy'] == 'low':
            reasons.append('지금 에너지로도 바로 시작할 수 있습니다')
    else:
        # 과속 모드에서는 짧게 끊어 완료 개수를 늘린다.
        score -= action['minutes'] * 0.4
        if ENERGY_RANK[action['energy']] > ENERGY_RANK[time_context['energyBudget']]:
            score -= 8
        if action['minutes'] <= 5:
            reasons.append(f"{action['minutes']}분이면 끝나서 흐름이 안 끊깁니다")

    if action['id'] in history['laterActionIds']:
        score -= 8
        reasons.append('아까 미뤘던 행동이라 뒤로 밀었습니다')

    return score, reasons


async def run_picker(session: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """도구로 사실을 조회한 뒤 딱 1개를 고르고, 왜 골랐는지를 남긴다."""
    time_context = get_time_context(now)
    history = get_task_history(session)
    tool_calls = [
        {'name': 'get_time_context', 'result': time_context},
        {'name': 'get_task_history', 'result': history},
    ]

    candidates = _eligible_actions(session)

    if not candidates:
        return {'action': None, 'toolCalls': tool_calls, 'summary': '남은 행동이 없습니다'}

    best_action: dict[str, Any] | None = None
    best_score = float('-inf')
    best_reasons: list[str] = []

    for action in candidates:
        score, reasons = _score_action(action, session, time_context, history)
        if score > best_score:
            best_action, best_score, best_reasons = action, score, reasons

    assert best_action is not None
    fallback_reason = (
        best_reasons[0]
        if best_reasons
        else f"{time_context['timeOfDay']}에 {best_action['minutes']}분이면 감당할 수 있습니다"
    )

    # Planner가 미리 써둔 문장을 그대로 쓴다. 없으면 규칙 기반 근거로 대체한다.
    reason = best_action.get('plannedReason') or fallback_reason

    return {
        'action': best_action,
        'reason': reason,
        'timeContext': time_context,
        'toolCalls': tool_calls,
        'candidateCount': len(candidates),
        'summary': f'후보 {len(candidates)}개 중 1개 선정',
    }
