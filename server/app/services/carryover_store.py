"""'다음에' 미룬 작업을 다음 세션까지 들고 있는 저장소.

미룬 일을 같은 세션 안에서 다시 돌리면 무한 루프처럼 느껴진다. 대신 오늘 목록에서
빼고 여기에 적어뒀다가, 다음에 할 일을 담는 화면에 미리 얹어준다.

DB가 없는 해커톤 단계라 프로세스 메모리에 둔다. 서버를 재시작하면 사라진다.
"""

from typing import Any

from .session_store import now_iso

# 제목 → {'title', 'deferredAt', 'count'}
_carryover: dict[str, dict[str, Any]] = {}


def defer_task(title: str) -> None:
    """작업을 다음 세션으로 넘긴다. 같은 작업을 또 미루면 횟수만 늘린다."""
    cleaned = title.strip()
    if not cleaned:
        return

    entry = _carryover.get(cleaned)
    if entry is None:
        _carryover[cleaned] = {'title': cleaned, 'deferredAt': now_iso(), 'count': 1}
        return

    entry['deferredAt'] = now_iso()
    entry['count'] += 1


def list_carryover() -> list[dict[str, Any]]:
    """최근에 미룬 것이 위로 오도록 정렬해서 돌려준다."""
    return sorted(_carryover.values(), key=lambda e: e['deferredAt'], reverse=True)


def consume(titles: list[str]) -> None:
    """새 세션에 담긴 작업은 목록에서 뺀다."""
    for title in titles:
        _carryover.pop(title.strip(), None)


def clear() -> None:
    _carryover.clear()
