/** 第33回的定向验收：手足耽耽小动唇舌　不肖种种大承笞挞。
 *
 *  与 tests/chapter32.mjs 同一模式：逐段推进、场景与设计一致、
 *  封底与「下一回有没有上线」相称（共享 tests/lib/backcover.mjs，
 *  随回目自动变化）、目录搜索命中本回、以及全部节点正文逐字出自底本。
 *
 *  另外带两条第 32 回加的断言：
 *  - 「零出画」：镜头跟着 focus 走，在场的人必须还在画面里；
 *  - 「在场名单」：按整段累计核对，全段都在场的人必须与底本一致。
 *
 *  本回新出场：忠顺府长史官 changshi、老姆姆 laomumu（其余人物皆已在册）。
 *  本回新地图：jiazheng_study（贾政外书房）；复用 wang / dinner / yihong。
 */
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {existsSync,readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {dismissPickup, dismissLeaf, clickSkipIfShown, clickForwardIfShown} from './lib/pickup.mjs';
import {seekSection} from './lib/toc.mjs';
import {assertBackCover, assertNodeLabel, assertFoldedBackIsNotAPassThrough, bookEnds} from './lib/backcover.mjs';

const story=JSON.parse(readFileSync('design/chapter33-story.json','utf8'));
const sections=JSON.parse(readFileSync('design/chapter33-sections.json','utf8'));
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
    await stageShot(`artifacts/c33-${section.id}-stage.png`);
    await page.screenshot({path:`artifacts/c33-${section.id}.png`,fullPage:true});
  }
  console.log('stages:',[...scenes].sort().join(' / '));
  for(const stage of ["dinner", "jiazheng_study", "wang", "yihong"]){
    assert.ok(scenes.has(stage),`the ${stage} stage must be reachable`);
  }
  assert.equal(scenes.size,4,'all chapter-33 stages must be reachable');

  // ---- 二、段内连贯 ----
  const STAGES=["dinner", "jiazheng_study", "wang", "yihong"];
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
  // 「长史官」全库只在第 33 回的段落标题里出现，命中的必须都是本回段落。
  await page.getByRole('button',{name:'打开目录'}).click();
  await page.locator('.toc-body').waitFor({timeout:20000});
  await page.getByRole('searchbox',{name:'搜索剧情段落'}).fill('长史官');
  await page.waitForTimeout(200);
  const hitIds=await page.locator('.toc-card').evaluateAll(cards=>cards.map(c=>c.getAttribute('data-section')));
  assert.ok(hitIds.length>0&&hitIds.every(id=>String(id).startsWith('c33-')),`searching a chapter-33 phrase must land inside c33-*, got ${hitIds.join(',')}`);
  await page.getByRole('button',{name:'关闭弹窗'}).click();
  await page.locator('dialog[open]').waitFor({state:'detached',timeout:20000});

  // ---- 四、封底与下一回相称 ----
  const {lastNode,beforeLast}=bookEnds(33);
  await seekSection(page,'c33-xiiren-men');
  await reading();
  await dismissLeaf(page,false,true);
  await page.evaluate(id=>window.__mapScene.engine.seek(id),beforeLast);
  await page.waitForFunction(id=>document.querySelector('.node-label')?.textContent===id,beforeLast,{timeout:20000});
  await page.waitForTimeout(300);
  const arrived=await step(true);
  assert.ok(arrived===lastNode||arrived==='终幕',`book 33 must end on ${lastNode}, got ${arrived}`);
  await assertNodeLabel(page,lastNode);
  await assertBackCover(page,33);
  await assertFoldedBackIsNotAPassThrough(page,33);
  await dismissLeaf(page,false,true);
  await stageShot('artifacts/c33-back-cover-stage.png');
  await page.screenshot({path:'artifacts/c33-back-cover.png',fullPage:true});

  // ---- 五、镜头不丢人、在场名单合底本 ----
  const STAGE_OUT=[];
  // 在场名单按**段**记：每一段里登台过的角色（整段取并集）。依据底本逐段点名：
  // 长史官段含传话人（C33-009 出来报「忠顺亲王府里有人来」）；贾环段含宝玉
  // （C33-023 贾政「回头命宝玉不许动」，宝玉留在书房直到 035 才走到厅上）；
  // 王夫人段到 056 止，057「忽听丫鬟来说：老太太来了」归入贾母段；
  // 贾母段与抬春凳段里宝玉、凤姐、迎春、李纨都在屋里守着（底本 067、071-073）；
  // 贾母房（074-080）里陆续有传话人、贾母、王夫人、宝玉、贾政五人；
  // 081「薛姨妈同宝钗、香菱、袭人、史湘云也都在这里」——前段四人仍在场。
  const CAST_EXPECT={
    'c33-kuiyin':['wang','baoyu','baochai'],
    'c33-zhuangjian':['baoyu','zheng'],
    'c33-qiguan':['zheng','changshi','baoyu','messenger'],
    'c33-jiahuan':['zheng','baoyu','jia_huan'],
    'c33-liumu':['baoyu','laomumu'],
    'c33-dafu':['baoyu','zheng'],
    'c33-wangfu-lai':['wang','zheng','baoyu','feng','yingchun','liwan'],
    'c33-jiamu-lai':['zheng','wang','baoyu','feng','yingchun','liwan','grandmother','maid'],
    'c33-tai-deng':['zheng','wang','baoyu','feng','yingchun','liwan','grandmother'],
    'c33-jiamu-fang':['messenger','grandmother','wang','baoyu','zheng'],
    'c33-xiiren':['messenger','grandmother','wang','baoyu','xueyima','baochai','xiangling','xiren','shi_xiangyun'],
    'c33-xiiren-men':['xiren','ming_yan','baoyu'],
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
      // 下一步可能带着整段长路（王夫人自院门冲到书房、贾母从外院走到书房，
      // 要走十几格）。镜头会跟着走路的人走，走的半途其余人本就不必都在框里；
      // 「零出画」量的是**落定后的舞台**，所以先跳过移动、等镜头站稳再读下一格。
      if(i<n-1){await step();await clickSkipIfShown(page,3);await page.waitForTimeout(150);}
    }
    // 在场名单按**段**核对（并集见上）：传话人说完就退场、宝玉挨打后被抬走，段内必有
    // 若干节点不在场，那是底本写明的离场。但「全段都在场的人」必须与底本一致。
    const want=new Set(CAST_EXPECT[section.id]??[]);
    for(const id of seen)if(!want.has(id))CAST_PROBLEMS.push(`${section.id}: ${id} 这一段登了台，但名单里没有他`);
    for(const id of want)if(!seen.has(id))CAST_PROBLEMS.push(`${section.id}: ${id} 该在场却全程不在`);
  }
  assert.deepEqual(STAGE_OUT,[],`有在场角色掉出镜头画面：\n${STAGE_OUT.join('\n')}`);
  assert.deepEqual(CAST_PROBLEMS,[],`在场名单与底本不符：\n${CAST_PROBLEMS.join('\n')}`);

  // ---- 六、正文逐字出自底本 ----
  const source=readFileSync('docs/chapter33-source.txt','utf8');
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
  console.log(`Passed: chapter 33 — ${sections.length} sections walked, ${story.length} nodes, ${scenes.size} stages, TOC search, back cover correct, no one off-camera, cast matches the source, all node text verbatim.`);
}catch(e){
  console.error('Browser errors:',errors);
  console.error((await page.locator('body').innerText()).slice(0,3000));
  await page.screenshot({path:'artifacts/c33-failure.png',fullPage:true});
  throw e;
}finally{
  await context.close();
  await browser.close();
}
