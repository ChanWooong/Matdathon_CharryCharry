import { runCapture } from './agents/captureAgent.js';
import { runPlanner } from './agents/plannerAgent.js';
import { runEstimator } from './agents/estimatorAgent.js';
import { runCritic } from './agents/criticAgent.js';
import { runPicker } from './agents/pickerAgent.js';
import { runCoach } from './agents/coachAgent.js';
import { recordDecision } from './agentTools.js';

// Critic이 재계획을 요구할 수 있는 최대 횟수.
const MAX_CRITIC_ROUNDS = 2;

// 데모에서 병렬 실행과 단계 전환이 눈에 보이도록 하는 최소한의 지연.
const STEP_DELAY_MS = 350;

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function mergeEstimates(actions, estimates, tasks) {
  const estimateByAction = new Map(estimates.map((e) => [e.actionId, e]));
  const taskById = new Map(tasks.map((t) => [t.id, t]));

  return actions.map((action) => {
    const estimate = estimateByAction.get(action.id);
    const task = taskById.get(action.taskId);
    return {
      ...action,
      minutes: estimate?.minutes ?? 15,
      energy: estimate?.energy ?? 'medium',
      urgency: task?.urgency ?? 1,
    };
  });
}

function makeEmitter(session, emit) {
  return (event) => {
    const entry = { ...event, at: new Date().toISOString() };
    session.trace.push(entry);
    emit(entry);
  };
}

export function toCard(session) {
  const action = session.actions.find((a) => a.id === session.currentActionId);
  if (!action) return null;

  return {
    actionId: action.id,
    title: action.title,
    taskTitle: action.taskTitle,
    minutes: action.minutes,
    energy: action.energy,
    reason: action.reason,
    demotedFrom: action.demotedFrom ?? null,
  };
}

export function buildProgress(session) {
  // 최소 모드에서 뒤로 미뤄둔(parked) 행동은 오늘 몫이 아니므로 세지 않는다.
  const todayActions = session.actions.filter((a) => a.status !== 'parked');
  return {
    done: todayActions.filter((a) => a.status === 'done').length,
    remaining: todayActions.filter((a) => a.status === 'pending').length,
    total: todayActions.length,
  };
}

// 덤프 → Capture → (Planner ∥ Estimator) → Critic 루프 → Picker → 행동 카드
export async function runPipeline(session, emit) {
  const trace = makeEmitter(session, emit);
  session.status = 'running';

  trace({ type: 'agent', agent: 'Capture', state: 'running', message: '덤프 구조화 중...' });
  const capture = runCapture({ dump: session.dump });
  session.tasks = capture.tasks;
  await delay(STEP_DELAY_MS);
  trace({
    type: 'agent',
    agent: 'Capture',
    state: 'done',
    message: capture.summary,
    detail: capture.tasks.map((t) => t.title),
  });

  if (capture.tasks.length === 0) {
    session.status = 'empty';
    trace({ type: 'error', message: '인식된 작업이 없습니다. 다시 적어주세요.' });
    return session;
  }

  let round = 0;
  let rejectedTaskIds = null;
  let merged = [];

  while (round <= MAX_CRITIC_ROUNDS) {
    trace({
      type: 'agent',
      agent: 'Planner ∥ Estimator',
      state: 'running',
      message: round === 0 ? '병렬 분해·추정 중...' : `재계획 ${round}회차 병렬 실행 중...`,
    });

    // Fan-out: 두 에이전트를 동시에 실행하고 결과를 모은다(fan-in).
    const plan = runPlanner({ tasks: session.tasks, round, rejectedTaskIds });
    const [planResult, estimateResult] = await Promise.all([
      delay(STEP_DELAY_MS).then(() => plan),
      delay(STEP_DELAY_MS).then(() => runEstimator({ actions: plan.actions })),
    ]);

    trace({
      type: 'agent',
      agent: 'Planner ∥ Estimator',
      state: 'done',
      message: `${planResult.summary} · ${estimateResult.summary}`,
      detail: planResult.actions.map((a) => a.title),
    });

    trace({ type: 'agent', agent: 'Critic', state: 'running', message: '행동 검증 중...' });
    const critic = runCritic({
      actions: planResult.actions,
      estimates: estimateResult.estimates,
    });
    await delay(STEP_DELAY_MS);

    merged = mergeEstimates(planResult.actions, estimateResult.estimates, session.tasks);

    if (critic.approved) {
      trace({ type: 'agent', agent: 'Critic', state: 'done', message: critic.summary });
      break;
    }

    session.criticRounds = round + 1;

    if (round === MAX_CRITIC_ROUNDS) {
      trace({
        type: 'agent',
        agent: 'Critic',
        state: 'done',
        message: `재계획 한도(${MAX_CRITIC_ROUNDS}회) 도달 → 현재 계획으로 진행`,
      });
      break;
    }

    trace({
      type: 'agent',
      agent: 'Critic',
      state: 'retry',
      message: critic.summary,
      detail: critic.rejections.map((r) => `"${r.title}" — ${r.reason}`),
    });

    rejectedTaskIds = critic.rejectedTaskIds;
    round += 1;
  }

  session.actions = merged;

  // 최소 모드에서는 오늘 할 일을 1개 작업으로 좁힌다.
  if (session.mode === 'minimal') {
    const topTaskId = [...session.tasks].sort((a, b) => b.urgency - a.urgency)[0]?.id;
    session.actions = session.actions.map((action) =>
      action.taskId === topTaskId ? action : { ...action, status: 'parked' }
    );
    trace({
      type: 'agent',
      agent: 'Orchestrator',
      state: 'done',
      message: '최소 모드 → 오늘은 작업 1개만 남김',
    });
  }

  await pickNext(session, trace);
  session.status = 'ready';
  return session;
}

// Picker 호출 + 결과를 세션에 반영. 결정 처리 후에도 재사용한다.
export async function pickNext(session, trace) {
  trace({ type: 'agent', agent: 'Picker', state: 'running', message: 'get_time_context() 호출...' });
  const picked = runPicker({ session });

  for (const call of picked.toolCalls) {
    trace({ type: 'tool', agent: 'Picker', name: call.name, message: `${call.name}() 완료` });
  }

  if (!picked.action) {
    session.currentActionId = null;
    session.status = 'completed';
    trace({ type: 'agent', agent: 'Picker', state: 'done', message: picked.summary });
    trace({ type: 'complete', message: '오늘 할 행동을 모두 비웠습니다.' });
    return null;
  }

  picked.action.reason = picked.reason;
  session.currentActionId = picked.action.id;

  trace({
    type: 'agent',
    agent: 'Picker',
    state: 'done',
    message: `${picked.summary} — ${picked.reason}`,
  });
  trace({ type: 'card', card: toCard(session), progress: buildProgress(session) });

  return picked.action;
}

// 사용자의 반응에 따라 Coach로 라우팅하거나 바로 다음 행동을 고른다.
export async function applyDecision(session, decision) {
  const trace = makeEmitter(session, () => {});
  const action = session.actions.find((a) => a.id === session.currentActionId);

  if (!action) {
    return { card: null, giveUp: false };
  }

  recordDecision(session, { actionId: action.id, decision });

  if (decision === 'done') {
    action.status = 'done';
    session.skipStreak = 0;
  } else if (decision === 'later') {
    // 같은 작업의 뒤로 미룬다. 순서를 뒤집어 다른 작업이 먼저 오게 한다.
    action.order += 100;
    session.skipStreak = 0;
  } else if (decision === 'skip') {
    session.skipStreak += 1;
    action.status = 'skipped';

    const coached = runCoach({ session, action });
    trace({ type: 'agent', agent: 'Coach', state: 'done', message: coached.summary });

    if (coached.giveUp) {
      session.giveUpSuggested = true;
      session.currentActionId = null;
      return { card: null, giveUp: true, message: coached.message };
    }

    coached.action.reason = '하기 싫을 땐 30초짜리부터. 이건 거절할 이유가 없습니다.';
    session.actions.push(coached.action);
    session.currentActionId = coached.action.id;

    return { card: toCard(session), giveUp: false };
  }

  await pickNext(session, trace);
  return { card: toCard(session), giveUp: false };
}
