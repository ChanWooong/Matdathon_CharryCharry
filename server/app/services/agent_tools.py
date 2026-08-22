"""Picker 에이전트가 호출하는 도구들.

모델이 시각이나 이력을 추측하지 않고 실제 값을 조회하도록 분리했다.
Microsoft Agent Framework의 FunctionTool로 등록되어, Copilot 모드에서는
에이전트가 직접 호출하고 규칙 모드에서는 파이썬 함수로 직접 호출된다.
"""

from datetime import datetime
from typing import Annotated, Any

from agent_framework import FunctionTool

from .session_store import now_iso

# 하루의 활동 종료 시각. 이 시각을 넘기면 남은 시간을 0으로 본다.
DAY_END_HOUR = 23


def get_time_context(now: datetime | None = None) -> dict[str, Any]:
    """지금이 몇 시인지, 오늘 남은 시간과 감당 가능한 에너지를 알려준다."""
    current = now or datetime.now()
    hour = current.hour
    remaining_minutes_today = max(0, (DAY_END_HOUR - hour) * 60 - current.minute)

    if hour < 6:
        time_of_day = '새벽'
    elif hour < 12:
        time_of_day = '오전'
    elif hour < 18:
        time_of_day = '오후'
    elif hour < 22:
        time_of_day = '저녁'
    else:
        time_of_day = '밤'

    # 늦은 시각일수록 무거운 일을 감당하기 어렵다고 본다.
    if hour < 6 or hour >= 22:
        energy_budget = 'low'
    elif hour >= 18:
        energy_budget = 'medium'
    else:
        energy_budget = 'high'

    return {
        'now': current.isoformat(),
        'hour': hour,
        'timeOfDay': time_of_day,
        'remainingMinutesToday': remaining_minutes_today,
        'energyBudget': energy_budget,
    }


def get_task_history(session: dict[str, Any]) -> dict[str, Any]:
    """이 세션에서 사용자가 지금까지 무엇을 끝냈고 무엇을 미뤘는지 돌려준다."""
    history = session['history']
    return {
        'doneCount': len([h for h in history if h['decision'] == 'done']),
        'laterActionIds': [h['actionId'] for h in history if h['decision'] == 'later'],
        'skippedActionIds': [h['actionId'] for h in history if h['decision'] == 'skip'],
        'skipStreak': session['skipStreak'],
        'totalDecisions': len(history),
    }


def record_decision(session: dict[str, Any], action_id: str, decision: str) -> dict[str, Any]:
    """사용자의 반응(했음/나중에/하기싫음)을 세션 이력에 남긴다."""
    entry = {'actionId': action_id, 'decision': decision, 'at': now_iso()}
    session['history'].append(entry)
    return entry


# --- Agent Framework 도구 등록 -------------------------------------------------
# Copilot 모드에서 에이전트가 호출할 수 있도록 얇은 래퍼를 씌운다.
# 세션 객체는 직렬화할 수 없으므로, 도구는 이미 조회된 값만 문자열로 받는다.


def _describe_time_context(
    hour: Annotated[int, '현재 시각 (0-23)'],
    minute: Annotated[int, '현재 분 (0-59)'] = 0,
) -> str:
    """주어진 시각 기준으로 오늘 남은 시간과 감당 가능한 에너지를 계산한다."""
    context = get_time_context(datetime.now().replace(hour=hour, minute=minute))
    return (
        f"{context['timeOfDay']}, 오늘 남은 시간 {context['remainingMinutesToday']}분, "
        f"감당 가능한 에너지 {context['energyBudget']}"
    )


time_context_tool = FunctionTool(
    func=_describe_time_context,
    name='get_time_context',
    description='현재 시각 기준으로 오늘 남은 시간과 감당 가능한 에너지를 알려준다.',
)
