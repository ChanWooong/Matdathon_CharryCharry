"""덤프를 구조화된 작업 목록으로 바꾸는 Capture 에이전트."""

import re
from typing import Any

from ..services.session_store import create_id

# 마감이 임박했다고 볼 신호. 앞쪽일수록 급한 것으로 본다.
URGENCY_KEYWORDS = [
    (re.compile(r'(오늘|마감|급함|급해|당장|데드라인|지금)'), 3),
    (re.compile(r'(내일|이번\s*주|곧)'), 2),
    (re.compile(r'(다음\s*주|언젠가|나중에)'), 0),
]

# 덩치가 큰 일일수록 착수 에너지가 많이 든다.
HEAVY_KEYWORDS = re.compile(
    r'(보고서|기획|발표|자료|논문|정산|정리|대청소|공부|코드|개발|디버깅|배포|운동|헬스)'
)
LIGHT_KEYWORDS = re.compile(r'(메일|답장|연락|전화|카톡|예약|신청|장보기|주문|결제|설거지|빨래)')

_SPLIT_PATTERN = re.compile(r'[\n,·、]|\s{2,}')
_BULLET_PREFIX = re.compile(r'^[-*•\d.\s]+')


def _split_dump(dump: str) -> list[str]:
    lines = _SPLIT_PATTERN.split(dump)
    return [stripped for line in lines if (stripped := _BULLET_PREFIX.sub('', line).strip())]


def _detect_urgency(text: str) -> int:
    for pattern, urgency in URGENCY_KEYWORDS:
        if pattern.search(text):
            return urgency
    return 1


def _detect_energy(text: str) -> str:
    if HEAVY_KEYWORDS.search(text):
        return 'high'
    if LIGHT_KEYWORDS.search(text):
        return 'low'
    return 'medium'


def run_capture(dump: str) -> dict[str, Any]:
    """자연어 덤프를 구조화된 작업 목록으로 바꾼다."""
    tasks = [
        {
            'id': create_id('task'),
            'title': title,
            'urgency': _detect_urgency(title),
            'energy': _detect_energy(title),
        }
        for title in _split_dump(dump)
    ]

    return {'tasks': tasks, 'summary': f'{len(tasks)}개 작업 인식'}
