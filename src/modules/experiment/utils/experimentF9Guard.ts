/** 防止 F9 连按把两题一起翻掉。同一物理连击通常在 300ms 内。 */
const F9_LOCK_MS = 700;
let lockedUntil = 0;

export function lockExperimentF9(ms = F9_LOCK_MS) {
  lockedUntil = Math.max(lockedUntil, Date.now() + ms);
}

export function isExperimentF9Locked() {
  return Date.now() < lockedUntil;
}
