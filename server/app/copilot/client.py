"""GitHub Copilot SDK 클라이언트 래퍼.

`agent_framework.github.GitHubCopilotAgent`는 내부적으로 Copilot SDK(`github-copilot-sdk`)를
구동하므로, 이 한 곳에서 Microsoft Agent Framework(제약 4️⃣)와 Copilot SDK(제약 5️⃣)를
동시에 만족한다.

에이전트 호출은 네트워크를 타므로 데모 중 멈추지 않도록 타임아웃과 폴백을 둔다.
"""

import asyncio
import json
import logging
import os
import re
from typing import Any, Sequence

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 60.0

# 모델이 응답을 ```json 펜스로 감싸는 경우가 잦아서 벗겨낸다.
_FENCE_PATTERN = re.compile(r'^```(?:json)?\s*|\s*```$', re.MULTILINE)


def copilot_enabled() -> bool:
    """AGENT_MODE=rules 로 명시했을 때만 LLM 호출을 끈다(데모용 비상 스위치)."""
    return os.getenv('AGENT_MODE', 'copilot').strip().lower() != 'rules'


def _timeout_seconds() -> float:
    try:
        return float(os.getenv('COPILOT_TIMEOUT_SECONDS', DEFAULT_TIMEOUT_SECONDS))
    except ValueError:
        return DEFAULT_TIMEOUT_SECONDS


async def _allow_agent_tools(_input: Any, _context: Any) -> dict[str, str]:
    """서버가 직접 등록한 도구만 노출되므로 전부 허용한다."""
    return {'permissionDecision': 'allow'}


async def _run_agent(
    *,
    name: str,
    instructions: str,
    prompt: str,
    tools: Sequence[Any] | None,
    timeout: float | None = None,
) -> str | None:
    """Copilot 에이전트를 1회 호출하고 원문을 돌려준다. 실패하면 None."""
    if not copilot_enabled():
        return None

    try:
        from agent_framework.github import GitHubCopilotAgent
    except ImportError:
        logger.warning('agent-framework-github-copilot 미설치 → 규칙 기반으로 폴백합니다.')
        return None

    limit = timeout if timeout is not None else _timeout_seconds()

    try:
        async with GitHubCopilotAgent(
            instructions=instructions,
            name=name,
            tools=list(tools) if tools else None,
            default_options={'on_pre_tool_use': _allow_agent_tools},
        ) as agent:
            response = await asyncio.wait_for(agent.run(prompt), timeout=limit)
    except asyncio.TimeoutError:
        logger.warning('[%s] Copilot 응답이 %.0f초를 넘겨 규칙 기반으로 폴백합니다.', name, limit)
        return None
    except Exception:
        logger.exception('[%s] Copilot 호출 실패 → 규칙 기반으로 폴백합니다.', name)
        return None

    text = (response.text or '').strip()
    return text or None


async def ask_copilot(
    *,
    name: str,
    instructions: str,
    prompt: str,
    tools: Sequence[Any] | None = None,
    fallback: str,
) -> str:
    """Copilot 에이전트에게 물어보고 한 줄 답변을 받는다.

    비활성화·타임아웃·오류 시에는 규칙 기반 결과(`fallback`)를 그대로 돌려주므로
    호출부는 실패를 신경 쓰지 않아도 된다.
    """
    text = await _run_agent(name=name, instructions=instructions, prompt=prompt, tools=tools)
    if text is None:
        return fallback

    # 카드에 한 줄로 들어가야 하므로 첫 문장만 쓴다.
    return text.splitlines()[0].strip() or fallback


async def ask_copilot_json(
    *,
    name: str,
    instructions: str,
    prompt: str,
    tools: Sequence[Any] | None = None,
    timeout: float | None = None,
) -> Any | None:
    """Copilot 에이전트에게 JSON을 요구하고 파싱해서 돌려준다. 실패하면 None.

    호출부가 규칙 기반으로 폴백할 수 있도록, 파싱 실패도 조용히 None으로 처리한다.
    """
    text = await _run_agent(
        name=name, instructions=instructions, prompt=prompt, tools=tools, timeout=timeout
    )
    if text is None:
        return None

    cleaned = _FENCE_PATTERN.sub('', text).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # 모델이 설명 문장을 덧붙인 경우가 있어 가장 바깥 JSON 덩어리만 잘라 재시도한다.
    for opener, closer in (('[', ']'), ('{', '}')):
        start, end = cleaned.find(opener), cleaned.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                continue

    logger.warning('[%s] JSON 파싱 실패 → 규칙 기반으로 폴백합니다. 응답: %.200s', name, cleaned)
    return None
