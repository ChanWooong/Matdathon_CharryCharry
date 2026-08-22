import { createId } from '../sessionStore.js';

// 마감이 임박했다고 볼 신호. 앞쪽일수록 급한 것으로 본다.
const URGENCY_KEYWORDS = [
  { pattern: /(오늘|마감|급함|급해|당장|데드라인|지금)/, urgency: 3 },
  { pattern: /(내일|이번\s*주|곧)/, urgency: 2 },
  { pattern: /(다음\s*주|언젠가|나중에)/, urgency: 0 },
];

// 덩치가 큰 일일수록 착수 에너지가 많이 든다.
const HEAVY_KEYWORDS = /(보고서|기획|발표|자료|논문|정산|정리|대청소|공부|코드|개발|디버깅|배포|운동|헬스)/;
const LIGHT_KEYWORDS = /(메일|답장|연락|전화|카톡|예약|신청|장보기|주문|결제|설거지|빨래)/;

function splitDump(dump) {
  return dump
    .split(/[\n,·、]|\s{2,}/)
    .map((line) => line.replace(/^[-*•\d.\s]+/, '').trim())
    .filter((line) => line.length > 0);
}

function detectUrgency(text) {
  for (const { pattern, urgency } of URGENCY_KEYWORDS) {
    if (pattern.test(text)) return urgency;
  }
  return 1;
}

function detectEnergy(text) {
  if (HEAVY_KEYWORDS.test(text)) return 'high';
  if (LIGHT_KEYWORDS.test(text)) return 'low';
  return 'medium';
}

// 자연어 덤프를 구조화된 작업 목록으로 바꾼다.
export function runCapture({ dump }) {
  const tasks = splitDump(dump).map((title) => ({
    id: createId('task'),
    title,
    urgency: detectUrgency(title),
    energy: detectEnergy(title),
  }));

  return {
    tasks,
    summary: `${tasks.length}개 작업 인식`,
  };
}
