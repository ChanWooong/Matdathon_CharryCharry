"""FastAPI 앱 부팅.

Azure App Service 시작 명령: uvicorn app.main:app --host 0.0.0.0 --port $PORT
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .routers import health, sessions

load_dotenv()

app = FastAPI(title='지금 이거만 (Next Action 에이전트)')

# 값이 없으면 개발 편의를 위해 모든 오리진을 허용한다. 배포 시에는 반드시 설정할 것.
cors_origin = os.getenv('CORS_ORIGIN')
allow_origins = [o.strip() for o in cors_origin.split(',')] if cors_origin else ['*']

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(health.router, prefix='/api')
app.include_router(sessions.router, prefix='/api')


@app.exception_handler(404)
async def not_found_handler(_request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=404, content={'success': False, 'message': 'Not Found'})


@app.exception_handler(Exception)
async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={'success': False, 'message': str(exc) or 'Internal Server Error'},
    )
