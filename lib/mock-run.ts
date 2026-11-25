// 분석 실행 한 번의 기록 예시(ERD analysis_runs: 규칙 버전, AI 제공사·모델, 지시문 버전, 호출별 시간).
// 실제 값은 엔진 결과에서 오고, 여기 값은 화면 모양을 보이기 위한 가짜 값이다.
export interface AiCall {
  step: string;
  seconds: number;
}

export interface AnalysisRunInfo {
  startedAt: string;
  ruleVersion: string;
  provider: string;
  model: string;
  promptVersion: string;
  calls: AiCall[];
}

export const exampleRun: AnalysisRunInfo = {
  startedAt: "2026-11-25 14:02",
  ruleVersion: "0.1.0",
  provider: "예시 제공사",
  model: "예시 모델",
  promptVersion: "0.4.0",
  calls: [
    { step: "요구 읽기", seconds: 7.4 },
    { step: "시험 읽기", seconds: 13.1 },
    { step: "짝 맞추기", seconds: 6.5 },
    { step: "설명", seconds: 7.2 },
  ],
};
