// 모든 에이전트가 함께 읽고 쓰는 공유 세션 상태.
// 해커톤 데모용 인메모리 저장소이며, 배포 시 Azure Table Storage로 교체할 지점이다.
const sessions = new Map();

let sequence = 0;

function nextId(prefix) {
  sequence += 1;
  return `${prefix}_${Date.now().toString(36)}_${sequence}`;
}

export function createSession({ dump, mode }) {
  const session = {
    id: nextId('ses'),
    dump,
    mode,
    status: 'pending',
    tasks: [],
    actions: [],
    history: [],
    trace: [],
    currentActionId: null,
    skipStreak: 0,
    criticRounds: 0,
    giveUpSuggested: false,
    createdAt: new Date().toISOString(),
  };

  sessions.set(session.id, session);
  return session;
}

export function getSession(sessionId) {
  return sessions.get(sessionId) ?? null;
}

export function createId(prefix) {
  return nextId(prefix);
}
