"""FastAPI 앱 부팅.

로컬: uvicorn app.main:app --reload --port 8000
배포: Aspire 가 빌드한 프론트엔드를 ./static 에 넣어주고 같은 컨테이너에서 함께 서빙한다.
"""

import logging
import os
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .routers import health, sessions

load_dotenv()

logger = logging.getLogger(__name__)
app = FastAPI(title='지금 이거만 (Next Action 에이전트)')

# 로컬은 Vite proxy, 배포는 동일 오리진이므로 기본적으로 교차 오리진을 허용하지 않는다.
cors_origin = os.getenv('CORS_ORIGIN')
allow_origins = [o.strip() for o in cors_origin.split(',') if o.strip()] if cors_origin else []

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_methods=['GET', 'POST'],
    allow_headers=['Content-Type'],
)


@app.middleware('http')
async def add_security_headers(request: Request, call_next):
    request_id = str(uuid4())
    response = await call_next(request)
    response.headers['X-Request-ID'] = request_id
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    return response


app.include_router(health.router, prefix='/api')
app.include_router(sessions.router, prefix='/api')

# Aspire 의 PublishWithContainerFiles 가 프론트엔드 빌드 결과를 여기에 복사한다.
_STATIC_DIR = Path(__file__).resolve().parent.parent / 'static'


@app.exception_handler(404)
async def not_found_handler(request: Request, _exc: Exception) -> JSONResponse:
    # SPA 라우팅: 정적 파일이 있고 API 경로가 아니면 index.html 로 돌려준다.
    if _STATIC_DIR.is_dir() and not request.url.path.startswith('/api'):
        return FileResponse(_STATIC_DIR / 'index.html')
    return JSONResponse(status_code=404, content={'success': False, 'message': 'Not Found'})


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception('처리되지 않은 서버 오류 path=%s', request.url.path)
    return JSONResponse(
        status_code=500,
        content={'success': False, 'message': '일시적인 서버 오류가 발생했습니다.'},
    )


# 라우터보다 뒤에 마운트해야 /api 가 정적 파일에 가려지지 않는다.
if _STATIC_DIR.is_dir():
    app.mount('/', StaticFiles(directory=_STATIC_DIR, html=True), name='static')
