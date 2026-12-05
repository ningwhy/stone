import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import { PACING, isSpeed, locatorVisibleMs } from '../src/pacing.ts';

test('节奏表：脚程与转场数值集中在一处且合法', () => {
  for (const [key, value] of Object.entries(PACING)) {
    if (typeof value === 'number') {
      assert.ok(Number.isFinite(value) && value > 0, `${key} 必须是有限正数，实际 ${value}`);
    }
  }
  assert.deepEqual([...PACING.speeds], [0.5, 1, 2]);
  assert.equal(PACING.defaultSpeed, 1);
  assert.ok(isSpeed(PACING.defaultSpeed));
  assert.equal(isSpeed(1.5), false, '设置里没有 1.5 档');
  assert.equal(isSpeed(NaN), false);
});

test('转场可见时长守住「一闪而过」门禁', () => {
  // scene-locator.mjs 不变量 9 要求墙钟 ≥2.6s；这里从同一张表算一次，
  // 改表的人当场就能看到会不会把浏览器门禁弄红。
  assert.ok(locatorVisibleMs >= 2600, `转场可见 ${locatorVisibleMs}ms 不得低于 2600ms`);
  assert.ok(Math.abs(locatorVisibleMs - 50 / 0.024 - 900) < 1, '转场时长必须随表里的 step/hold 联动');
  assert.ok(PACING.locatorHoldMsReduced >= PACING.locatorHoldMs, 'reduced-motion 的终点停留不能更短');
});

test('脚程与转场只在表里同居，运行时不绑在一起', () => {
  const app = readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8');
  const engine = readFileSync(new URL('../src/engine.ts', import.meta.url), 'utf8');
  const locatorEffect = app.slice(app.indexOf('if(locator.progress>=1)'), app.indexOf('const skipLocator'));
  assert.ok(locatorEffect.length > 100, '应能定位到转场推进那段代码');
  assert.ok(!/locatorStep[^;\n]*state\.speed/.test(locatorEffect), '转场步进不得乘人物速度');
  assert.ok(!/progress[^;\n]*\*[^;\n]*state\.speed/.test(locatorEffect), '转场 progress 不得被速度缩放');
  assert.ok(!/\b3\.8\b/.test(engine), '行走速率只能来自 PACING.walkRate');
  assert.ok(!/\[\.5,1,2\]/.test(engine), '速度档只能来自 isSpeed / PACING.speeds');
  assert.ok(!/\.025\s*\*\s*state\.speed/.test(app), 'travel 步进只能来自 PACING.travelStep');
  assert.ok(!/reducedMotion\?\s*1100\s*:\s*900/.test(app), '转场停留只能来自 PACING');
});
