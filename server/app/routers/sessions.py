import asyncio
import json
import re
import time
from collections import deque
from typing import Any, AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, StreamingResponse

from ..agents.orchestrator import apply_decision, build_progress, run_pipeline, to_card
from ..services.carryover_store import consume, list_carryover
from ..services.session_store import create_session, get_session, now_iso

router = APIRouter(prefix='/sessions', tags=['sessions'])

MODES = ['sprint', 'minimal']
DECISIONS = ['done', 'later', 'skip']
MAX_DUMP_LENGTH = 2000
MAX_TASKS = 30
MAX_TASK_LENGTH = 200
SESSION_RATE_LIMIT = 30
SESSION_RATE_WINDOW_SECONDS = 60
_TASK_SPLIT_PATTERN = re.compile(r'[\n,·、]|\s{2,}')
_pipeline_tasks: dict[str, asyncio.Task[None]] = {}
_TERMINAL_STATUSES = {'ready', 'completed', 'empty', 'failed', 'cancelled'}
_session_requests: dict[str, deque[float]] = {}


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={'success': False, 'message': message})


@router.post('')
@router.post('/')
async def post_session(request: Request) -> JSONResponse:
    if _rate_limit_exceeded(request):
        return JSONResponse(
            status_code=429,
            content={'success': False, 'message': '요청이 너무 많습니다. 잠시 후 다시 시도해주세요.'},
            headers={'Retry-After': str(SESSION_RATE_WINDOW_SECONDS)},
        )

    body = await _read_json(request)
    dump = body.get('dump')
    mode = body.get('mode', 'sprint')

    if not isinstance(dump, str) or not dump.strip():
        return _error(400, '덤프 내용을 입력해주세요.')

    normalized_dump = dump.strip()
    if len(normalized_dump) > MAX_DUMP_LENGTH:
        return _error(400, f'덤프 내용은 {MAX_DUMP_LENGTH}자 이하로 입력해주세요.')

    task_items = [item.strip() for item in _TASK_SPLIT_PATTERN.split(normalized_dump) if item.strip()]
    if len(task_items) > MAX_TASKS:
        return _error(400, f'할 일은 한 번에 {MAX_TASKS}개까지 입력할 수 있습니다.')
    if any(len(item) > MAX_TASK_LENGTH for item in task_items):
        return _error(400, f'각 할 일은 {MAX_TASK_LENGTH}자 이하로 입력해주세요.')

    if mode not in MODES:
        return _error(400, f"mode는 {' 또는 '.join(MODES)} 여야 합니다.")

    session = create_session(normalized_dump, mode)

    # 이번에 담은 일은 '다음에' 목록에서 뺀다.
    consume([line.strip() for line in normalized_dump.splitlines() if line.strip()])

    return JSONResponse(
        status_code=201,
        content={
            'success': True,
            'data': {
                'sessionId': session['id'],
                'mode': session['mode'],
                'status': session['status'],
            },
        },
    )


@router.get('/carryover/pending')
async def get_carryover() -> JSONResponse:
    """'다음에'로 넘겨둔 작업 목록. 할 일을 담는 화면에서 미리 얹어준다."""
    return JSONResponse(content={'success': True, 'data': {'tasks': list_carryover()}})


@router.get('/{session_id}')
async def get_session_detail(session_id: str) -> JSONResponse:
    session = get_session(session_id)
    if session is None:
        return _error(404, '세션을 찾을 수 없습니다.')

    return JSONResponse(
        content={
            'success': True,
            'data': {
                'sessionId': session['id'],
                'mode': session['mode'],
                'status': session['status'],
                'card': to_card(session),
                'progress': build_progress(session),
                'trace': session['trace'],
            },
        }
    )


@router.get('/{session_id}/events')
async def stream_session_events(session_id: str) -> Any:
    """에이전트 진행 상황을 SSE로 스트리밍한다. 브라우저 EventSource로 그대로 받는다."""
    session = get_session(session_id)
    if session is None:
        return _error(404, '세션을 찾을 수 없습니다.')

    _ensure_pipeline(session)

    async def event_stream() -> AsyncIterator[str]:
        trace_index = 0
        idle_ticks = 0

        while True:
            while trace_index < len(session['trace']):
                yield _sse(session['trace'][trace_index])
                trace_index += 1
                idle_ticks = 0

            if session['status'] in _TERMINAL_STATUSES:
                break

            await asyncio.sleep(0.2)
            idle_ticks += 1
            if idle_ticks >= 50:
                yield ': keepalive\n\n'
                idle_ticks = 0

        yield _sse({'type': 'end'})

    return StreamingResponse(
        event_stream(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no',
        },
    )


def _ensure_pipeline(session: dict[str, Any]) -> None:
    """SSE 연결 수명과 무관하게 세션당 파이프라인을 한 번만 실행한다."""
    session_id = session['id']
    current = _pipeline_tasks.get(session_id)
    if session['status'] != 'pending' or (current is not None and not current.done()):
        return

    async def run() -> None:
        try:
            await run_pipeline(session, lambda _event: None)
        except asyncio.CancelledError:
            session['status'] = 'cancelled'
            session['trace'].append(
                {'type': 'error', 'message': '분석이 취소되었습니다.', 'at': now_iso()}
            )
            raise
        except Exception:
            session['status'] = 'failed'
            session['trace'].append(
                {
                    'type': 'error',
                    'message': '분석 중 오류가 발생했습니다. 다시 시도해주세요.',
                    'at': now_iso(),
                }
            )
        finally:
            _pipeline_tasks.pop(session_id, None)

    _pipeline_tasks[session_id] = asyncio.create_task(run())


def _rate_limit_exceeded(request: Request) -> bool:
    client_ip = request.client.host if request.client else 'unknown'
    now = time.monotonic()
    bucket = _session_requests.setdefault(client_ip, deque())

    while bucket and now - bucket[0] >= SESSION_RATE_WINDOW_SECONDS:
        bucket.popleft()

    if len(bucket) >= SESSION_RATE_LIMIT:
        return True

    bucket.append(now)
    return False


@router.post('/{session_id}/decisions')
async def post_decision(session_id: str, request: Request) -> JSONResponse:
    session = get_session(session_id)
    if session is None:
        return _error(404, '세션을 찾을 수 없습니다.')

    body = await _read_json(request)
    decision = body.get('decision')

    if decision not in DECISIONS:
        return _error(400, f"decision은 {', '.join(DECISIONS)} 중 하나여야 합니다.")

    result = await apply_decision(session, decision)

    return JSONResponse(
        content={
            'success': True,
            'data': {
                'card': result['card'],
                'giveUp': result['giveUp'],
                'message': result.get('message'),
                'status': session['status'],
                'progress': build_progress(session),
                'carryover': list_carryover(),
                'trace': session['trace'][-6:],
            },
        }
    )


async def _read_json(request: Request) -> dict[str, Any]:
    try:
        body = await request.json()
    except Exception:
        return {}
    return body if isinstance(body, dict) else {}


def _sse(event: dict[str, Any]) -> str:
    return f'data: {json.dumps(event, ensure_ascii=False)}\n\n'
