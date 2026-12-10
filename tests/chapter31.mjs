/** 第31回的定向验收：撕扇子作千金一笑　因麒麟伏白首双星。
 *
 *  与 tests/chapter30.mjs 同一模式：逐段推进、场景与设计一致、
 *  封底与「下一回有没有上线」相称（共享 tests/lib/backcover.mjs，
 *  随回目自动变化）、目录搜索命中本回、以及全部节点正文逐字出自底本。
 *
 *  本回新出场：无。晴雯、翠缕、碧痕、秋纹、麝月、佳蕙、湘云皆已登记在册。
 *  本回新地图：无。复用怡红院（yihong）、贾母院（dinner）、蔷薇架（qiangwei）。
 */
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {existsSync,readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {dismissPickup, dismissLeaf, clickSkipIfShown, clickForwardIfShown} from './lib/pickup.mjs';
import {seekSection} from './lib/toc.mjs';
import {assertBackCover, assertNodeLabel, assertFoldedBackIsNotAPassThrough, bookEnds} from './lib/backcover.mjs';

const story=JSON.parse(readFileSync('design/chapter31-story.json','utf8'));
const sections=JSON.parse(readFileSync('design/chapter31-sections.json','utf8'));
const chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||(existsSync(chrome)?chrome:undefined)});
const context=await browser.newContext({viewport:{width:1440,height:900},reducedMotion:'reduce'});
const page=await context.newPage(),errors=[];
page.on('pageerror',e=>errors.push(e.message));
page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
mkdirSync('artifacts',{recursive:true});

const node=()=>page.locator('.node-label').textContent();
const currentScene=()=>page.locator('.game-map').getAttribute('data-scene-ready');

/** 把 Phaser 舞台原样存成位图。
 *
 *  ★ `page.screenshot()` 在这台无头 Chrome 上会把 Phaser 的 Canvas 渲染器冲淡：
 *    画布上明明有 Q 版人物（canvas 导出像素 (192,182,150)），页面截图同一坐标
 *    却只剩背景 (244,240,221)。所以**页面截图不能当舞台画面的证据**，
 *    要看舞台就导画布。页面截图只用来留 UI 外壳（顶栏、对话框、立绘）。
 */
async function stageShot(file){
  const dataUrl=await page.evaluate(()=>window.__mapScene?.game?.canvas?.toDataURL('image/png')??'');
  if(dataUrl.startsWith('data:image')){
    writeFileSync(file,Buffer.from(dataUrl.split(',')[1],'base64'));
    return true;
  }
  return false;
}

async function reading(){
  await dismissPickup(page);
  await page.locator('.loading-screen').waitFor({state:'detached',timeout:30000});
  for(let i=0;i<4;i++){
    await clickSkipIfShown(page);
  }
  await page.waitForFunction(()=>!!document.querySelector('.dialogue-text')?.textContent?.trim(),undefined,{timeout:30000});
  await page.locator('.game-map[data-scene-ready]').waitFor({timeout:30000});
  await dismissLeaf(page,false);
}

async function step(keepLeaf=false){
  await dismissPickup(page);
  const before=await node();
  await dismissLeaf(page,false,true);
  for(let i=0;i<3;i++){
    await clickSkipIfShown(page);
  }
  await dismissLeaf(page,false,true);
  if(!await clickForwardIfShown(page))return before;
  await page.waitForFunction(id=>document.querySelector('.node-label')?.textContent!==id,before,{timeout:20000});
  await page.waitForTimeout(150);
  if(!keepLeaf)await dismissLeaf(page,false,true);
  await dismissPickup(page);
  return await node();
}

try{
  await page.goto(process.env.TEST_URL??'http://127.0.0.1:5173');
  await page.locator('.loading-screen').waitFor({state:'detached',timeout:30000});
  await page.waitForFunction(()=>!!document.querySelector('.dialogue-text')?.textContent?.trim(),undefined,{timeout:60000});
  await page.evaluate(()=>localStorage.clear());
  await page.reload();
  await reading();
  await dismissLeaf(page,false,true);

  // ---- 一、逐段推进 ----
  const scenes=new Set();
  const nodesOf=id=>story.filter(n=>n.chapter===id).length;
  for(const section of sections){
    await seekSection(page,section.id);
    await reading();
    await dismissLeaf(page,false,true);
    const landed=await node();
    assert.equal(landed,section.start,`${section.id} must land on ${section.start}, got ${landed}`);
    const scene=await currentScene();
    assert.equal(scene,section.scene,`${section.id} must be staged in ${section.scene}, got ${scene}`);
    scenes.add(scene);
    // 走两步再取舞台：show 动作挂在节点上，直接跳段会跳过上一节点的 show，
    // 那样拍到的舞台上的人是不齐的，不是读者看到的样子。
    for(let i=0;i<Math.min(2,nodesOf(section.id)-1);i++)await step();
    await page.waitForTimeout(400);
    await stageShot(`artifacts/c31-${section.id}-stage.png`);
    await page.screenshot({path:`artifacts/c31-${section.id}.png`,fullPage:true});
  }
  console.log('stages:',[...scenes].sort().join(' / '));
  for(const stage of ["dinner", "qiangwei", "yihong"]){
    assert.ok(scenes.has(stage),`the ${stage} stage must be reachable`);
  }
  assert.equal(scenes.size,3,'all chapter-31 stages must be reachable');

  // ---- 二、段内连贯 ----
  const STAGES=["dinner", "qiangwei", "yihong"];
  for(const section of sections){
    await seekSection(page,section.id);
    await reading();
    await dismissLeaf(page,false,true);
    const start=await node();
    let walked=0;
    for(let i=0;i<6;i++){
      const prev=await node();
      const now=await step();
      if(now===start||now===prev)break;
      walked++;
    }
    assert.ok(walked>0,`${section.id} must let the reader walk forward`);
    const after=await currentScene();
    assert.ok(STAGES.includes(after),`${section.id} walked into an unexpected stage ${after}`);
  }

  // ---- 三、目录搜索 ----
  // 「撕扇」只出现在第 31 回（回目段名「怡红院 · 撕扇千金一笑」），
  // 命中的必须都是本回段落。
  await page.getByRole('button',{name:'打开目录'}).click();
  await page.locator('.toc-body').waitFor({timeout:20000});
  await page.getByRole('searchbox',{name:'搜索剧情段落'}).fill('撕扇');
  await page.waitForTimeout(200);
  const hitIds=await page.locator('.toc-card').evaluateAll(cards=>cards.map(c=>c.getAttribute('data-section')));
  assert.ok(hitIds.length>0&&hitIds.every(id=>String(id).startsWith('c31-')),`searching a chapter-31 phrase must land inside c31-*, got ${hitIds.join(',')}`);
  await page.getByRole('button',{name:'关闭弹窗'}).click();
  await page.locator('dialog[open]').waitFor({state:'detached',timeout:20000});

  // ---- 四、封底与下一回相称 ----
  const {lastNode,beforeLast}=bookEnds(31);
  await seekSection(page,'c31-tuxue');
  await reading();
  await dismissLeaf(page,false,true);
  await page.evaluate(id=>window.__mapScene.engine.seek(id),beforeLast);
  await page.waitForFunction(id=>document.querySelector('.node-label')?.textContent===id,beforeLast,{timeout:20000});
  await page.waitForTimeout(300);
  const arrived=await step(true);
  assert.ok(arrived===lastNode||arrived==='终幕',`book 31 must end on ${lastNode}, got ${arrived}`);
  await assertNodeLabel(page,lastNode);
  await assertBackCover(page,31);
  await assertFoldedBackIsNotAPassThrough(page,31);
  await dismissLeaf(page,false,true);
  await stageShot('artifacts/c31-back-cover-stage.png');
  await page.screenshot({path:'artifacts/c31-back-cover.png',fullPage:true});

  // ---- 五、正文逐字出自底本 ----
  const source=readFileSync('docs/chapter31-source.txt','utf8');
  const strip=s=>s.replace(/[\s　]/g,'');
  const stripMarks=s=>s.replace(/[「」『』“”‘’"'《》〈〉（）()·．.，,。：:；;！!？?、—…～~`]/g,'');
  const hay=stripMarks(strip(source));
  let mismatched=0;
  for(const n of story){
    const needle=stripMarks(strip(n.text));
    if(!hay.includes(needle))mismatched++;
  }
  assert.equal(mismatched,0,`${mismatched} nodes carry text not in the source`);

  assert.equal(errors.length,0,JSON.stringify(errors));
  console.log(`Passed: chapter 31 — ${sections.length} sections walked, ${story.length} nodes, ${scenes.size} stages, TOC search, back cover correct, all node text verbatim.`);
}catch(e){
  console.error('Browser errors:',errors);
  console.error((await page.locator('body').innerText()).slice(0,3000));
  await page.screenshot({path:'artifacts/c31-failure.png',fullPage:true});
  throw e;
}finally{
  await context.close();
  await browser.close();
}
