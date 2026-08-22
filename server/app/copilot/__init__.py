"""GitHub Copilot SDK 통합 (필수 제약 5️⃣).

Microsoft Agent Framework의 `GitHubCopilotAgent`를 통해 Copilot SDK를 사용한다.
이 패키지 밖에서는 Copilot SDK를 직접 import 하지 않는다.
"""

from .client import ask_copilot, ask_copilot_json, copilot_enabled

__all__ = ['ask_copilot', 'ask_copilot_json', 'copilot_enabled']
