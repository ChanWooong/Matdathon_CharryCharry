import { createId } from '../sessionStore.js';

// 작업 유형별 물리적 행동 분해 템플릿.
// coarse는 1차 계획(추상적일 수 있음), fine은 Critic 반려 후의 재계획이다.
const PLAYBOOKS = [
  {
    pattern: /(보고서|기획|문서|자료|글|원고|논문|발표)/,
    coarse: (t) => [`${t} 작성하기`],
    fine: () => [
      '제목과 목적 한 줄 적기',
      '개요 3줄 쓰기',
      '본론 초안 쓰기',
      '읽어보고 마무리하기',
    ],
  },
  {
    pattern: /(메일|답장|연락|전화|카톡|문자)/,
    coarse: (t) => [`${t} 처리하기`],
    fine: () => ['받는 사람과 용건 한 줄 적기', '답장 3줄 쓰기', '보내기 누르기'],
  },
  {
    pattern: /(장보기|장 보기|구매|쇼핑|주문|결제)/,
    coarse: (t) => [`${t} 완료하기`],
    fine: () => ['살 것 3개 적기', '장바구니에 담기', '결제 버튼 누르기'],
  },
  {
    pattern: /(운동|헬스|러닝|산책|요가|스트레칭)/,
    coarse: (t) => [`${t} 하기`],
    fine: () => ['운동복 꺼내놓기', '10분 걷기', '20분 더 채우기'],
  },
  {
    pattern: /(청소|정리|설거지|빨래|정돈)/,
    coarse: (t) => [`${t} 하기`],
    fine: () => ['치울 곳 한 군데만 정하기', '5분 타이머 켜고 치우기', '쓰레기 버리기'],
  },
  {
    pattern: /(공부|강의|책|읽기|학습|복습)/,
    coarse: (t) => [`${t} 하기`],
    fine: () => ['자료 첫 페이지 열기', '10분 읽기', '요약 3줄 쓰기'],
  },
  {
    pattern: /(코드|개발|버그|배포|리팩터|테스트|구현)/,
    coarse: (t) => [`${t} 진행하기`],
    fine: () => ['재현 조건 한 줄 적기', '가장 작은 수정 1개만 고치기', '실행해서 확인하기'],
  },
  {
    pattern: /(예약|신청|접수|등록|제출)/,
    coarse: (t) => [`${t} 처리하기`],
    fine: () => ['필요한 정보 한 줄 적기', '사이트 열기', '제출 버튼 누르기'],
  },
];

function findPlaybook(title) {
  return PLAYBOOKS.find((playbook) => playbook.pattern.test(title)) ?? null;
}

function fallbackTitles(title, round) {
  if (round === 0) return [`${title} 끝내기`];
  return [`${title} 첫 줄만 적기`, `${title} 10분만 해보기`, `${title} 마무리하기`];
}

// round 0은 1차 계획, round 1 이상은 Critic 반려 후의 재계획이다.
export function runPlanner({ tasks, round = 0, rejectedTaskIds = null }) {
  const actions = [];

  for (const task of tasks) {
    const shouldRefine = round > 0 && (!rejectedTaskIds || rejectedTaskIds.includes(task.id));
    const playbook = findPlaybook(task.title);

    let titles;
    if (playbook) {
      titles = shouldRefine ? playbook.fine(task.title) : playbook.coarse(task.title);
    } else {
      titles = fallbackTitles(task.title, shouldRefine ? 1 : 0);
    }

    titles.forEach((title, index) => {
      actions.push({
        id: createId('act'),
        taskId: task.id,
        taskTitle: task.title,
        title,
        order: index,
        status: 'pending',
      });
    });
  }

  return {
    actions,
    summary:
      round === 0
        ? `${actions.length}개 행동으로 1차 분해`
        : `반려된 작업 재분해 → 총 ${actions.length}개 행동`,
  };
}
