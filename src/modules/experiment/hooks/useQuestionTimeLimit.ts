import { useEffect, useRef } from 'react';

/**
 * 单题后台倒计时：不渲染界面。到时回调一次；换题 / 停用时自动取消。
 */
export function useQuestionTimeLimit(options: {
  active: boolean;
  questionId: string;
  seconds: number;
  onTimeUp: (questionId: string) => void;
}): void {
  const { active, questionId, seconds, onTimeUp } = options;
  const onTimeUpRef = useRef(onTimeUp);
  onTimeUpRef.current = onTimeUp;

  useEffect(() => {
    if (!active || !questionId || seconds <= 0) return undefined;

    const handle = window.setTimeout(() => {
      onTimeUpRef.current(questionId);
    }, seconds * 1000);

    return () => window.clearTimeout(handle);
  }, [active, questionId, seconds]);
}
