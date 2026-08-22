import { createSession, getSession } from '../services/sessionStore.js';
import {
  runPipeline,
  applyDecision,
  toCard,
  buildProgress,
} from '../services/orchestrator.js';

const MODES = ['sprint', 'minimal'];

export function postSession(req, res) {
  const { dump, mode = 'sprint' } = req.body ?? {};

  if (typeof dump !== 'string' || dump.trim().length === 0) {
    return res.status(400).json({ success: false, message: '덤프 내용을 입력해주세요.' });
  }

  if (!MODES.includes(mode)) {
    return res.status(400).json({ success: false, message: `mode는 ${MODES.join(' 또는 ')} 여야 합니다.` });
  }

  const session = createSession({ dump: dump.trim(), mode });

  res.status(201).json({
    success: true,
    data: { sessionId: session.id, mode: session.mode, status: session.status },
  });
}

export function getSessionDetail(req, res) {
  const session = getSession(req.params.sessionId);

  if (!session) {
    return res.status(404).json({ success: false, message: '세션을 찾을 수 없습니다.' });
  }

  res.json({
    success: true,
    data: {
      sessionId: session.id,
      mode: session.mode,
      status: session.status,
      card: toCard(session),
      progress: buildProgress(session),
      trace: session.trace,
    },
  });
}

// 에이전트 진행 상황을 SSE로 스트리밍한다. 브라우저 EventSource로 그대로 받는다.
export async function streamSessionEvents(req, res, next) {
  const session = getSession(req.params.sessionId);

  if (!session) {
    return res.status(404).json({ success: false, message: '세션을 찾을 수 없습니다.' });
  }

  res.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    Connection: 'keep-alive',
    'X-Accel-Buffering': 'no',
  });
  res.flushHeaders?.();

  const send = (event) => {
    res.write(`data: ${JSON.stringify(event)}\n\n`);
  };

  // 새로고침 등으로 다시 붙었을 때는 이미 쌓인 기록만 재생한다.
  if (session.status !== 'pending') {
    session.trace.forEach(send);
    send({ type: 'end' });
    return res.end();
  }

  try {
    await runPipeline(session, send);
    send({ type: 'end' });
  } catch (err) {
    send({ type: 'error', message: err.message });
    session.status = 'failed';
  }

  res.end();
}

export async function postDecision(req, res, next) {
  const session = getSession(req.params.sessionId);

  if (!session) {
    return res.status(404).json({ success: false, message: '세션을 찾을 수 없습니다.' });
  }

  const { decision } = req.body ?? {};
  const allowed = ['done', 'later', 'skip'];

  if (!allowed.includes(decision)) {
    return res
      .status(400)
      .json({ success: false, message: `decision은 ${allowed.join(', ')} 중 하나여야 합니다.` });
  }

  try {
    const result = await applyDecision(session, decision);
    res.json({
      success: true,
      data: {
        card: result.card,
        giveUp: result.giveUp,
        message: result.message ?? null,
        status: session.status,
        progress: buildProgress(session),
        trace: session.trace.slice(-6),
      },
    });
  } catch (err) {
    next(err);
  }
}
