/** 第32回舞台布局探针（只读，不改任何数据）。
 *
 *  目的：核实「镜头跟着 focus 走」这条规则在本回是否被满足 ——
 *  每一段里，**在场的人物是不是都还在镜头画面里**。
 *  靠肉眼看截图会误判（Canvas 渲染器 + 页面截图冲淡），所以直接读引擎状态：
 *  角色格坐标 → project() → 屏幕坐标 → 与 camera.worldView 求交。
 */
import {chromium} from 'playwright';
import {existsSync,readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {dismissPickup, dismissLeaf, clickSkipIfShown, clickForwardIfShown} from './lib/pickup.mjs';
import {seekSection} from './lib/toc.mjs';

const story=JSON.parse(readFileSync('design/chapter32-story.json','utf8'));
const sections=JSON.parse(readFileSync('design/chapter32-sections.json','utf8'));
const chrome='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||(existsSync(chrome)?chrome:undefined)});
const context=await browser.newContext({viewport:{width:1440,height:900},reducedMotion:'reduce'});
const page=await context.newPage();
mkdirSync('artifacts',{recursive:true});

const node=()=>page.locator('.node-label').textContent();

async function reading(){
  await dismissPickup(page);
  await page.locator('.loading-screen').waitFor({state:'detached',timeout:30000});
  for(let i=0;i<4;i++)await clickSkipIfShown(page);
  await page.waitForFunction(()=>!!document.querySelector('.dialogue-text')?.textContent?.trim(),undefined,{timeout:30000});
  await page.locator('.game-map[data-scene-ready]').waitFor({timeout:30000});
  await dismissLeaf(page,false);
}
async function step(){
  await dismissPickup(page);
  const before=await node();
  await dismissLeaf(page,false,true);
  for(let i=0;i<3;i++)await clickSkipIfShown(page);
  await dismissLeaf(page,false,true);
  if(!await clickForwardIfShown(page))return before;
  await page.waitForFunction(id=>document.querySelector('.node-label')?.textContent!==id,before,{timeout:20000});
  await page.waitForTimeout(150);
  await dismissLeaf(page,false,true);
  await dismissPickup(page);
  return await node();
}

/** 读引擎状态：可见角色坐标、当前 focus、相机视野、每人的屏幕位置与是否在画面内。 */
async function probe(label){
  return await page.evaluate((lbl)=>{
    const ms=window.__mapScene;
    if(!ms)return {error:'no __mapScene'};
    const engine=ms.engine, state=engine.getSnapshot(), map=engine.map;
    const camera=ms.cameras.main;
    const tw=map.tilewidth, th=map.tileheight;
    const project=(p)=>({x:(p.col-p.row)*tw/2, y:(p.col+p.row+1)*th/2});
    const view=camera.worldView;
    const visible=[];
    for(const [id,a] of Object.entries(state.actors)){
      if(!a.visible)continue;
      const p=project(a);
      const sx=(p.x-view.x)*camera.zoom, sy=(p.y-view.y)*camera.zoom;
      visible.push({id, col:a.col, row:a.row, sx:Math.round(sx), sy:Math.round(sy),
        inFrame: sx>=0 && sx<=camera.width && sy>=0 && sy<=camera.height});
    }
    const focusPoint=map.anchors[state.focus]??null;
    return {
      label:lbl, node:document.querySelector('.node-label')?.textContent,
      scene:state.sceneId, focus:state.focus,
      focusPoint:focusPoint?{...focusPoint}:null,
      zoom:camera.zoom, view:{x:Math.round(view.x),y:Math.round(view.y),w:Math.round(view.width),h:Math.round(view.height)},
      camW:camera.width, camH:camera.height,
      visible
    };
  }, label);
}

try{
  await page.goto(process.env.TEST_URL??'http://127.0.0.1:5188');
  await page.locator('.loading-screen').waitFor({state:'detached',timeout:30000});
  await page.waitForFunction(()=>!!document.querySelector('.dialogue-text')?.textContent?.trim(),undefined,{timeout:60000});
  await page.evaluate(()=>localStorage.clear());
  await page.reload();
  await reading();
  await dismissLeaf(page,false,true);

  const report=[];
  for(const section of sections){
    await seekSection(page,section.id);
    await reading();
    await dismissLeaf(page,false,true);
    const rows=[];
    const n=story.filter(x=>x.chapter===section.id).length;
    // ★ 全段覆盖，不只前几步：镜头是跟着 focus 走的，focus 在段内一变，
    //   留在远处的角色就会掉出画面。只查开头几步会漏掉段尾的出画。
    const walk=n;
    for(let i=0;i<walk;i++){
      rows.push(await probe(`${section.id}#${i}`));
      if(i<walk-1)await step();
    }
    report.push({section:section.id, scene:section.scene, rows});
  }

  // 汇总
  let totalChecked=0, totalOut=0;
  const outDetails=[];
  for(const sec of report){
    for(const r of sec.rows){
      totalChecked++;
      const out=r.visible.filter(v=>!v.inFrame);
      if(out.length){
        totalOut+=out.length;
        outDetails.push({section:sec.section, node:r.node, focus:r.focus,
          out:out.map(v=>`${v.id}@(${v.col},${v.row}) sx=${v.sx} sy=${v.sy}`)});
      }
    }
  }
  writeFileSync('artifacts/c32-layout-probe.json', JSON.stringify(report,null,1));
  console.log(`探针：检查 ${totalChecked} 个取样点，可见角色共 ${totalOut} 个落在镜头画面外`);
  for(const d of outDetails)console.log('  OUT', d.section, d.node, 'focus='+d.focus, d.out.join(', '));

  // ---- 在场名单是否与底本一致 ----
  // 「在画面上」不等于「该在那一段」。宝钗问「云丫头在你们家做什么呢」时，
  // 湘云若还在画面上，就是凭空的同框 —— 底本那时她不在怡红院。
  // 名单按**整段累计**核对：传话人说完就退场、黛玉说完就走，段内必有
  // 若干节点不在场，那是底本写明的离场，不算不符。
  const EXPECT = {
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
  const castProblems=[];
  for(const sec of report){
    const want=new Set(EXPECT[sec.section]??[]);
    const seen=new Set();
    for(const r of sec.rows)for(const v of r.visible)seen.add(v.id);
    for(const id of seen)if(!want.has(id))castProblems.push(`${sec.section}: ${id} 全段都在场，但底本里这一段没有他`);
    for(const id of want)if(!seen.has(id))castProblems.push(`${sec.section}: ${id} 该在场却全程不在`);
  }
  console.log(`在场名单：${castProblems.length} 处与底本不符`);
  for(const c of castProblems.slice(0,40))console.log('  CAST', c);
}finally{
  await context.close();
  await browser.close();
}
