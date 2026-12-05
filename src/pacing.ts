/** 演出节奏：把「人物走多快」和「转场交代多久」放在一处，以后要调就一起调。
 *
 *  ★ 集中 ≠ 重新绑在一起。读者在设置里调的是**脚程**（speeds / walkRate /
 *  travelStep）；大地图定位转场是交代「这段戏在哪儿」，有自己的节奏
 *  （locatorStep / locatorHoldMs）。曾经把 locator 的 progress 乘上 speed，
 *  读者开 2 倍速想让脚程快，方位示意却被砍掉一半，地名还没读完就没了
 *  ——那正是「大地图一闪而过」的根因之一，门禁见 tests/scene-locator.mjs
 *  的不变量 9。要改转场时长请改这里的 locator*，不要把它乘回 speed。
 */
export const PACING = {
  /** 所有 progress 推进共用的节拍（毫秒）。 */
  tickMs: 50,

  /** 脚程：人物在地图上每帧推进的距离系数，见 engine.tick。 */
  walkRate: 3.8,
  /** 读者可选的三档速度；设置面板与存档校验共用同一份。 */
  speeds: [0.5, 1, 2] as readonly number[],
  /** 默认速度档。 */
  defaultSpeed: 1,
  /** 荣国府内沿路走（travel）：每跳推进 travelStep × 当前速度档。 */
  travelStep: 0.025,

  /** 大地图定位转场：每跳推进 step，约 2.1 秒到终点。 */
  locatorStep: 0.024,
  /** prefers-reduced-motion 时直接跳到终点。 */
  locatorStepReduced: 0.12,
  /** 到终点后停一拍，让终点高亮与地名能被看清。 */
  locatorHoldMs: 900,
  locatorHoldMsReduced: 1100,
} as const;

/** 速度档合法性：设置与旧存档校验共用，避免两处各写一份 [.5,1,2]。 */
export function isSpeed(value: number): boolean {
  return PACING.speeds.includes(value);
}

/** 转场从挂载到收起的近似可见时长，供门禁与文档引用（实测约 3 秒）。 */
export const locatorVisibleMs = PACING.tickMs / PACING.locatorStep + PACING.locatorHoldMs;
