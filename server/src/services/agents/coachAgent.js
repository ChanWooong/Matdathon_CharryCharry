import { createId } from '../sessionStore.js';

// 3번 연속 거부하면 오늘은 접자고 제안한다.
const GIVE_UP_THRESHOLD = 3;

const DEMOTIONS = [
  { pattern: /(쓰기|적기|작성)/, title: (a) => `${a.taskTitle} 파일 열고 제목만 적기` },
  { pattern: /(읽기|공부|학습)/, title: () => '첫 문단만 읽기' },
  { pattern: /(전화|연락|보내기)/, title: () => '연락처만 찾아두기' },
  { pattern: /(운동|걷기|채우기|스트레칭)/, title: () => '운동복만 꺼내놓기' },
  { pattern: /(치우기|청소|정리|설거지)/, title: () => '눈앞의 물건 1개만 제자리에 놓기' },
  { pattern: /(담기|결제|주문|구매)/, title: () => '살 것 1개만 적기' },
  { pattern: /(수정|구현|코드|배포|고치기)/, title: () => '파일만 열어두기' },
];

function demoteTitle(action) {
  // 이미 한 번 강등된 행동이면 더 낮출 곳이 없으므로 준비 동작만 남긴다.
  if (action.demotedFrom) return `${action.taskTitle} 화면만 켜두기`;

  const rule = DEMOTIONS.find((d) => d.pattern.test(action.title));
  if (rule) return rule.title(action);
  return `${action.taskTitle} 관련 물건 1개만 꺼내두기`;
}

// "하기싫음"을 받으면 30초짜리 최소 행동으로 강등한다.
export function runCoach({ session, action }) {
  if (session.skipStreak >= GIVE_UP_THRESHOLD) {
    return {
      action: null,
      giveUp: true,
      message: '오늘은 여기까지 해도 괜찮습니다. 내일 다시 시작하죠.',
      summary: `${session.skipStreak}회 거부 → 오늘 포기 제안`,
    };
  }

  const demoted = {
    id: createId('act'),
    taskId: action.taskId,
    taskTitle: action.taskTitle,
    title: demoteTitle(action),
    order: action.order - 0.5,
    status: 'pending',
    minutes: 1,
    energy: 'low',
    urgency: action.urgency,
    demotedFrom: action.title,
  };

  return {
    action: demoted,
    giveUp: false,
    summary: `"${action.title}" → 30초짜리로 강등`,
  };
}
