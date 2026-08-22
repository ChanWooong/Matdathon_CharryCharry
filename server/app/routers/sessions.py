import asyncio
import json
import re
from typing import Any, AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, StreamingResponse

from ..agents.orchestrator import apply_decision, build_progress, run_pipeline, to_card
from ..services.carryover_store import consume, list_carryover
from ..services.session_store import create_session, get_session

router = APIRouter(prefix='/sessions', tags=['sessions'])

MODES = ['sprint', 'minimal']
DECISIONS = ['done', 'later', 'skip']
MAX_DUMP_LENGTH = 2000
MAX_TASKS = 30
_TASK_SPLIT_PATTERN = re.compile(r'[\n,·、]|\s{2,}')


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={'success': False, 'message': message})


@router.post('')
@router.post('/')
async def post_session(request: Request) -> JSONResponse:
    body = await _read_json(request)
    dump = body.get('dump')
    mode = body.get('mode', 'sprint')

    if not isinstance(dump, str) or not dump.strip():
        return _error(400, '덤프 내용을 입력해주세요.')

    normalized_dump = dump.strip()
    if len(normalized_dump) > MAX_DUMP_LENGTH:
        return _error(400, f'덤프 내용은 {MAX_DUMP_LENGTH}자 이하로 입력해주세요.')

    task_count = len([item for item in _TASK_SPLIT_PATTERN.split(normalized_dump) if item.strip()])
    if task_count > MAX_TASKS:
        return _error(400, f'할 일은 한 번에 {MAX_TASKS}개까지 입력할 수 있습니다.')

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

    async def event_stream() -> AsyncIterator[str]:
        # 새로고침 등으로 다시 붙었을 때는 이미 쌓인 기록만 재생한다.
        if session['status'] != 'pending':
            for entry in session['trace']:
                yield _sse(entry)
            yield _sse({'type': 'end'})
            return

        # 파이프라인은 동기 콜백으로 이벤트를 밀어내므로 큐로 스트림에 이어붙인다.
        queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

        def emit(event: dict[str, Any]) -> None:
            queue.put_nowait(event)

        async def run() -> None:
            try:
                await run_pipeline(session, emit)
            except Exception as exc:  # 데모 중 죽지 않도록 오류도 스트림으로 알린다.
                session['status'] = 'failed'
                queue.put_nowait({'type': 'error', 'message': str(exc)})
            finally:
                queue.put_nowait(None)

        task = asyncio.create_task(run())

        try:
            while True:
                event = await queue.get()
                if event is None:
                    break
                yield _sse(event)
            yield _sse({'type': 'end'})
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(
        event_stream(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no',
        },
    )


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
