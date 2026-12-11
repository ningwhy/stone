/** 第32回的定向验收：诉肺腑心迷活宝玉　含耻辱情烈死金钏。
 *
 *  与 tests/chapter31.mjs 同一模式：逐段推进、场景与设计一致、
 *  封底与「下一回有没有上线」相称（共享 tests/lib/backcover.mjs，
 *  随回目自动变化）、目录搜索命中本回、以及全部节点正文逐字出自底本。
 *
 *  本回新出场：无。宝玉、湘云、袭人、黛玉、宝钗、王夫人、传话人皆已登记在册。
 *  本回新地图：无。复用怡红院（yihong）与王夫人院（wang）。
 */
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {existsSync,readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {dismissPickup, dismissLeaf, clickSkipIfShown, clickForwardIfShown} from './lib/pickup.mjs';
import {seekSection} from './lib/toc.mjs';
import {assertBackCover, assertNodeLabel, assertFoldedBackIsNotAPassThrough, bookEnds} from './lib/backcover.mjs';

const story=JSON.parse(readFileSync('design/chapter32-story.json','utf8'));
const sections=JSON.parse(readFileSync('design/chapter32-sections.json','utf8'));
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
 *    画布上明明有 Q 版人物，页面截图同一坐标却只剩背景。所以**页面截图不能当
 *    舞台画面的证据**，要看舞台就导画布。页面截图只用来留 UI 外壳。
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
  await page.goto(process.env.TEST_URL??'http://127.0.0.1:5188');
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
    await stageShot(`artifacts/c32-${section.id}-stage.png`);
    await page.screenshot({path:`artifacts/c32-${section.id}.png`,fullPage:true});
  }
  console.log('stages:',[...scenes].sort().join(' / '));
  for(const stage of ["wang", "yihong"]){
    assert.ok(scenes.has(stage),`the ${stage} stage must be reachable`);
  }
  assert.equal(scenes.size,2,'all chapter-32 stages must be reachable');

  // ---- 二、段内连贯 ----
  const STAGES=["wang", "yihong"];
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
  // 「投井」全库只在第 32 回出现（底本扫描确认），命中的必须都是本回段落。
  await page.getByRole('button',{name:'打开目录'}).click();
  await page.locator('.toc-body').waitFor({timeout:20000});
  await page.getByRole('searchbox',{name:'搜索剧情段落'}).fill('投井');
  await page.waitForTimeout(200);
  const hitIds=await page.locator('.toc-card').evaluateAll(cards=>cards.map(c=>c.getAttribute('data-section')));
  assert.ok(hitIds.length>0&&hitIds.every(id=>String(id).startsWith('c32-')),`searching a chapter-32 phrase must land inside c32-*, got ${hitIds.join(',')}`);
  await page.getByRole('button',{name:'关闭弹窗'}).click();
  await page.locator('dialog[open]').waitFor({state:'detached',timeout:20000});

  // ---- 四、封底与下一回相称 ----
  const {lastNode,beforeLast}=bookEnds(32);
  await seekSection(page,'c32-yige');
  await reading();
  await dismissLeaf(page,false,true);
  await page.evaluate(id=>window.__mapScene.engine.seek(id),beforeLast);
  await page.waitForFunction(id=>document.querySelector('.node-label')?.textContent===id,beforeLast,{timeout:20000});
  await page.waitForTimeout(300);
  const arrived=await step(true);
  assert.ok(arrived===lastNode||arrived==='终幕',`book 32 must end on ${lastNode}, got ${arrived}`);
  await assertNodeLabel(page,lastNode);
  await assertBackCover(page,32);
  await assertFoldedBackIsNotAPassThrough(page,32);
  await dismissLeaf(page,false,true);
  await stageShot('artifacts/c32-back-cover-stage.png');
  await page.screenshot({path:'artifacts/c32-back-cover.png',fullPage:true});

  // ---- 五、镜头不丢人 ----
  // 镜头是跟着 focus 走的：focus 落在哪个锚点，相机就取哪一格；留在远处的
  // 角色会整个掉出画面。所以每一段里**在场的人都要在画面上**。
  // 这里逐节点核对：把引擎里的角色格坐标投影到屏幕，与相机视野求交。
  // （第 32 回初版就是在这里翻车的：focus 取了 show 的落点而不是 move 的终点，
  //  王夫人院一段三个人的屏幕坐标是 1859/1974/2147，全在画布宽 1414 之外。）
  const STAGE_OUT=[];
  const CAST_EXPECT={
    'c32-qilin':['baoyu','shi_xiangyun','xiren'],
    'c32-nuange':['baoyu','shi_xiangyun','xiren'],
    'c32-jiezhi':['baoyu','shi_xiangyun','xiren'],
    'c32-xiezi':['baoyu','shi_xiangyun','xiren'],
    'c32-yucun':['baoyu','shi_xiangyun','xiren','messenger'],
    'c32-jingji':['baoyu','shi_xiangyun','xiren'],
    'c32-daiyu-xin':['baoyu','shi_xiangyun','xiren'],
    'c32-fangxin':['baoyu','daiyu','xiren'],
    'c32-cuogua':['baoyu','xiren'],
    'c32-xiren-si':['xiren','baochai'],
    'c32-baochai-yun':['xiren','baochai'],
    'c32-toujing':['xiren','baochai','messenger'],
    'c32-wangfu':['baochai','wang'],
    'c32-jieshuo':['baochai','wang'],
    'c32-yige':['baochai','baoyu','wang'],
  };
  const CAST_PROBLEMS=[];
  for(const section of sections){
    await seekSection(page,section.id);
    await reading();
    await dismissLeaf(page,false,true);
    const n=story.filter(x=>x.chapter===section.id).length;
    const seen=new Set();
    for(let i=0;i<n;i++){
      const shot=await page.evaluate(()=>{
        const ms=window.__mapScene;
        if(!ms)return null;
        const state=ms.engine.getSnapshot(),map=ms.engine.map,camera=ms.cameras.main;
        const project=p=>({x:(p.col-p.row)*map.tilewidth/2,y:(p.col+p.row+1)*map.tileheight/2});
        const view=camera.worldView,out=[],ids=[];
        for(const [id,a] of Object.entries(state.actors)){
          if(!a.visible)continue;
          ids.push(id);
          const p=project(a);
          const sx=(p.x-view.x)*camera.zoom, sy=(p.y-view.y)*camera.zoom;
          if(!(sx>=0&&sx<=camera.width&&sy>=0&&sy<=camera.height))
            out.push(`${id}@(${Math.round(a.col)},${Math.round(a.row)}) sx=${Math.round(sx)} sy=${Math.round(sy)}`);
        }
        return {node:document.querySelector('.node-label')?.textContent,focus:state.focus,out,ids};
      });
      if(shot){
        for(const id of shot.ids)seen.add(id);
        if(shot.out.length)STAGE_OUT.push(`${section.id} ${shot.node} focus=${shot.focus}: ${shot.out.join(', ')}`);
      }
      if(i<n-1)await step();
    }
    // 在场名单按**整段累计**核对：传话人说完就退场、黛玉说完就走，段内必有
    // 若干节点不在场，那是底本写明的离场，不算不符。但「全段都在场的人」
    // 必须与底本一致 —— 宝钗问「云丫头在你们家做什么呢」时，湘云若还在
    // 画面上，就是凭空的同框。
    const want=new Set(CAST_EXPECT[section.id]??[]);
    for(const id of seen)if(!want.has(id))CAST_PROBLEMS.push(`${section.id}: ${id} 全段都在场，但底本里这一段没有他`);
    for(const id of want)if(!seen.has(id))CAST_PROBLEMS.push(`${section.id}: ${id} 该在场却全程不在`);
  }
  assert.deepEqual(STAGE_OUT,[],`有在场角色掉出镜头画面：\n${STAGE_OUT.join('\n')}`);
  assert.deepEqual(CAST_PROBLEMS,[],`在场名单与底本不符：\n${CAST_PROBLEMS.join('\n')}`);

  // ---- 六、正文逐字出自底本 ----
  const source=readFileSync('docs/chapter32-source.txt','utf8');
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
  console.log(`Passed: chapter 32 — ${sections.length} sections walked, ${story.length} nodes, ${scenes.size} stages, TOC search, back cover correct, all node text verbatim.`);
}catch(e){
  console.error('Browser errors:',errors);
  console.error((await page.locator('body').innerText()).slice(0,3000));
  await page.screenshot({path:'artifacts/c32-failure.png',fullPage:true});
  throw e;
}finally{
  await context.close();
  await browser.close();
}
