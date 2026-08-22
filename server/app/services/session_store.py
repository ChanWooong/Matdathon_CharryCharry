"""모든 에이전트가 함께 읽고 쓰는 공유 세션 상태.

해커톤 데모용 인메모리 저장소이며, 배포 시 Azure Table Storage로 교체할 지점이다.
"""

from datetime import datetime, timezone
from typing import Any

_sessions: dict[str, dict[str, Any]] = {}
_sequence = 0


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_id(prefix: str) -> str:
    global _sequence
    _sequence += 1
    stamp = format(int(datetime.now().timestamp() * 1000), 'x')
    return f'{prefix}_{stamp}_{_sequence}'


def create_session(dump: str, mode: str) -> dict[str, Any]:
    session: dict[str, Any] = {
        'id': create_id('ses'),
        'dump': dump,
        'mode': mode,
        'status': 'pending',
        'tasks': [],
        'actions': [],
        'history': [],
        'trace': [],
        'currentActionId': None,
        'skipStreak': 0,
        'criticRounds': 0,
        'giveUpSuggested': False,
        'createdAt': now_iso(),
    }
    _sessions[session['id']] = session
    return session


def get_session(session_id: str) -> dict[str, Any] | None:
    return _sessions.get(session_id)
