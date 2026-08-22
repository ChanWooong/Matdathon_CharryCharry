"""GitHub Copilot SDK 클라이언트 래퍼.

`agent_framework.github.GitHubCopilotAgent`는 내부적으로 Copilot SDK(`github-copilot-sdk`)를
구동하므로, 이 한 곳에서 Microsoft Agent Framework(제약 4️⃣)와 Copilot SDK(제약 5️⃣)를
동시에 만족한다.

에이전트 호출은 네트워크를 타므로 데모 중 멈추지 않도록 타임아웃과 폴백을 둔다.
"""

import asyncio
import logging
import os
from typing import Any, Sequence

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 20.0


def copilot_enabled() -> bool:
    """AGENT_MODE=copilot 일 때만 Copilot SDK를 호출한다."""
    return os.getenv('AGENT_MODE', 'rules').strip().lower() == 'copilot'


def _timeout_seconds() -> float:
    try:
        return float(os.getenv('COPILOT_TIMEOUT_SECONDS', DEFAULT_TIMEOUT_SECONDS))
    except ValueError:
        return DEFAULT_TIMEOUT_SECONDS


async def _allow_agent_tools(_input: Any, _context: Any) -> dict[str, str]:
    """서버가 직접 등록한 도구만 노출되므로 전부 허용한다."""
    return {'permissionDecision': 'allow'}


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
    if not copilot_enabled():
        return fallback

    try:
        from agent_framework.github import GitHubCopilotAgent
    except ImportError:
        logger.warning('agent-framework-github-copilot 미설치 → 규칙 기반으로 폴백합니다.')
        return fallback

    options: dict[str, Any] = {'on_pre_tool_use': _allow_agent_tools}

    try:
        async with GitHubCopilotAgent(
            instructions=instructions,
            name=name,
            tools=list(tools) if tools else None,
            default_options=options,
        ) as agent:
            response = await asyncio.wait_for(agent.run(prompt), timeout=_timeout_seconds())
    except asyncio.TimeoutError:
        logger.warning('[%s] Copilot 응답이 %.0f초를 넘겨 규칙 기반으로 폴백합니다.', name, _timeout_seconds())
        return fallback
    except Exception:
        logger.exception('[%s] Copilot 호출 실패 → 규칙 기반으로 폴백합니다.', name)
        return fallback

    text = (response.text or '').strip()
    if not text:
        return fallback

    # 카드에 한 줄로 들어가야 하므로 첫 문장만 쓴다.
    return text.splitlines()[0].strip()
