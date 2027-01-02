import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';
import Phaser from 'phaser';
import { MapScene } from './MapScene.ts';
import { SAVE_KEY, StoryEngine } from './engine.ts';
import { cast, story, chapters, bookNames } from './story.ts';
import type { ActorId } from './story.ts';
import { JourneyMap } from './JourneyMap.tsx';
import { Portrait } from './Portrait.tsx';
import { Toc } from './Toc.tsx';
import { LoadingScreen, RotateHint, SceneLoadingCard } from './LoadingScreen.tsx';
import { ChapterBackCover, ChapterCover } from './Leaves.tsx';
import { chapterLeaf, leafTrigger } from './leaves.ts';
import { prefetchCast, prefetchUpcoming } from './prefetch.ts';
import { WorldMap, worldLocations, travelRoute, worldLocationFor, levelForScene, levelTabName } from './WorldMap.tsx';
import type { Travel } from './WorldMap.tsx';
import { SceneLocator } from './SceneLocator.tsx';
import type { Locator } from './SceneLocator.tsx';
import { placeOf } from './scenePlaces.ts';
import { actionNarration } from './narration.ts';
import { emotionOf } from './emotion.ts';
import { audio } from './audio.ts';
import { cards, cardsByBook, loadStored, saveStored, sceneIndex, bondCards, tokenCards, unlockedCards } from './collection.ts';
import type { CardDef } from './collection.ts';
import { ledgerEntries, loadStoredLedger, saveStoredLedger, unlockedLedger, ledgerActors, ledgerFor, ledgerItemTraces, ledgerPortrait, ledgerEntryArt, modeNames, categoryNames } from './ledger.ts';
import type { LedgerEntry } from './ledger.ts';
import { personCard, itemCard } from './cardPreview.ts';
import type { CardPreview as CardPreviewData } from './cardPreview.ts';
import { CardPreview } from './CardPreview.tsx';
import { artImage } from './art.ts';
import { cnNumber } from './cnNumber.ts';
import { PACING } from './pacing.ts';

type Modal = 'history'|'settings'|'source'|'atlas'|'cast'|'toc'|ActorId|null;
/** 大地图定位转场的开关。只存「off」，缺省即开启，老存档不受影响。 */
const LOCATOR_KEY='honglou.scene-locator';

/** 回数写成中文数字：二十二、二十五、三十、一百零三。
 *
 *  面板标题上的「前 N 回」要跟着实际回数走。这句话曾经是用一张查表算的，
 *  查表有个上限：上限一满就得回去加一条，加漏了标题上就露出阿拉伯数字
 *  （写着「前22回 · 人物图鉴」）。回数会一直往上加，所以这里按位算，
 *  不设上限。实现在 src/cnNumber.ts，有单元测试钉住。 */
function LedgerRow({entry,got,label}:{entry:LedgerEntry;got:boolean;label:string}) {
  const seal=bookNames[entry.book]??`第${entry.book}回`;
  // 器物账挂器物图，人物账挂那个被转手的人的立绘——账簿里人也得有脸。
  const art=ledgerEntryArt(entry);
  return <article className={`ledger-row mode-${entry.mode} ${got?'unlocked':'locked'}`} aria-label={got?label:'未入账的一笔'}>
    {got?<>
      <span className={`ledger-mode ${entry.mode}`}>{modeNames[entry.mode]}</span>
      {art?<CardArt src={entry.art??artImage(art)} alt={`${entry.what}的货品图`} size="ledger" fit={entry.category==='person'?'contain':'cover'}/>:<span className="ledger-thumb-empty" aria-hidden="true"/>}
      <div className="ledger-main">
        <strong>{entry.what}</strong>
        <small className="ledger-flow">{label}{entry.amount!=null?` · ${entry.amount} 两`:''}</small>
        <p className="ledger-circ" title={entry.circumstance}>{entry.circumstance}</p>
      </div>
      <span className="card-seal">{seal}</span>
    </>:<><span className="ledger-mode muted">？</span><span className="ledger-thumb-empty" aria-hidden="true"/><div className="ledger-main"><strong>？？？</strong><small>读到这一笔的剧情后入账</small></div></>}
  </article>;
}
/** 册页的统一卡格：画框缩略图 + 卡面 + 落款，四种卡共用一个骨架，
 * 解锁与否只换内容不换尺寸——列表不再「大的大小的小」。
 * 缩略图按可见性才加载：册页一次 36 张大图同屏解码会把页面卡死。 */
function CardArt({src,alt,size='card',fit='cover'}:{src:string;alt:string;size?:'card'|'ledger';fit?:'cover'|'contain'}) {
  const ref=useRef<HTMLImageElement>(null);
  const [visible,setVisible]=useState(false);
  const [loaded,setLoaded]=useState(false);
  useEffect(()=>{
    const node=ref.current;if(!node)return;
    // The album lives inside a scrolling dialog. `loading=lazy` alone is not
    // enough there, because the whole panel is laid out at once, so the image
    // is only fetched once its frame actually reaches the viewport.
    if(!('IntersectionObserver' in window)){setVisible(true);return;}
    const observer=new IntersectionObserver(entries=>{
      for(const entry of entries)if(entry.isIntersecting){setVisible(true);observer.disconnect();}
    },{root:node.closest('dialog')??null,rootMargin:'300px 0px'});
    observer.observe(node);
    return()=>observer.disconnect();
  },[]);
  return <span className={`card-thumb ${size}`} ref={ref}>
    {visible?<img className={`card-art ${loaded?'is-loaded':''} ${fit==='contain'?'fit-contain':''}`} src={src} alt={alt} decoding="async" onLoad={()=>setLoaded(true)}/>:<span className="card-art-placeholder" aria-hidden="true"/>}
  </span>;

}

/** 册页的卡片：贴图就是卡片本身。
 *  原来是把画缩成 140px 的小图框、再在下面另接一块文字卡面——两块各带边框，
 * 画面就碎成上下两截，图也小得看不清。现在图铺满整张卡，文字以浮层压在下缘，
 * 卡片只有一层框，像一张真正的画片。 */
function CardTile({card,got}:{card:CardDef;got:boolean}) {
  const seal=card.kind==='line'||card.kind==='token'?(card.attribution??''):(bookNames[card.book]??`第${card.book}回`);
  // 卡名为落款：地志/信物卡的名字已经压在画上了，框外不再重复；
  // 金句卡与归属卡的卡面只画引文或「谁→谁」，没有名字，名字必须落到框外落款。
  const kindLabel=({place:'地志卡',line:'金句卡',token:'信物卡',bond:'归属卡'})[card.kind];
  const showNameInFooter=card.kind==='bond'||card.kind==='line';
  // 落款补卡面上没有的信息：信物与归属给出原文依据。
  const origin=(card.kind==='token'||card.kind==='bond')&&card.source?`原文：${card.source}`:'';
  // 归属卡的附注有 41~72 字，压在画上要占掉半张卡、字还得缩到看不清。
  // 挪到框外落款里：画上只留「谁 → 谁」这一层关系，文字说明交给框外。
  const note=card.kind==='bond'&&card.bond?card.bond.note:'';
  return <article className={`card-item ${card.kind} ${got?'unlocked':'locked'}`} aria-label={got?card.name:'未解锁的卡片'}>
    <div className="card-face">
      {got&&card.image?<CardArt src={card.image} alt={card.name}/>:<span className="card-blank"><span className="card-mark">？</span></span>}
      {got?<>
        {card.kind==='line'&&<p className="card-quote">{card.quote}</p>}
        {card.kind==='token'&&<>
          <strong className="card-name">{card.name}</strong>
          {card.quote&&<p className="card-scroll">{card.quote.split('\n').map((line,i)=><span key={i}>{line}</span>)}</p>}
          <small className="card-subtitle">{card.subtitle}</small>
        </>}
        {card.kind==='bond'&&card.bond&&<>
          <span className={`bond-mode ${card.bond.mode}`}>{({granted:'赏给',sold:'买卖',taken:'被夺'})[card.bond.mode]}</span>
          <div className="bond-row">
            <span className="bond-side">{card.bond.from}</span>
            <span className="bond-arrow" aria-hidden="true">→</span>
            <span className="bond-side">{card.bond.to}</span>
          </div>
        </>}
        {card.kind==='place'&&<>
          <strong className="card-name">{card.name}</strong>
          <small className="card-subtitle">{card.subtitle}</small>
        </>}
      </>:<small className="card-hint">读到对应剧情后入册</small>}
    </div>
    {/* 印章移到框外：压在画上会盖住浮层里的字，看着像一块补丁。 */}
    <footer>{got?<>
      <span className="card-meta">
        {showNameInFooter&&<><strong>{card.name}</strong> <small>{kindLabel}</small></>}
        {!showNameInFooter&&<small>{kindLabel}</small>}
        {note&&<small className="card-note">{note}</small>}
        {origin&&<small>{origin}</small>}
      </span>
      <span className="card-seal">{seal}</span>
    </>:<span className="card-meta"><strong>？？？？</strong><small>读到对应剧情后入册</small></span>}</footer>
  </article>;
}

function Icon({name}: {name:string}) {  const shapes:Record<string,string>={
    map:'M3 5 9 3l6 2 6-2v16l-6 2-6-2-6 2V5Zm6-2v16m6-14v16',
    toc:'M4 5h16M4 12h16M4 19h10',
    book:'M4 4h6c2 0 2 1 2 2v15c0-2-1-3-3-3H4V4Zm16 0h-6c-2 0-2 1-2 2v15c0-2 1-3 3-3h5V4Z',
    compass:'m16 8-3 5-5 3 3-5 5-3Zm5 4a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
    arrow:'M5 12h14m-5-5 5 5-5 5',
    save:'M5 3h12l4 4v14H3V3h2Zm2 0v6h10V3M7 21v-8h10v8',
    reset:'M4 10a8 8 0 1 1 1 8M4 4v6h6',
    pause:'M8 5v14m8-14v14',
    play:'m8 4 12 8-12 8V4Z',
    settings:'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Zm0-6v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2',
    close:'m6 6 12 12M6 18 18 6',
    chevron:'m9 5 7 7-7 7',
    sound:'M4 9v6h4l5 4V5L8 9H4Zm12.5 3a4.5 4.5 0 0 0-2.5-4v8a4.5 4.5 0 0 0 2.5-4Zm-2.5-7.7v2.1a7 7 0 0 1 0 13.2v2.1a9 9 0 0 0 0-17.4Z',
    bag:'M6 8V6a6 6 0 0 1 12 0v2m-15 0h18l-1.2 11.1a2 2 0 0 1-2 1.9H6.2a2 2 0 0 1-2-1.9L3 8Zm6 4a3 3 0 0 0 6 0',
    mute:'M4 9v6h4l5 4V5L8 9H4Zm15.5 0L17 11.5 15.5 13l1.5 1.5L18.5 13 20 14.5 21.5 13 19.5 11.5 21 10 19.5 8.5 18.5 10 17 8.5Z',
  };
  return <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={shapes[name]??shapes.compass}/></svg>;
}

function GameMap({engine,onScene,onActor,onProgress,onSnapshot,sceneId}: {sceneId:string;engine:StoryEngine;onScene:(scene:MapScene|null)=>void;onActor:(id:ActorId)=>void;onProgress:(value:number)=>void;onSnapshot:(dataUrl:string)=>void}) {
  const host=useRef<HTMLDivElement>(null);
  const snapshotRef=useRef(onSnapshot);snapshotRef.current=onSnapshot;
  useEffect(()=>{
    if(!host.current)return;
    const scene=new MapScene(engine,onActor);
    // Hold the walk until this stage has actually drawn: the story may already be in
    // its moving state while the map's artwork is still loading, and characters
    // walking over an empty stage read as a bug.
    scene.presentationPaused=true;
    // The engine's gate keeps the walkers on their marks until the board is up.
    engine.lockStage(true);
    const failSafe=setTimeout(()=>{scene.presentationPaused=false;engine.lockStage(false);},15000); // a stuck loader must not freeze the story forever
    scene.onReady=ready=>{clearTimeout(failSafe);scene.presentationPaused=false;engine.lockStage(false);if(host.current)host.current.dataset.sceneReady=sceneId;onScene(ready);};
    scene.onProgress=onProgress;
    const game=new Phaser.Game({type:Phaser.CANVAS,parent:host.current,width:host.current.clientWidth,height:host.current.clientHeight,
      backgroundColor:'#eee8d7',antialias:true,scene:[scene],audio:{noAudio:true},
      scale:{mode:Phaser.Scale.RESIZE},render:{roundPixels:false}});
    const observer=new ResizeObserver(()=>{if(host.current)game.scale.resize(host.current.clientWidth,host.current.clientHeight);});
    observer.observe(host.current);
    // Keep the outgoing frame on screen while the next scene loads; a blank stage reads as a crash.
    return ()=>{
      const canvas=host.current?.querySelector('canvas') as HTMLCanvasElement|undefined;
      if(canvas?.width&&canvas.height){
        try{
          const scale=Math.min(1,560/canvas.width);
          const small=document.createElement('canvas');
          small.width=Math.max(1,Math.round(canvas.width*scale));
          small.height=Math.max(1,Math.round(canvas.height*scale));
          const context=small.getContext('2d');
          if(context){context.drawImage(canvas,0,0,small.width,small.height);snapshotRef.current(small.toDataURL('image/jpeg',.72));}
        }catch{/* canvas already recycled: fall back to the plain stage */ }
      }
      observer.disconnect();clearTimeout(failSafe);engine.lockStage(false);if(host.current)delete host.current.dataset.sceneReady;onScene(null);game.destroy(true);
    };
  },[engine,onActor,onScene,sceneId]);
  return <div className="game-map" ref={host} role="img" aria-label="40×40 格红楼梦等距场景，人物随剧情移动"/>;
}

export function App({engine,initialNotice=''}:{engine:StoryEngine;initialNotice?:string}) {
  const state=useSyncExternalStore(engine.subscribe,engine.getSnapshot);
  const step=engine.step;
  const [modal,setModal]=useState<Modal>(null),[automatic,setAutomatic]=useState(false),[showGuides,setShowGuides]=useState(false);
  // The master sound switch and the auto-play toggle are one idea each: a single switch
  // that reads as what it currently does. `automatic` means the story advances itself, so
  // the same button reads 暂停 while it is on -- and pressing it then stops the story
  // rather than leaving the reader stuck behind a button that looks live but does nothing.
  const [muted,setMuted]=useState(()=>audio.muted);
  const [notice,setNotice]=useState(initialNotice),[storageError,setStorageError]=useState('');
  const sceneRef=useRef<MapScene|null>(null),dialog=useRef<HTMLDialogElement>(null);
  const [savedLabel,setSavedLabel]=useState('');
  // 册页（收集）是引擎的旁挂：解锁只从 readLog 推导，另外单独存一份
  // 「我在这部书里见过什么」——换存档重读时收集记录仍在。
  const [atlasTab,setAtlasTab]=useState<'maps'|'cards'|'ledger'>('maps');
  const sceneIdx=useMemo(()=>sceneIndex(engine.steps),[engine]);
  const storedCards=useMemo(()=>loadStored(),[]);
  const unlocked=useMemo(()=>unlockedCards(state.readLog??[],sceneIdx,storedCards),[state.readLog,sceneIdx,storedCards]);
  const tokens=useMemo(()=>tokenCards(),[]);
  const bonds=useMemo(()=>bondCards(),[]);
  useEffect(()=>{saveStored(unlocked);},[unlocked.size]); // 只在收集增长时写盘
  // 账簿与卡片同源：读到节点即入账，另有自己的「见过的账」存档。
  const [ledgerPerson,setLedgerPerson]=useState<string|null>(null);
  const [ledgerView,setLedgerView]=useState<'people'|'items'>('people');
  const [ledgerItem,setLedgerItem]=useState<string|null>(null);
  const [storedLedger,setStoredLedger]=useState<string[]>(()=>loadStoredLedger());
  const ledgerUnlocked=useMemo(()=>unlockedLedger(state.readLog??[],storedLedger),[state.readLog,storedLedger]);
  const ledgerPeople=useMemo(()=>ledgerActors(),[]);
  const ledgerItems=useMemo(()=>ledgerItemTraces(),[]);
  const personBook=useMemo(()=>ledgerPerson?ledgerFor(ledgerPerson):null,[ledgerPerson]);
  const itemBook=useMemo(()=>ledgerItem?ledgerItems.find(t=>t.key===ledgerItem)??null:null,[ledgerItem,ledgerItems]);
  useEffect(()=>{saveStoredLedger(ledgerUnlocked);},[ledgerUnlocked.size]);
  // 背包里的卡片页：在账簿上点一个人或一样东西，摊开一张卡来看。
  // 卡片叠在册页之上，关掉就回到背包列表——不是另开一页，是把账簿摊开一张。
  const [previewCard,setPreviewCard]=useState<CardPreviewData|null>(null);
  // 获得弹窗：读到有「交到手上」的节点时，像游戏捡道具一样展示货品并请读者收下。
  // 只认存档里还没见过的账；确认后写入存档，重读、跳回、刷新都不会再弹。
  const [pickup,setPickup]=useState<LedgerEntry[]|null>(null);
  const storedLedgerRef=useRef(storedLedger);storedLedgerRef.current=storedLedger;
  useEffect(()=>{
    const fresh=ledgerEntries.filter(e=>e.node===step.id&&!storedLedgerRef.current.includes(e.id));
    if(fresh.length)setPickup(fresh);
  },[step.id]); // 故意只盯节点变化：存档在确认时才更新，避免二次触发
  const takePickup=()=>{
    if(pickup){
      const ids=pickup.map(e=>e.id);
      setStoredLedger(prev=>[...new Set([...prev,...ids])]);
      saveStoredLedger(new Set([...loadStoredLedger(),...ids]));
      audio.play('sfx-page',1);
    }
    setPickup(null);
  };
  const [overview,setOverview]=useState(false),[travel,setTravel]=useState<Travel|null>(null);
  // 换场景 / 回目开篇的大地图定位转场。开关记在 localStorage 里，读者关掉后
  // 刷新页面仍然关着。默认开启。
  const [locatorEnabled,setLocatorEnabled]=useState(()=>{
    try{return localStorage.getItem(LOCATOR_KEY)!=='off';}catch{return true;}
  });
  const [locator,setLocator]=useState<Locator|null>(null);
  const pendingLocator=useRef<Locator|null>(null);
  const leafRef=useRef<'cover'|'back'|null>(null);
  const reducedMotion=useMemo(()=>{
    try{return window.matchMedia?.('(prefers-reduced-motion: reduce)').matches??false;}catch{return false;}
  },[]);
  // 回目封面与封底：一回就像一本小书，前面有封面，后面有封底。
  // 读者自己翻页——封面要按「展开本回」才进入，封底要按「开启下一回」才走。
  // 触发点是节点本身：读到某回的第一个节点就出封面，读完某回的最后一个
  // 节点就出封底，回与回之间因此有了一次停顿，而不是一路滑过去。
  const [leaf,setLeaf]=useState<'cover'|'back'|null>(null);
  // 触发 effect 读取当前封面状态但不把它列进依赖（否则收封面也会触发一次定位）。
  leafRef.current=leaf;
  const book=chapters.find(c=>c.id===step.chapter)?.book??1;
  const leafData=useMemo(()=>chapterLeaf(book),[book]);
  // 面板标题里「前 N 回」这种说法要跟着实际回数走，写死数字会在新增回目后
  // 变成一句假话（写着「前十五回 · 人物图鉴」，里头其实已经有第十七回的人）。
  const bookTotal=useMemo(()=>Math.max(...Object.keys(bookNames).map(Number)),[]);
  // 中文数字由回数**算**出来，不查表：查表的做法上限一满就得回来加一条，
  // 加漏了标题上就露出阿拉伯数字（这个坑已经犯过一次）。
  const bookTotalCn=useMemo(()=>cnNumber(bookTotal),[bookTotal]);
  const bookScope=`前${bookTotalCn}回`;
  const nextBook=useMemo(()=>{
    // 下一回是哪一回：按回次往后找第一回有剧情的。上限取自 bookNames，
    // 写死数字会在新增回目后悄悄截断链条（第 15 回封底后就没有「开启下一回」了）。
    const lastBook=Math.max(...Object.keys(bookNames).map(Number));
    for(let b=book+1;b<=lastBook;b++)if(chapterLeaf(b))return b;
    return null;
  },[book]);
  // 读到的节点落在封面或封底的位置上时，把那一页推出来。
  // 用节点 id 判定，而不是用「第几个节点」：跳读、回看和读档都会让序号
  // 对不上，节点 id 是唯一不会骗人的标记。
  //
  // 只有自然推进才翻页。目录里跳读时也会落到这些节点上，但读者是去
  // 找一段戏，不是去翻书——中途弹出封底会把他从要找的地方拽走。
  const lastIndex=useRef(state.index);
  useEffect(()=>{
    const advanced=state.index===lastIndex.current+1;
    const atStart=lastIndex.current===0;
    lastIndex.current=state.index;
    const trigger=leafTrigger({nodeId:step.id,leaf:leafData,advanced,atStart});
    // 该收就收：该出现时出现，不该出现时收干净。
    //
    // 上一版只在出现时才 setLeaf，页面因此会留着上一张纸：读者在目录里
    // 跳到别处，封面还盖在舞台上，把顶栏的「继续剧情」也一起挡住——读
    // 下去会以为按钮坏了。翻页的规矩是「该有就有、该无就无」，所以这
    // 里两种情况都要落到 setLeaf 上。
    setLeaf(trigger);
    // 「收起过」这个标记只在本回末节点上有意义：读者停在这儿、把封底
    // 收了起来，于是推进按钮要让出位置给「回到封底」。一离开这个节点
    // （往回翻、目录跳读、或走进下一回），标记就作废——否则在别的节点上
    // 按钮会莫名其妙地变成「回到封底」。
    if(!leafData||step.id!==leafData.lastNode)setFoldedBack(false);
  },[step.id,leafData,state.index]);
  const closeLeaf=()=>{setLeaf(null);audio.play('sfx-page',.7);};
  // 封底可以收起来：读者读完最后一段，也许想回头再看一眼那几行。按 Escape
  // 或点纸页以外的地方，封底就退下去，人还停在本回的最后一句。
  // 封面不行——封面是这一回的开场，得按「展开本回」才进去。
  //
  // ★ 收起之后按钮让位给「回到封底」，但**只在全书末节点**如此：那里没有
  //   下一回可进，「继续剧情」按下去只会重走一遍已经读完的戏，与其给一个
  //   走不通的按钮，不如把封底重新翻出来。非末节点照旧可以推进——下一回的
  //   封面是到达那一回首个节点时自己翻出来的（见 leaves.ts 的 leafTrigger），
  //   收起封底并不会跳过它。
  const [foldedBack,setFoldedBack]=useState(false);
  useEffect(()=>{
    if(leaf!=='back')return;
    const handler=(event:KeyboardEvent)=>{
      if(event.key!=='Escape')return;
      event.preventDefault();
      setFoldedBack(true);
      closeLeaf();
    };
    window.addEventListener('keydown',handler);
    return ()=>window.removeEventListener('keydown',handler);
  },[leaf]);
  const [loadProgress,setLoadProgress]=useState(0),[loaded,setLoaded]=useState(false),[overlay,setOverlay]=useState(true);
  const [sceneProgress,setSceneProgress]=useState(0),[sceneReady,setSceneReady]=useState(false),[sceneSlow,setSceneSlow]=useState(false);
  // ★ 「当前场景的图已经画完」——不是布尔值，而是**哪个**场景画完了。
  // 换场景时 sceneReady 会短暂掉回 false，但真正要判的是「新场景的图画完了没有」。
  // 只看布尔值会踩两个坑：转场在旧图还亮着时就放出去（旧图还没换），
  // 或者旧图刚卸、新图未画时就放出去（底下是空白）。
  const [readyScene,setReadyScene]=useState('');
  const [snapshot,setSnapshot]=useState('');
  const [audioPrefs,setAudioPrefs]=useState(()=>audio.getPrefs());
  const readyRef=useRef(false);
  // Browsers keep an AudioContext suspended until the reader touches something, so the
  // soundtrack starts on the first gesture rather than silently failing to start at all.
  useEffect(()=>{
    const start=()=>audio.unlock();
    window.addEventListener('pointerdown',start,{once:true});
    window.addEventListener('keydown',start,{once:true});
    return()=>{window.removeEventListener('pointerdown',start);window.removeEventListener('keydown',start);};
  },[]);
  // The piece follows the stage: garden by day, the market outside the wall, water on the
  // canal, quieter indoors, bowls for the mythic scenes. Same-theme moves are a no-op, so
  // walking between rooms does not restart it.
  useEffect(()=>{
    const theme=engine.maps[state.sceneId]?.theme??'garden';
    // The chapter decides the music: each of the four books has a piece of its own, and
    // the scene theme only takes over where a stage has music of its own.
    const book=chapters.find(c=>c.id===step.chapter)?.book;
    audio.setTheme(theme,state.sceneId,book);
    // Arriving under a roof is audible before it is visible: the door was the one effect
    // the renderer preloaded and nothing ever played.
    if(theme==='interior'||theme==='formal')audio.play('sfx-door',2);
  },[state.sceneId,engine,step.chapter]);
  // Reset the per-scene stage whenever the story moves to another map. The card only shows if loading is slow,
  // so a cached scene never flashes one.
  useEffect(()=>{
    readyRef.current=false;setSceneProgress(0);setSceneReady(false);setSceneSlow(false);
    const timer=setTimeout(()=>{if(!readyRef.current)setSceneSlow(true);},260);
    return ()=>clearTimeout(timer);
  },[state.sceneId]);
  // Drop the outgoing frame once the new stage has painted.
  useEffect(()=>{if(!sceneReady||!snapshot)return;const timer=setTimeout(()=>setSnapshot(''),650);return ()=>clearTimeout(timer);},[sceneReady,snapshot]);
  // Warm what the next scenes will ask for while the reader is busy with this one.
  useEffect(()=>{
    if(!sceneReady)return;
    const timer=setTimeout(()=>{
      prefetchCast(engine,state.index);
      prefetchUpcoming(engine,state.index);
    },300);
    return ()=>clearTimeout(timer);
  },[sceneReady,state.index,state.sceneId,engine]);
  // A stuck Phaser boot must never trap the reader behind the first-paint stage.
  useEffect(()=>{if(loaded)return;const timer=setTimeout(()=>setLoaded(true),12000);return ()=>clearTimeout(timer);},[loaded]);
  useEffect(()=>{if(!loaded||!overlay)return;const timer=setTimeout(()=>setOverlay(false),600);return ()=>clearTimeout(timer);},[loaded,overlay]);
  const worldId=worldLocationFor(state.sceneId,state.focus);
  // The estate overview only makes sense while the story is actually inside 荣国府, which
  // is books 3–4. Book 5 takes place across the street in 宁国府 and then in 太虚幻境 and
  // the 迷津; book 6 in 刘家庄. None of those are on the estate map, so offering
  // 荣国府总览 there dropped the reader onto a plan of a house they were not in — with
  // 会芳园 listed nowhere. Those books get their own ordered trail instead.
  // Books 3–6 all unfold in places that exist on the atlas: 荣国府, 宁国府 and the road
  // between them. Books 1–2 roam through 姑苏、扬州、郭外、村肆 with no single house to
  // stand in, so they keep the ordered trail of that book's stages instead.
  const atlasLevel=[3,4,5,6].includes(step.source.chapter)?levelForScene(state.sceneId):null;
  const overviewLabel=atlasLevel?levelTabName(atlasLevel):'本回行迹';
  const previous=useRef({scene:worldId,index:state.index});
  useEffect(()=>{
    const prev=previous.current;previous.current={scene:worldId,index:state.index};
    if(prev.scene!==worldId && state.index===prev.index+1){const route=travelRoute(prev.scene,worldId);if(route)setTravel({...route,progress:0});}
    else if(prev.index!==state.index)setTravel(null);
  },[worldId,state.index]);
  useEffect(()=>{if(!travel||state.paused)return;const timer=setInterval(()=>setTravel(t=>t?(t.progress>=1?null:{...t,progress:Math.min(1,t.progress+PACING.travelStep*state.speed)}):null),PACING.tickMs);return ()=>clearInterval(timer);},[!!travel,state.paused,state.speed]);

  // ---- 大地图定位转场：换场景或翻开新一回时，先交代「这段戏在哪儿」 ----
  // 与上面的 travel 是两件事：travel 是荣国府内沿路走的演出，只在第 3–6 回、
  // 9 个府内地点、且必须自然 +1 步时才触发；定位转场是给**全部**回目用的
  // 层级交代，跳读、读档、回看造成的场景跳变也要算，所以判据是
  // 「scene 变了 / chapter 变了」，不是 index 差多少。
  // 哨兵初值：开卷第一帧没有「从上一处变过来」，但那正是一次回目开篇，
  // 也该交代方位。否则第一回的读者永远看不到第一次定位。
  //
  // ★ 必须等场景图画完再放转场（sceneReady）。原因：转场一开始就把小场景图
  // 藏掉（opacity:0），而 Phaser 那张图还在加载——两者同时进行，读者看到的
  // 是「一张还没画完的小场景图」被盖住，舆图自己又跟底图交叠成一团，
  // 结果从头到尾没看清一张大地图，转场一结束场景图直接顶上来。
  // 现在改成串行：场景图画完 → 才放转场 → 转场结束后露出已经画好的场景图。
  const locatorPrev=useRef({scene:'',chapter:0,enabled:false});
  // ★ 唯一的放行判据：**当前场景的图已经画完**（readyScene === state.sceneId）。
  // 换场景时 state.sceneId 先变、图后画完，中间那一段图要么是旧的、要么是空的——
  // 那时候放转场，读者看到的正是「地图还没出来动画就开始了」。
  const stageReady=readyScene===state.sceneId;
  useEffect(()=>{
    const prev=locatorPrev.current;
    locatorPrev.current={scene:state.sceneId,chapter:step.source.chapter,enabled:locatorEnabled};
    if(!locatorEnabled)return;
    const sceneChanged=prev.scene!==state.sceneId;
    const chapterStart=prev.chapter!==step.source.chapter;
    // 读者在设置里把开关重新打开时立刻补一次，让开关的效果当场看得见。
    const justEnabled=!prev.enabled;
    if(!sceneChanged&&!chapterStart&&!justEnabled)return;
    // 表里没有坐标的场景不该弹一张空图；check_content 会在构建前拦住这种情况。
    if(!placeOf(state.sceneId))return;
    const next:Locator={
      scene:state.sceneId,fromScene:prev.scene,
      book:chapters.find(c=>c.id===step.chapter)?.book??step.source.chapter,
      bookName:bookNames[chapters.find(c=>c.id===step.chapter)?.book??step.source.chapter]??`第${step.source.chapter}回`,
      reason:chapterStart?'chapter':'scene',progress:0,
    };
    // 挂起，等封面收起、且**这个场景的图**画完再放（见下面那个 effect）。
    pendingLocator.current=next;
    if(leafRef.current===null&&stageReady)setLocator(next);
  },[state.sceneId,step.source.chapter,locatorEnabled,stageReady]);
  useEffect(()=>{
    if(leaf===null&&stageReady&&pendingLocator.current){setLocator(pendingLocator.current);pendingLocator.current=null;}
  },[leaf,stageReady]);
  // 场景换了、图还没画完时，正在播的转场要立刻收掉：它讲的是**上一个**场景的
  // 方位，留着会和新场景对不上。★ 不要动 pendingLocator——新场景的那份还挂着。
  useEffect(()=>{if(!stageReady)setLocator(null);},[stageReady]);
  // 计时推进。封面/封底期间冻结，免得读者还没翻页图就自己淡出了。
  // progress 到 1 后再停一拍，让终点高亮与地名能被看清。
  // ★ 转场节奏与「人物行走速度」解耦：那个设置管的是脚程，读者不会想到
  // 它也把方位示意砍短一半（2 倍速时 2 秒变 1 秒，地名还没读完就没了）。
  // 两拍是交代「这段戏在哪儿」，有自己的节奏，跟走多快无关。
  // 放慢到约 2.1 秒到终点，终点多停一拍；否则第二拍只有 0.7 秒，读不清。
  // ★ 节奏数值集中在 src/pacing.ts：脚程与转场放在同一张表里，要一起调就一起改；
  //   但改脚程时不要把速度乘回下面的 locator 推进（那会重现「一闪而过」）。
  useEffect(()=>{
    if(!locator||leaf!==null||state.paused)return;
    if(locator.progress>=1){const t=setTimeout(()=>setLocator(null),reducedMotion?PACING.locatorHoldMsReduced:PACING.locatorHoldMs);return ()=>clearTimeout(t);}
    const stepSize=reducedMotion?PACING.locatorStepReduced:PACING.locatorStep;
    const t=setInterval(()=>setLocator(l=>l?{...l,progress:Math.min(1,l.progress+stepSize)}:null),PACING.tickMs);
    return ()=>clearInterval(t);
  },[!!locator,(locator?.progress??0)>=1,leaf,state.paused,reducedMotion]);
  const skipLocator=useCallback(()=>{pendingLocator.current=null;setLocator(null);},[]);
  useEffect(()=>{
    if(locatorEnabled)return;
    pendingLocator.current=null;setLocator(null);
  },[locatorEnabled]);
  const travelRef=useRef(false);travelRef.current=!!travel;
  const onScene=useCallback((scene:MapScene|null)=>{sceneRef.current=scene;if(scene){scene.presentationPaused=travelRef.current;scene.input.enabled=!document.querySelector('dialog[open]');setLoaded(true);readyRef.current=true;setSceneReady(true);setReadyScene(scene.mapData.id);
    // QA hook: the browser smoke tests read the live stage through this handle.
    (window as unknown as {__mapScene?:MapScene}).__mapScene=scene;
  }else{readyRef.current=false;setReadyScene('');delete (window as unknown as {__mapScene?:MapScene}).__mapScene;}},[]);
  useEffect(()=>{if(sceneRef.current)sceneRef.current.presentationPaused=!!travel;},[travel,state.sceneId]);
  const onActor=useCallback((id:ActorId)=>setModal(id),[]);
  // The first-paint stage and the per-scene card share one loader signal.
  const onMapProgress=useCallback((value:number)=>{setLoadProgress(value);setSceneProgress(value);},[]);
  const save=useCallback(()=>{
    try {const data=engine.serialize();localStorage.setItem(SAVE_KEY,JSON.stringify(data));setSavedLabel(`已保存 · ${engine.step.title}`);setStorageError('');}
    catch(e){setStorageError(e instanceof Error?e.message:'无法保存进度');}
  },[engine]);
  useEffect(()=>{if(state.status==='reading'||state.status==='ended')save();},[state.index,state.status,save]);
  useEffect(()=>{
    // 封面与封底不算遮罩：它们不暂停演出，因为封底要靠 advance() 走进下一回，
    // 而引擎在暂停时会把 advance() 直接挡掉。自动播放另有拦截（见下面的
    // 定时器条件），舞台输入则单独关掉，免得读者隔着纸页点了台上的角色。
    engine.overlay(modal!==null||pickup!==null);
    if(sceneRef.current)sceneRef.current.input.enabled=modal===null&&pickup===null&&leaf===null;
    if(modal && dialog.current && !dialog.current.open){dialog.current.showModal();dialog.current.scrollTop=0;}
    if(!modal && dialog.current?.open)dialog.current.close();
  },[modal,pickup,leaf,engine]);
  useEffect(()=>{
    // Opening a panel pauses the performance through the engine's overlay flag, which
    // would otherwise switch the auto-play off as a side effect of looking at the
    // settings. The reader's own choice is kept: auto resumes when the panel closes.
    if(!automatic||travel||!!locator||state.paused||state.status!=='reading'||pickup||leaf)return;
    const timer=setTimeout(()=>engine.advance(),Math.max(3800,step.text.length*130));
    return ()=>clearTimeout(timer);
    // 只依赖 !!locator：转场期间 progress 每 50ms 变一次，若依赖整个对象，
    // 这个定时器会被反复重建、自动播放永远等不到触发。
  },[automatic,state.paused,state.status,state.index,step.text,engine,travel,!!locator,pickup,leaf]);
  useEffect(()=>{
    const handler=(event:KeyboardEvent)=>{
      if(event.code!=='Space'||event.repeat||modal||pickup||leaf||['BUTTON','INPUT','SELECT','TEXTAREA'].includes((event.target as HTMLElement)?.tagName))return;
      event.preventDefault();
      // Space is the same key the reader already uses to turn the page, so it has to
      // do the obvious thing in both states: while somebody is walking, it cuts the
      // walk short (the same as the 跳过移动 button); while the dialogue is waiting,
      // it turns the page. Travelling between two places on the estate map is a
      // journey of its own, and space ends that too.
      // 定位转场盖在地图上时，空格先把它收掉，不同时翻页——否则读者刚想
      // 看清地名，剧情已经走到下一句了。
      if(locator){skipLocator();return;}
      if(travel){setTravel(null);return;}
      if(state.status==='moving'){engine.skip();return;}
      audio.play('sfx-page');engine.advance();
    };
    window.addEventListener('keydown',handler);return ()=>window.removeEventListener('keydown',handler);
  },[engine,modal,travel,!!locator,skipLocator,state.status,leaf]);
  useEffect(()=>{if(!notice)return;const t=setTimeout(()=>setNotice(''),4500);return ()=>clearTimeout(t);},[notice]);
  const load=()=>{
    try {const value=localStorage.getItem(SAVE_KEY);if(!value)throw new Error('还没有保存的进度');engine.restore(JSON.parse(value));setAutomatic(false);setNotice('已恢复地图与对白进度');}
    catch(e){setNotice(e instanceof Error?e.message:'读取失败');}
  };
  const restart=()=>{setAutomatic(false);engine.restart();sceneRef.current?.recenter();setNotice('已回到第一回开篇');};
  const portrait:ActorId=step.speaker==='narrator'?(state.actors.daiyu.visible?'daiyu':(Object.keys(cast) as ActorId[]).find(id=>state.actors[id].visible&&id!=='sedan')??'daiyu'):step.speaker;
  // 章回列表的已读标注：○ 没读过、◐ 读了一部分、● 读完。读过的节点数直接从 readLog 数出来。
  const readSet=useMemo(()=>new Set(state.readLog??[]),[state.readLog]);
  const progress=Math.round(state.index/(story.length-1)*100);
  const inMotion=state.status==='moving'||!!travel,ended=state.status==='ended';
  // The reader's own freeze of the stage. An open panel also pauses the performance,
  // but that is not a button state and must not light the button up.
  const stagePaused=engine.stagePaused;
  useEffect(()=>{if(inMotion)sceneRef.current?.recenter();},[inMotion,state.index]);
  const present=(Object.keys(state.actors) as ActorId[]).filter(id=>state.actors[id].visible && id!=='sedan');
  const listeners=present.filter(id=>id!==portrait);
  const [listenerOffset,setListenerOffset]=useState(0);
  const listener=listeners[listenerOffset%Math.max(listeners.length,1)];
  const character=modal && modal in cast ? cast[modal as ActorId] : null;

  return <main className="app-shell">
    {overlay&&<LoadingScreen progress={loadProgress} done={loaded}/>}
    <RotateHint/>
    <header className="app-header">
      <a className="brand" href="./" aria-label="红楼一隅首页"><span className="brand-seal">红</span><span>红楼一隅</span></a>
      {/* 目录：51 个段落塞进一个原生下拉，在手机上要划很久才能到第六回，
          而且没法搜。换成一枚目录按钮，弹出的面板里按回分栏、全局搜索。 */}
      <button className="toc-trigger" aria-label="打开目录" aria-haspopup="dialog" onClick={()=>setModal('toc')}>
        <Icon name="toc"/>
        <span className="toc-trigger-text">
          <strong>{bookNames[chapters.find(c=>c.id===step.chapter)?.book??1]}</strong>
          <small>{step.title}</small>
        </span>
      </button>
      <span className="reading-progress" title={`${state.index+1} / ${story.length}`}>{progress}%<progress max="100" value={progress} aria-label={`${bookScope}剧情进度`}/></span>
      <nav className="playback-controls" aria-label="演出控制">
        {/* One switch, not three. It reads 自动 while the story is waiting for the reader
            and 暂停 while the story is running itself -- the label always names what the
            button will do next, so it can never sit there looking live and do nothing. */}
        <button className={automatic?'text-button selected':'text-button'} aria-pressed={automatic}
          onClick={()=>{
            // Turning auto-play on releases a frozen stage, otherwise the button would
            // read 暂停 while the story stood still. Turning it off leaves the stage
            // exactly as the reader left it. The engine is touched outside the state
            // updater: React runs updater functions during the render, and an engine
            // that emits there would update this very component mid-render.
            const next=!automatic;
            setAutomatic(next);
            if(next)engine.pause(false);
          }}
          disabled={state.status==='error'}>
          <Icon name={automatic?'pause':'play'}/>{automatic?'暂停':'自动'}
        </button>
        <button className="text-button" onClick={()=>setModal('history')}><Icon name="book"/>回看</button>
        {/* The ledger is the reader's backpack: one tap from the header, straight to the
            balance tab, instead of three layers down through settings and the atlas. */}
        <button className="text-button" onClick={()=>{setAtlasTab('ledger');setModal('atlas');}}><Icon name="bag"/>背包</button>
        <button className="icon-button" aria-label={muted?'开启声音':'关闭声音'} aria-pressed={muted}
          onClick={()=>{const next=!muted;setMuted(next);audio.setMuted(next);}}>
          <Icon name={muted?'mute':'sound'}/>
        </button>
        {/* 顶栏这个按钮是「读者下一步能做什么」。
            ★ 「回到封底」只在**全书末节点**折叠时接管按钮：那里没有下一回可进，
              「继续剧情」按下去只会重走一遍已经读完的戏；读者收起封底后想回头
              再看一眼那几行，得有个东西能把封底重新翻出来。
              非末节点收起封底后照旧推进——下一回的封面是到达那一回首个节点时
              自己翻出来的（leaves.ts 的 leafTrigger），收起封底不会跳过它。
            ★ 「回到封底」必须排在「再走一回」前面：全书末节点时引擎状态是
              'ended'，原先 ended 优先，读者一收起封底，按钮就变成「再走一回」，
              再也回不到那页纸上——「收起封底，回看本回」这个动作就丢了去处。
            ★ 「再走一回」在封底展开时仍然保留（末回分支），所以它没有变成
              不可达的动作：回到封底 → 封底翻回 → 顶栏又是「再走一回」。 */}
        {foldedBack&&ended?<button className="next-button" onClick={()=>{setLeaf('back');}}>回到封底 <Icon name="arrow"/></button>:inMotion?<button className="next-button secondary" disabled={state.paused} onClick={()=>{if(travel)setTravel(null);else engine.skip();}}>跳过移动 <Icon name="chevron"/></button>:leaf==='back'?(ended?<button className="next-button" onClick={restart}>再走一回 <Icon name="reset"/></button>:<span className="next-button-hint">本回目完 · 请在封底开启下一回</span>):ended?<button className="next-button" onClick={restart}>再走一回 <Icon name="reset"/></button>:<button className="next-button" disabled={state.paused||state.status==='error'} onClick={()=>{audio.play('sfx-page');engine.advance();}}>继续剧情 <Icon name="arrow"/></button>}
        <button className="icon-button" aria-label="设置" onClick={()=>setModal('settings')}><Icon name="settings"/></button>
      </nav>
    </header>
    <div className="story-stage">
        <section className={`map-panel ${inMotion?'map-action':''} ${locator&&leaf===null?'scene-locator-visible':''}`} aria-label="地图演出" data-paused={state.paused}>
          <div className={overview||travel?'local-map concealed':'local-map'}>
            {snapshot&&<img className="map-snapshot" src={snapshot} alt="" aria-hidden="true" data-fade={sceneReady}/>}
            <GameMap sceneId={state.sceneId} engine={engine} onScene={onScene} onActor={onActor} onProgress={onMapProgress} onSnapshot={setSnapshot}/>
            {!sceneReady&&sceneSlow&&<SceneLoadingCard title={engine.maps[state.sceneId]?.title??step.place} progress={sceneProgress}/>}
          </div>
          {/* Books 3–4 take place inside the estate, so their overview tab opens the
              estate map; books 1–2 happen in Yangzhou before the family is reached, and
              books 5–6 happen in 宁国府, 太虚幻境 and 刘家庄 — both get the ordered trail
              of that book's stages instead. */}
          {overview&&!atlasLevel?<JourneyMap chapter={step.source.chapter} sceneId={state.sceneId} maps={engine.maps} onVisit={node=>{setOverview(false);setAutomatic(false);engine.seek(node);}}/>:(overview||travel)&&<WorldMap sceneId={worldId} travel={travel} onVisit={id=>{const place=worldLocations.find(l=>l.id===id);const scene=place?.scene??id;const target=place?.start?story.find(s=>s.id===place.start):story.find(s=>s.source.chapter===step.source.chapter&&s.scene===scene)??story.find(s=>s.source.chapter===3&&s.scene===scene);if(target){setTravel(null);setOverview(false);setAutomatic(false);engine.seek(target.id);}}}/>}
          {/* 换场景 / 回目开篇的方位交代。刻意不进 inMotion：它是给地图区域
              换一层画面，不是一次演出，顶栏按钮、对白与存档状态机都不该变。 */}
          {locator&&!overview&&!travel&&leaf===null&&<SceneLocator locator={locator} reducedMotion={reducedMotion} onSkip={skipLocator}/>}
          <div className="map-navigation">
            <div className="view-switch" aria-label="地图视图"><button aria-pressed={!overview&&!travel} onClick={()=>{setTravel(null);setOverview(false);}}>当前场景</button><button aria-pressed={overview||!!travel} onClick={()=>setOverview(true)}>{overviewLabel}</button></div>
            <span className="current-place">{travel?`${worldLocations.find(l=>l.id===travel.from)?.name} → ${worldLocations.find(l=>l.id===travel.to)?.name}`:step.place}</span>
          </div>
          {/* The freeze control stays available in every view, because the walk between
              two places on the estate map is a performance too and it needs the same
              brake as the stage underneath it. */}
          <div className="map-tools" onPointerDown={e=>e.stopPropagation()}>
            {!overview&&!travel&&<button title="缩小" aria-label="缩小地图" onClick={()=>sceneRef.current?.zoom(-.15)}>−</button>}
            {!overview&&!travel&&<button title="回到剧情" aria-label="回到剧情镜头" onClick={()=>sceneRef.current?.recenter()}><Icon name="compass"/></button>}
            {!overview&&!travel&&<button title="放大" aria-label="放大地图" onClick={()=>sceneRef.current?.zoom(.15)}>＋</button>}
            <button title={stagePaused?'继续演出':'暂停演出'} aria-label={stagePaused?'继续演出':'暂停演出'} aria-pressed={stagePaused} onClick={()=>{const next=!stagePaused;engine.pause(next);if(next)setAutomatic(false);}}><Icon name={stagePaused?'play':'pause'}/></button>
          </div>
          {!overview&&!travel&&<span className="local-compass" aria-label="地图方位：北向右上，东向右下">北 ↗<br/>东 ↘</span>}
          {inMotion&&<div className="map-action-cue" role="status"><span className="action-orbit"/><span>{state.paused?'行动已暂停':travel?'黛玉正在地点之间移动':'跟随人物 · '+step.title}</span></div>}
          {state.paused&&<div className="paused-label"><Icon name="pause"/>演出已暂停</div>}
        </section>
        <section className={`dialogue-panel ${inMotion?'action-mode':'conversation-mode'} ${overview||travel?'stage-overview':''}`} aria-label="剧情对话" data-mode={inMotion?'action':'dialogue'} data-paused={state.paused}>
          {!inMotion&&<>
            <div className="speaker-portrait" key={portrait}><Portrait actor={portrait} face="right" emotion={emotionOf(step)} sad={step.mood==='sad'}/><span className="portrait-role">{step.speaker==='narrator'?'故事视角':'讲话人'}</span></div>
            {listener&&<div className="listener-portraits" aria-label="在场人物立绘">
              <div className="listener-stack" aria-hidden="true">{listeners.filter(id=>id!==listener).slice(0,2).map(id=><div key={id}><Portrait actor={id} face="left" closeup/></div>)}</div>
              <button className="listener-feature" onClick={()=>setModal(listener)} aria-label={`查看${cast[listener].fullName}资料`}><Portrait actor={listener} face="left"/><span>{cast[listener].name}</span></button>
              <div className="listener-picker" aria-label="切换在场立绘">{listeners.map((id,i)=><button key={id} className={listener===id?'active':''} onClick={()=>setListenerOffset(i)} aria-label={`显示${cast[id].fullName}立绘`} aria-pressed={listener===id}>{cast[id].name}</button>)}</div>
            </div>}
          </>}
          <div className="dialogue-body">
            <div className="speaker-line"><span className="speaker-rule"/><h2>{inMotion?'行 动':step.speaker==='narrator'?'旁白':cast[step.speaker].fullName}</h2><span className="dialogue-type">{inMotion?'地图演出':step.offscreen?'画外':step.speaker==='narrator'?'叙事':'对白'}</span>{step.source.layer&&step.source.layer!=='present'&&<span className="narrative-layer">{({dream:'梦境',recollection:'回忆',reported:'转述'} as Record<string,string>)[step.source.layer]}</span>}<span className="node-label">{state.index===story.length-1?'终幕':step.id}</span></div>
            {inMotion?<div className="action-presentation" aria-live="polite"><div className="action-path-motif"><i/><i/><i/><Icon name="compass"/></div><div><strong>{travel?'穿院而行':step.title}</strong><p>{travel?'黛玉正在两处之间赶路，稍候即至':state.paused?'演出暂停中':actionNarration(engine)}</p></div><span className="action-direction">视线回到地图 ↑</span></div>:<p className="dialogue-text" aria-live="polite">{step.text}</p>}
            {state.status==='error'&&<p className="error-message" role="alert">{state.error}</p>}
          </div>
        </section>
    </div>
    {/* 封面与封底：盖在舞台之上的一页纸。读者翻过去才继续，目录与回看不
        受影响——这一页只挡住演出，不挡住别的操作。 */}
    {leaf==='cover'&&<ChapterCover book={book} onOpen={closeLeaf}/>}
    {leaf==='back'&&<ChapterBackCover book={book} nextBook={nextBook} onFold={()=>{setFoldedBack(true);closeLeaf();}} onOpen={()=>{
      // 封底之后就是下一回的开头：往下走一步，接着那一回的封面就翻出来。
      // 翻页音由 closeLeaf 放一次就好——这里再放一次就成了叠音。
      closeLeaf();
      // 封底是在末节点的演出结束时翻出来的，但读者可能手快：本回最后一个
      // 节点还带着一段效果或走动时，引擎仍停在「演出中」，而 advance 只在
      // 「读完」时才肯往前走一步——那一下会什么也不发生。先把这一段收掉，
      // 再走这一步。
      if (engine.getSnapshot().status==='moving') engine.skip();
      engine.advance();
    }}/>}
    {notice&&<div className="toast" role="status">{notice}</div>}
    {previewCard&&<CardPreview card={previewCard} onClose={()=>setPreviewCard(null)}/>}
    {pickup&&<div className="pickup-overlay" role="dialog" aria-modal="true" aria-label="获得物品">
      <section className="pickup-card">
        <header className="pickup-header"><span className="pickup-title">获得</span><small>{bookNames[pickup[0].book]??`第${pickup[0].book}回`} · {pickup.length} 件</small></header>
        <div className="pickup-goods">
          {pickup.map(entry=><article key={entry.id} className="pickup-item">
            {entry.art&&<img src={entry.art} alt={entry.what} loading="lazy" decoding="async"/>}
            <div className="pickup-info">
              <strong>{entry.what}</strong>
              <span className={`ledger-mode ${entry.mode}`}>{modeNames[entry.mode]}</span>
              <small className="pickup-flow">{entry.from} → {entry.to}{entry.amount!=null?` · ${entry.amount} 两`:''}</small>
              <p>{entry.circumstance}</p>
            </div>
          </article>)}
        </div>
        <div className="pickup-actions">
          <button className="text-button" onClick={()=>{takePickup();setAtlasTab('ledger');setModal('atlas');}}>收下并打开背包</button>
          <button className="next-button pickup-confirm" onClick={takePickup} autoFocus>收下</button>
        </div>
      </section>
    </div>}
    <dialog ref={dialog} className={modal==='atlas'?(atlasTab==='ledger'?'is-ledger':'is-atlas'):modal==='toc'?'is-toc':''} onCancel={event=>{event.preventDefault();setModal(null);}} onClick={event=>{if(event.target===dialog.current)setModal(null);}}>
      <div className="modal-header"><h2>{modal==='history'?'对白回看':modal==='settings'?'阅读设置':modal==='source'?'原文与改编':modal==='atlas'?`${bookScope} · 册页`:modal==='cast'?`${bookScope} · 人物图鉴`:modal==='toc'?'目录':character?.fullName}</h2><button className="icon-button" aria-label="关闭弹窗" onClick={()=>setModal(null)}><Icon name="close"/></button></div>
      {modal==='toc'&&<Toc readLog={readSet} current={step.chapter} onPick={section=>{setModal(null);setAutomatic(false);setTravel(null);engine.seek(section.start);}}/>}
      {modal==='history'&&<div className="history-list">{engine.readHistory().map(entry=><article key={entry.id}><span>{entry.speaker}<small>{entry.id}</small></span><p>{entry.text}</p><button className="text-button" onClick={()=>{setModal(null);setAutomatic(false);engine.seek(entry.id);}}><Icon name="reset"/>回到此处</button></article>)}</div>}
      {modal==='settings'&&<div className="settings-body"><p>{storageError||savedLabel}</p><div className="save-actions"><button className="text-button" onClick={save} disabled={inMotion}>保存</button><button className="text-button" onClick={()=>{setModal(null);load();}}>读取</button><button className="text-button" onClick={()=>{setModal(null);restart();}}>重玩</button><button className="text-button" onClick={()=>setModal('source')}>原文与改编</button><button className="text-button" onClick={()=>setModal('atlas')}>册页</button><button className="text-button" onClick={()=>setModal('cast')}>人物图鉴</button></div><label>人物行走速度<select value={state.speed} onChange={e=>engine.setSpeed(Number(e.target.value))}><option value="0.5">慢行 · 0.5 倍</option><option value="1">常速 · 1 倍</option><option value="2">快行 · 2 倍</option></select></label><label className="check-label"><input type="checkbox" checked={showGuides} onChange={e=>{setShowGuides(e.target.checked);sceneRef.current?.guides(e.target.checked);}}/>显示地图上的引导路线</label><label className="check-label"><input type="checkbox" aria-label="换场景时显示大地图定位" checked={locatorEnabled} onChange={e=>{const on=e.target.checked;setLocatorEnabled(on);try{localStorage.setItem(LOCATOR_KEY,on?'on':'off');}catch{/* 隐私模式下只影响本次会话 */}}}/>换场景时显示大地图定位</label><div className="audio-settings"><span className="audio-settings-title">声音</span><label className="check-label"><input type="checkbox" checked={!muted} onChange={e=>{const on=e.target.checked;setMuted(!on);audio.setMuted(!on);}}/>开启全部声音</label><label>背景音乐<input type="range" min="0" max="100" disabled={muted} value={Math.round(audioPrefs.bgm*100)} onChange={e=>{const v=Number(e.target.value)/100;setAudioPrefs(p=>({...p,bgm:v}));audio.setPrefs({bgm:v});}}/></label><label>音效<input type="range" min="0" max="100" disabled={muted} value={Math.round(audioPrefs.sfx*100)} onChange={e=>{const v=Number(e.target.value)/100;setAudioPrefs(p=>({...p,sfx:v}));audio.setPrefs({sfx:v});}}/></label><p className="audio-hint">关掉总开关后音乐与音效同时静默，两个滑杆仍记住原来的音量；重新打开即恢复。音乐随场景变换：园林、街市、运河、夜、室内、太虚各一曲，每一回另有专属的底乐。首次点击页面后开始播放。</p></div><p>打开设置、人物信息或对白记录时，演出会暂停；关掉弹窗后继续。标题栏的「自动」按钮同时管着自动播放：点它开始自动往下读，再点它停下来。</p><p>进度在每条对白到达后自动保存，刷新页面会恢复。隐私浏览或存储限制可能使保存失败。</p></div>}
      {modal==='source'&&<div className="source-body"><span className="source-badge">{bookNames[step.source.chapter]} · 完整剧情改编</span><p>前三十四回覆盖石头来历、绛珠还泪、甄家兴衰、雨村仕途、冷子兴演说、黛玉入府全程，第四回雨村判案、薛家入京住进梨香院，第五回宁府会芳园与太虚幻境：宝玉随秦可卿入梦，警幻仙姑引览金陵十二钗册籍与红楼梦十二支。第五回 123 个节点接入宁府卧房、太虚幻境、薄命司与迷津三处 40×40 舞台。第六回自秦氏卧房接续：宝玉梦醒后随袭人回贾母处，视角转到千里之外的刘家庄。刘姥姥连宗旧起，代女婿狗儿进荣国府攀亲，经后门投到周瑞家的门下，被引至凤姐上房，得二十两银子与一吊钱而去。第六回 161 个节点，新建刘家庄与荣府后门至凤姐院两处 40×40 舞台，另复用宁府卧房、贾母院与宁荣街三处。第七回自送宫花起：周瑞家的奉薛姨妈之命分送宫花，顺路经三春院、凤姐院至贾母院黛玉处，黛玉冷笑“别人不挑剩下的也不给我”；宁府宴上宝玉初会秦钟。第七回新建梨香院与三春院两处 40×40 舞台，另复用凤姐院、贾母院与宁国府三处。第八回比通灵金莺微露意、探宝钗黛玉半含酸：宝玉探宝钗之病，莺儿捧出金锁、失言点破金玉良缘之配；黛玉赶到半含酸，借雪雁送手炉与冷酒敲打宝玉；薛姨妈留饭，宝玉带酒回贾母院，摔杯怒李嬷嬷。第八回复用梨香院与贾母院两处舞台。第九回恋风流情友入家塾、起嫌疑顽童闹学堂：秦钟附学贾府家塾，与宝玉同窗；薛蟠招惹香怜玉爱，贾瑞假公济私，金荣当面讥讽，茗烟大闹学堂、李贵赶来喝住。第九回新建贾家家塾一处 40×40 舞台。第十回金寡妇贪利权受辱、张太医论病细穷源：金荣回家向寡母胡氏诉屈，胡氏劝他忍气；其姑母璜大奶奶听得侄儿受欺，怒冲冲赶往宁府理论，见了尤氏却未敢气高，听得秦可卿病重，一团盛气早丢在爪洼国去，反转怒为喜而回；贾珍因冯紫英荐了张友士，延入为可卿诊脉，张先生细论病源，断为忧虑伤脾、肝木忒旺，开益气养荣补脾和肝汤。第十回新建金荣家一处 40×40 舞台，另复用宁国府。第十一回庆寿辰宁府排家宴、见熙凤贾瑞起淫心：贾敬寿辰，贾珍备十六大捧盒着贾蓉送去；邢王二夫人与凤姐、宝玉到宁府，尤氏说起可卿之病；凤姐探病，可卿自道任凭神仙也罢、治得病治不得命；凤姐自园中便门出来，猛然从假山石后走出贾瑞，她假意含笑，心里已定下手段。第十一回新建天香楼一处 40×40 舞台，另复用宁国府与凤姐院。第十二回王熙凤毒设相思局、贾天祥正照风月鉴：贾瑞两次赴约，先被关在西边穿堂冻了一夜、又遭代儒家法，后被赚入房后空屋，为贾蔷、贾蓉拿住，写下两张五十两欠契，还挨了一头一身尿粪；羞愤成病，跛足道人授风月宝鉴，嘱只照背面，贾瑞偏照正面，反复不已而亡；年底林如海书信来接黛玉，贾琏陪送回扬州。第十二回新建西边穿堂与房后空屋、贾瑞书房两处 40×40 舞台，另复用凤姐院与贾母院。第十三回秦可卿死封龙禁尉、王熙凤协理宁国府：凤姐夜梦秦氏托付祭田与家塾之议，云板报丧，宝玉呕血赶赴宁府；薛蟠以潢海铁网山的樯木作棺，戴权为贾蓉捐龙禁尉，贾珍平准一千二百两；宝玉荐凤姐协理，凤姐当众点出五件弊病。第十三回新建宁国府会芳园停灵与三间抱厦两处 40×40 舞台，另复用凤姐院与贾母院。第十四回林如海捐馆扬州城、贾宝玉路谒北静王：凤姐卯正二刻点卯理事，定则例、误事者打二十板子并革来升一月银米；昭儿报林如海九月初三日去世；发丧北静王水溶路奠。第十四回新建宁国府理事堂与会芳园两处 40×40 舞台。第十五回王凤姐弄权铁槛寺、秦鲸卿得趣馒头庵：水溶以圣上亲赐的鹡鸰香念珠赠宝玉，凤姐邀宝玉同车出城，村庄打尖、纺车与二丫头，铁槛寺安灵，水月庵智能儿倒茶，净虚为张家金哥退亲事求托三千银子，秦钟与智能儿被宝玉撞破，旺儿连夜修书长安。第十五回新建出城大路、铁槛寺下村庄、铁槛寺与水月庵四处 40×40 舞台。第十六回贾政生辰，六宫都太监降旨，宝玉往宁府赏梅访妙玉时听得秦钟病重，贾政命贾琏送海棠花去怡红院，袭人抱而泣，探春一见便知其意；元春晋封贤德妃，秦钟夭逝于黄泉路。第十七回大观园试才题对额，贾政率众清客入园，宝玉以「有凤来仪」「蘅芷清芬」「杏帘在望」「稻香村」等题额压倒元白，并题「宝鼎茶闲烟尚绿，幽窗棋罢指犹凉」；众客争相献题，贾政频加呵斥，宝玉「今日任你狂为乱道」；至玉石牌坊前，宝玉「只顾细思前景，全无心于此」。第十六回复用宁府卧房、荣国府西角门、怡红院与正厅四处舞台；第十七回复用正厅一处舞台，六段全部发生在大观园之内。第十八回林黛玉误剪香囊袋、贾元春归省庆元宵：宝玉自贾政处回园，小厮解去佩物，黛玉误剪香囊赌气，贾母命姊妹一处顽顽；贾蔷自姑苏采买十二个女戏入梨香院教演，妙玉以「侯门公府，必以贵势压人」辞帖；十月尽备办停当，贾政择日题本，奉准上元之日恩准贾妃省亲；元宵关防设伏，太监指示何处更衣、何处跪受，何处开宴；迎驾时贾母率合族女眷跪于大门外，版舆入仪门，见「体仁沐德」灯匾；贾妃进园登舟，游至石牌坊，命换「天仙宝境」为「省亲别墅」；行宫受礼毕，至贾母正室行家礼，携手呜咽，宝玉因无谕不敢擅入；园中赐名题诗，宝玉作「怡红快绿」「潇湘馆」「蘅芜苑」三首，黛玉代作「杏帘在望」，宝钗见「绿玉春犹卷」而悄推宝玉改「绿蜡」，元春称赏薛林二妹；点戏四出《豪宴》《乞巧》《仙缘》《离魂》，龄官另受赐物，奉谕再作两出戏，龄官自执意不作《游园》《惊梦》，定要作《相约》《相骂》；贾妃题「苦海慈航」匾，另恩幽尼女道，按等例赐物，忍痛回銮，众人扶出园门。第十八回 135 个节点，分十六段，复用荣国府西角门、贾母院后房、王夫人东廊、荣禧堂、宁荣街、运河、梨香院七处既有舞台，未新建地图，亦未新增人物美术。第十九回情切切良宵花解语、意绵绵静日玉生香：贾妃赐出糖蒸酥酪，宝玉往宁府看戏，戏文《丁郎认父》《孙行者大闹天宫》锣鼓喧天；小书房撞破茗烟与卍儿之事，宝玉放那丫头去了；茗烟引路出城，半里路到袭人家，花自芳母子「茅檐草舍，又窄又脏」殷勤待客，袭人用自己的手炉脚炉茶杯待宝玉，又摘通灵玉与姊妹们传看，雇小轿送归；归后李嬷嬷吃了留给袭人的酥酪，自道「丈八的灯台——照见人家，照不见自家」，提起茜雪之茶赌气而去；袭人假说家里要赎身，以「两姨妹子」出嫁之语试探，说出自幼卖作死契的来历，劝下三件事：不说化灰化烟、在老爷跟前作出喜读书的样子、再不可毁僧谤道吃人嘴上胭脂；次日袭人感寒，宝玉往探黛玉，黛玉歇午不起，二人对面躺著说鬼话，宝玉闻得黛玉袖中幽香，「暖香」「冷香」互相打趣，又编「扬州有一座黛山」「山上有个林子洞」的故典，被黛玉拧嘴，宝钗走来笑他「凡该用故典之时，他偏就忘了」。第十九回 78 个节点，分八段，新建袭人家一处 40×40 舞台，另复用宁国府会芳园、贾母院碧纱橱（作怡红院）、贾母院后房（作黛玉歇午处）四处舞台。梦境、回忆和转述均另作标识，人物不会因此出现在当下场景。第二十回王熙凤正言弹妒意、林黛玉俏语谑娇音：宝玉在黛玉房中说「耗子精」，宝钗撞来讽刺；李嬷嬷骂袭人，凤姐拉宝玉「别和你妈妈吵才是」；湘云来后与黛玉唇枪舌剑，宝玉两头受气，劝黛玉「亲不间疏，先不僭后」；湘云笑黛玉「偏是咬舌子爱说话」。本回 39 个节点，复用梨香院、王夫人上房、贾母院与黛玉房四处舞台。第二十一回贤袭人娇嗔箴宝玉、俏平儿软语救贾琏：宝玉与袭人初试云雨，袭人梳洗后娇嗔箴劝；宝钗来访，听了袭人「姊妹们和气，也有个分寸礼节」的叹息，心中暗忖「倒别看错了这个丫头，听他说话，倒有些识见」，随即闲言套问其年纪家乡；黛玉借送旧帕试探宝玉，题帕三绝；平儿为贾琏瞒下「多姑娘儿」之事，软语周旋。本回 139 个节点，新增贾琏院贾赦住处一处舞台。第二十二回听曲文宝玉悟禅机、制灯谜贾政悲谶语：宝钗点《鲁智深醉闹五台山》，念出《寄生草》一支，宝玉听了「喜的拍膝画圈，称赏不已」，黛玉笑他「安静看戏罢，还没唱《山门》，你倒《妆疯》了」；元妃赐灯谜，命众人各制一谜送进，爆竹、算盘、风筝、海灯四谜皆寓不祥，贾政「心内愈思愈闷」；宝钗作七言律诗。本回 218 个节点，七张图全是第 16-21 回已有舞台，是本项目第一个零新增地图的新回目。第二十三回西厢记妙词通戏语、牡丹亭艳曲警芳心：元妃命将题咏勒石，大观园姊妹入住；黛玉葬花、宝钗扑蝶、晴雯撕扇、湘云醉眠芍药裀同在此回；黛玉在梨香院外听《西厢》「原来姹紫嫣红开遍，似这般都付与断井颓垣」而感慨；又听《牡丹亭》「则为你如花美眷，似水流年」，「不觉心动神摇」，细嚼「如花美眷，似水流年」八个字的滋味。本回 236 个节点。第二十四回醉金刚轻财尚义侠、痴女儿遗帕惹相思：贾芸、倪二醉闹馒头庵求借银；小红与贾芸互生情愫，遗下的手帕引出误会；黛玉夜访怡红院被拒于门外。本回 369 个节点。第二十五回魇魔法姊弟逢五鬼、红楼梦通灵遇双真：赵姨娘受马道婆唆使，以纸人纸鬼魇镇宝玉与凤姐；二人发狂，闹到王夫人上房，悬玉于门；癞头和尚接玉，长叹「青埂峰一别，展眼已过十三载矣」，跛足道人持念珠诵经，二人同治而愈。本回 129 个节点。第二十六回蜂腰桥设言传心事、潇湘馆春困发幽情：红玉遇贾芸，托坠儿传帕；宝玉在沁芳亭窗内听见「红玉」二字，起疑；小燕往潇湘馆送花，路过蜂腰桥；黛玉春困，宝玉念「每日家情思睡昏昏」，被邀入内吃茶。本回 130 个节点，新建潇湘馆一处舞台。第二十七回滴翠亭杨妃戏彩蝶、埋香冢飞燕泣残红：宝钗扑蝶滴翠亭，听见小红与坠儿私语，使「金蝉脱壳」嫁祸黛玉；黛玉于花冢葬花吟「侬今葬花人笑痴，他年葬侬知是谁」；宝玉在山坡听见葬花吟，二人和泪。本回 128 个节点，不新建地图。第二十八回蒋玉菡情赠茜香罗、薛宝钗羞笼红麝串：宝玉访黛玉，王夫人问药，凤姐写礼单讨红玉；宝玉往冯紫英家宴，行令唱曲，蒋玉菡解下「一条大红汗巾子」相赠——「这汗巾子是茜香国女国王所贡之物」；宝玉以红麝串相戏，宝钗羞嗔。本回 125 个节点，新建冯紫英家一处舞台。第二十九回享福人福深还祷福、痴情女情重愈斟情：张道士随贾珍入府，「当日荣国府国公的替身，曾经先皇御口亲呼为“大幻仙人”，如今现掌“道录司”印」，为宝玉提亲；清虚观打醮，神前拈了《白蛇记》《满床笏》《南柯梦》三本戏；宝黛因张道士提亲之事争执，宝玉赌气抓下通灵玉往地下一摔，黛玉抓剪子剪了宝玉身上那条穗子。本回 127 个节点，新建清虚观一处舞台。第三十回宝钗借扇机带双敲、龄官划蔷痴及局外：黛玉自悔，紫鹃劝解；宝钗借扇机带双敲；龄官于蔷薇架下以金簪划「蔷」字，「画来画去，还是个“蔷”字」，宝玉痴看，黛玉远处提醒避雨；宝玉误踢麝月，夜见怡红院血迹。本回 126 个节点，新建蔷薇架一处舞台。第三十一回撕扇子作千金一笑、因麒麟伏白首双星：袭人见了自己吐在地上的鲜血，冷了半截，引出「少年吐血，年月不保」的老话；宝玉要烫黄酒、叫山羊血黎洞丸，袭人拉住他的手劝他别闹得人皆知，改为打发小子问王太医取药，一交五更又亲自叫王济仁问方调治。端阳佳节蒲艾簪门虎符系臂，王夫人治酒席请薛家母女赏午，宝玉、黛玉、凤姐因宝钗金钏儿之事各自淡淡的，「大家坐了一坐就散了」；黛玉说「人有聚就有散，聚时欢喜，到散时岂不冷清」，宝玉却只愿常聚，怕一时散了添悲，回房长吁短叹。晴雯上来换衣服，失手把扇子跌折了股子，宝玉叹她「蠢才」，晴雯冷笑着顶回「要踢要打凭爷去」「要嫌我们就打发我们，再挑好的使」，宝玉气得浑身乱战，说出「将来有散的日子」。袭人赶来劝架，反被晴雯一句「我们」说得「脸紫胀起来」，宝玉遂说「我回太太去，你也大了，打发你出去好不好」，要去回王夫人；袭人跪下，碧痕、秋纹、麝月等众丫鬟在外听消息，一齐进来跪下，宝玉扶起袭人，坐在床上落泪：「叫我怎么样才好！这个心使碎了也没人知道。」黛玉来和劝，唤袭人「好嫂子」，一句「你死了，我作和尚去」惹出笑语。晚间宝玉带酒踉跄回院，院中已设乘凉枕榻，榻上睡的却是晴雯；她提起碧痕打发宝玉洗澡足有两三个时辰、地下的水淹着床腿的旧事，宝玉说破「爱物」之理——「比如那扇子原是扇的，你要撕著玩也可以使得，只是不可生气时拿他出气」，便递扇与她，晴雯连撕几半，宝玉在旁笑说「响的好，再撕响些」，麝月劝「少作些孽」，宝玉连她手里的扇子也夺了递去，二人拊掌大笑；宝玉道「古人云，‘千金难买一笑’，几把扇子能值几何」。次日贾母房内史湘云来，宝钗叙她爱穿宝玉的袍子靴子、黛玉叙她披大红猩猩毡斗篷在院子里扑雪人，湘云带来四个绛纹石戒指分与袭人、鸳鸯、金钏儿、平儿，黛玉冷笑道「他不会说话，他的金麒麟会说话」。贾母命她逛园子，同翠缕两人到怡红院，翠缕一路追问阴阳，湘云讲「天地间都赋阴阳二气所生」「阴阳可有什么样儿，不过是个气，器物赋了成形」，又答扇子正为阳反为阴、树叶向阳为阳背阴为阴，被翠缕问到头上生头的人、问到人有无阴阳，湘云照脸啐了一口「下流东西，好生走罢」。行至蔷薇架下，翠缕拾得一只金晃晃的首饰，是「文彩辉煌的一个金麒麟，比自己佩的又大又有文彩」，湘云擎在掌上默默不语，宝玉自那边走来，湘云忙将麒麟藏起；进怡红院后宝玉摸遍身上，「前儿得的麒麟」不见了，湘云遂放手笑道「你瞧瞧，是这个不是？」——湘云所佩者来自贾母，宝玉所遗者出自前番，两麒麟自此相认，回目所谓因麒麟伏白首双星即伏于此。本回 184 个节点，分十七段，复用怡红院、贾母院与蔷薇架三处既有舞台，未新建地图，亦未新增人物美术。第三十二回诉肺腑心迷活宝玉、含耻辱情烈死金钏：宝玉见湘云拾得麒麟，伸手便拿，湘云笑问「亏你拣著了」，宝玉答「倒是丢了印平常，若丢了这个，我就该死了」；袭人斟茶，笑说「大姑娘听见前儿你大喜了」，湘云红了脸；湘云赌咒「我要这样，就立刻死了」，又把戒指递与袭人，赞宝钗「可惜我们不是一个娘养的」；袭人求湘云做鞋，湘云提扇套子被铰之事，宝玉忙笑「前儿的那事，本不知是你做的」；有人回说「兴隆街的大爷来了」，宝玉抱怨「回回定要见我」；湘云劝他谈仕途经济，宝玉说「我这里仔细污了你知经济学问的」，又问「林姑娘从来说过这些混帐话不曾」，袭人与湘云都点头说「这原是混帐话」。黛玉在门外听见，想的是「皆由小物而遂终身」，心中「又喜又惊，又悲又叹」，一面拭泪一面抽身回去；宝玉赶上来，黛玉退后说「你又要死了！作什么这么动手动脚的」，又说自己「只是丢下了什么金，又是什么麒麟」，末了替他拭汗，宝玉说出「你放心」三字，叹的是「你皆因总是不放心的原故，才弄了一身病」，黛玉听了「如轰雷掣电」，怔怔望著他；袭人送扇赶来，宝玉错认作黛玉，说出「睡里梦里也忘不了你」，袭人吓得魄消魂散，宝玉羞得满面紫涨，夺了扇子就跑；宝钗来问「大毒日头地下，出什么神呢」，又说湘云在家作不得主，「不知他在家里怎么三更半夜的做呢」，宝钗道「你理他呢！只管叫人做去」「我替你作些如何」；忽一个老婆子来报「金钏儿姑娘好好的投井死了」；宝钗来至王夫人处，王夫人哭诉「岂不是我的罪过」，宝钗解劝「他并不是赌气投井」，回说衣服的事「我从来不计较这些」；末了宝钗取衣回来，宝玉在王夫人旁边坐著垂泪，「再看下回便知」。本回 110 个节点，分十五段，复用怡红院与王夫人院两处既有舞台，未新建地图，亦未新增人物美术。第三十三回手足耽耽小动唇舌、不肖种种大承笞挞：王夫人赏了金钏儿娘簪环并请僧人念经，宝玉会过雨村回来听见了，心中「便知金钏儿含羞赌气自尽」，进来被数落也无可回说；见宝钗进来方得便出来，「信步来至厅上」，刚转过屏门便撞见贾政。贾政训他「仍是葳葳蕤蕤」「你那些还不足，还不自在」，宝玉却「只是怔呵呵的站著」。正说着，忠顺亲王府长史官来求琪官：「若是别的戏子呢，一百个也罢了，只是这琪官随机应答，谨慎老诚」，又问「既云不知此人，那红汗巾子怎么到了公子腰里」；宝玉情急，答「听得说他如今在东郊离城二十里有个什么紫檀堡」，长史官便忙忙的走了。贾环从外院跑进来告密，说「那井里淹死了一个丫头」，贾政惊疑「我家从无这样事情，自祖宗以来，皆是宽柔以待下人」，喝令快叫贾琏、赖大、来兴。贾环贴膝跪下、回头四顾，才悄悄说出「宝玉哥哥前日在太太屋里，拉著太太的丫头金钏儿强奸不遂，打了一顿」与「那金钏儿便赌气投井死了」。贾政喝「拿宝玉！拿大棍！拿索子捆上」，又说要「我把这冠带家私一应交与他与宝玉过去」。宝玉求老姆姆送信，「快进去告诉：老爷要打我呢」，那耳聋的老妈子把「要紧」听作「跳井」，笑道「跳井让他跳去，二爷怕什么」，只回「老早的完了」。小厮把宝玉按在凳上打十来下，贾政夺过大板狠命盖了三四十下，骂「明日酿到他弑君杀父，你们才不劝不成」。王夫人赶来抱住板子，说「我如今已将五十岁的人，只有这个孽障」，「快拿绳子来先勒死我，再勒死他」；见了宝玉伤处失声「苦命的儿吓」，又想起贾珠，哭「若有你活著，便死一百个我也不管了」。凤姐、迎春、李纨闻声出来。贾母扶着丫头喘吁吁走来，在窗外就喊「先打死我，再打死他，岂不干净了」，说「我和你太太宝玉立刻回南京去」，贾政叩头哭「母亲如此说，贾政无立足之地」。凤姐骂人「还不快进去把那藤屉子春凳抬出来呢」，抬宝玉送至贾母房；王夫人哭「你替珠儿早死了，留著珠儿，免你父亲生气」，贾母命贾政出去。袭人满心委屈，走出到二门问焙茗，焙茗说「偏生我没在跟前」，「却是为琪官金钏姐姐的事」，又说「那琪官的事，多半是薛大爷素日吃醋」；众人「好生抬到他房内去」，宝玉送入怡红院床上卧好，袭人进前服侍，「且听下回分解」。本回 89 个节点，分十二段，复用王夫人院与贾母院，另新建贾政外书房一处舞台；新增忠顺府长史官与老姆姆两个角色。第三十四回情中情因情感妹妹、错里错以错劝哥哥：宝玉挨打后卧在怡红院床上，袭人含泪问伤，「怎么就打到这步田地」，又褪中衣验看，只见腿上半段青紫，都有四指宽的僵痕高了起来；宝钗托著一丸药进来，说「晚上把这药用酒研开，替他敷上」，又叹「早听人一句话，也不至今日」，话未说完便红了脸；宝玉听得心中大畅，宝钗问起打因，袭人便说出焙茗的话，宝玉怕宝钗沉心，忙拦说「薛大哥哥从来不这样的，你们不可混猜度」，宝钗心里暗忖，口头却道「你们也不必怨这个，怨那个」「据我想，到底宝兄弟素日不正，肯和那些人来往，老爷才生气」，又说「姑娘从小儿只见宝兄弟这么样细心的人」，起身辞去时嘱「明儿再来看你，你好生养著罢」，出院又说「倘或吹到老爷耳朵里，虽然彼时不怎么样，将来对景，终是要吃亏的」。宝玉昏昏默默，梦见蒋玉菡诉说忠顺府拿他之事，又见金钏儿哭说为他投井之情，半梦半醒都不在意；惊醒睁眼一看，却是林黛玉，两个眼睛肿的桃儿一般，满面泪光，宝玉反劝「你又做什么跑来！」「我这个样儿，只装出来哄他们」，黛玉抽抽噎噎只说得一句「你从此可都改了罢」，宝玉长叹「你放心，别说这样话。就便为这些人死了，也是情愿的！」。院外人报「二奶奶来了」，黛玉怕凤姐取笑，从后院子匆匆去了；凤姐来问想什么吃，薛姨妈又来了，贾母也打发人来，掌灯后宝玉睡去，周瑞媳妇、吴新登媳妇、郑好时媳妇等进来探望，袭人迎出说「婶婶们来迟了一步，二爷才睡著了」。王夫人使婆子来叫袭人，袭人交代晴雯、麝月等好生看房，来至上房；王夫人问伤问食，袭人说宝玉只嚷要吃酸梅汤，被她劝住，只吃了半碗糖腌玫瑰卤子，王夫人便唤彩云取来两瓶香露，鹅黄笺上写著「木樨清露」与「玫瑰清露」，道「那是进上的」，「你好生替他收著，别糟踏了」。王夫人又屏人细问挨打原故，袭人先答「为二爷霸占著戏子」，又说「论理，我们二爷也须得老爷教训两顿」，王夫人合掌念佛，说「我的儿，亏了你也明白，这话和我的心一样」，一句「若打坏了，将来我靠谁呢」滚下泪来；袭人乘机进言，求「以后竟还教二爷搬出园外来住就好了」，王夫人吃一大惊，袭人细说「如今二爷也大了，里头姑娘们也大了」「到底是男女之分，日夜一处起坐不方便」，王夫人如雷轰电掣的一般，正触了金钏儿之事，道「你今儿这一番话提醒了我」，又说「保全了他，就是保全了我」。袭人回来，宝玉喜试香露，因记挂黛玉，先打发袭人去宝钗处借书，又命晴雯往林姑娘处看看；晴雯说「白眉赤眼，做什么去呢」，宝玉便拿两条旧手帕交她送去，说「你放心，他自然知道」。晴雯到潇湘馆，春纤摆手说睡下了，黛玉接帕先是不解，细想一时方大悟过来，只说「放下，去罢」。黛玉体贴出帕子的意思，「不觉神魂驰荡」，令掌灯研墨，向那两块旧帕子上题诗三首：「眼空蓄泪泪空垂，暗洒闲抛却为谁？尺幅鲛鮹劳解赠，叫人焉得不伤悲！」「抛珠滚玉只偷潸，镇日无心镇日闲，枕上袖边难拂拭，任他点点与斑斑。」「彩线难收面上珠，湘江旧迹已模糊，窗前亦有千竿竹，不识香痕渍也无？」题毕照镜，腮上通红，自羡压倒桃花，却不知病由此萌。梨香院那边，袭人往宝钗处扑了个空，宝钗已在薛姨妈处；薛蟠吃酒回来，问起宝玉吃亏，薛姨妈咬著牙骂「不知好歹的东西，都是你闹的，你还有脸来问」，薛蟠赌身发誓分辩，又抓起门闩要往园里拼命，被薛姨妈一把抓住；宝钗苦劝，反被哥哥说中心事「你这金要拣有玉的才可正配」，气得哭道「妈妈你听，哥哥说的是什么话」，薛蟠赌气回房，宝钗含泪别母，回房整整哭了一夜。次日早起，宝钗出来瞧母亲，可巧遇见林黛玉独立在花阴之下，黛玉见他眼上有哭泣之状，在后面笑道「姐姐也自保重些儿。就是哭出两缸眼泪来，也医不好棒疮」，「不知宝钗如何答对，且听下回分解」。本回 176 个节点，分二十段，复用怡红院、王夫人上房、潇湘馆与梨香院四处既有舞台，未新建地图，亦未新增人物美术。</p><p>底本参考维基文库《红楼梦》，第一至十二回正文已存入项目资料；第十至十二回底本抓取后经乱码校改（累掯、黑魆魆、唿喇喇三处）；第十三至十五回底本直接入库；第十六至二十二回底本亦为维基文库原文全文，各回节点的「原文段落起句」均可在底本中逐字查得，节点正文本身亦逐字取自底本，仅引号样式作统一排版处理；第二十三回起各回底本同样入库，第二十五至三十四回为繁体本经 OpenCC 转简体，繁简差异一律保留原样、不作统一。除诗词和少量短句，页面文字为便于交互阅读的改写；空间布局、尺度与演出为设计补充。</p><p>当前节点：{step.id}；对应原文段落起句：“{step.source.paragraphLead}”。</p><p>地图均为 40×40 等距舞台。总览以列增为东、行增为南；西角门按西墙方案布置，黑油大门开在南墙偏东。西角门具体墙面是设计选择，原文明确的是去程出西角门、往东过正门、入黑油大门的顺序；回程门名未明示，本版选择由正门进入。原文中仅被提及、没有实际到访的地点不安排人物进入；第三回宝玉庙里还愿与贾政斋戒只作叙述。</p><p>美术由本地 ComfyUI 生成，经抠图与定位校准接入。服饰与建筑为原创视觉演绎，有形出场的人物均配有立绘与 Q 版图像；只在谈话中提及的家族成员保留为转述。</p></div>}
      {modal==='atlas'&&<div className="atlas-body">
        <div className="atlas-tabs" role="tablist" aria-label="册页视图">
          <button role="tab" aria-selected={atlasTab==='maps'} onClick={()=>setAtlasTab('maps')}>地图</button>
          <button role="tab" aria-selected={atlasTab==='cards'} onClick={()=>setAtlasTab('cards')}>见闻 · {unlocked.size}/{cards.length}</button>
          <button role="tab" aria-selected={atlasTab==='ledger'} onClick={()=>setAtlasTab('ledger')}>账簿 · {ledgerUnlocked.size}/{ledgerEntries.length}</button>
        </div>
        {atlasTab==='maps'?<>          {Object.values(engine.maps).map(map=><article key={map.id}><h3>{map.title}</h3><p>{map.labels.length?map.labels.map(l=>l.text).join(' · '):'西角门 · 换轿处 · 垂花门 · 穿堂插屏 · 贾母正房 · 后房门'}</p><small>40×40 格 · {Object.keys(map.anchors).length} 个剧情地点</small></article>)}
          <p className="atlas-note">金陵应天府、还愿庙宇、斋戒处为叙述提及，不是本回黛玉实际到访的场景。</p>
        </>:atlasTab==='cards'?<>
          <p className="atlas-note">地志卡随剧情读到即收入；金句卡在读到对应段落时入册；信物只在原文写明「交到手上」那一刻入册。收集的反馈都在这里，阅读时不会弹出打扰。</p>
          {tokens.length>0&&<section className="card-book">
            <h3 className="card-book-title">信物</h3>
            <div className="card-gallery pair">
              {tokens.map(card=><CardTile key={card.id} card={card} got={unlocked.has(card.id)}/>)}
            </div>
          </section>}
          {bonds.length>0&&<section className="card-book">
            <h3 className="card-book-title">归属</h3>
            <p className="atlas-note">那个年代，人也可以是「给」的。卡上标出这个人从哪里来、到了谁那里去，以及是赏给、买卖还是被夺。</p>
            <div className="card-gallery pair">
              {bonds.map(card=><CardTile key={card.id} card={card} got={unlocked.has(card.id)}/>)}
            </div>
          </section>}
          {[...cardsByBook().entries()].map(([book,list])=><section key={book} className="card-book">
            <h3 className="card-book-title">{bookNames[book]??`第${book}回`}</h3>
            <div className="card-gallery">
              {list.map(card=><CardTile key={card.id} card={card} got={unlocked.has(card.id)}/>)}
            </div>
          </section>)}
        </>:<>
          <p className="atlas-note">银两、衣物、物件、人：凡原文写明的「获得」与「给出」，都在这本账上——谁在赚钱，谁在花钱，什么东西在什么情形下、以什么价钱在谁手里转了一道。读到对应剧情，这一笔才入账。</p>
          <div className="ledger-switch" role="tablist" aria-label="账簿视角">
            <button role="tab" aria-selected={ledgerView==='people'} onClick={()=>setLedgerView('people')}>按人 · 谁赚谁花</button>
            <button role="tab" aria-selected={ledgerView==='items'} onClick={()=>setLedgerView('items')}>按物 · 流转去向</button>
          </div>
          {ledgerView==='people'?<>
          <div className="ledger-people" role="listbox" aria-label="有账目的人物">
            {ledgerPeople.map(p=>{
              const n=p.got.length+p.given.length;
              const portrait=ledgerPortrait(p.name);
              const nameClass=p.name.length>3?'long-name':'';
              // 点一个人：摊开他的卡片（像卡牌那样先看画再看账）。
              // 同时把右侧的流转链换过来——卡片关掉后，这一栏还在原处。
              // 再点一次同一个人：收起这一栏，回到「全部流转」的总账。
              // （少了这个来回切换，读者就再也回不去总账那一眼了。）
              return <button key={p.name} role="option" aria-selected={ledgerPerson===p.name} className={`cat-person ${ledgerPerson===p.name?'active':''}`}
                onClick={()=>{
                  if(ledgerPerson===p.name){setLedgerPerson(null);setPreviewCard(null);return;}
                  setLedgerPerson(p.name);setPreviewCard(personCard(p,ledgerUnlocked));
                }}>
                {/* 立绘是竖版的（宽高比 0.34～0.83），方形框里若用 cover 会把脸裁掉，
                    所以按 contain 缩放并贴着框顶，好让头完整露出来。 */}
                {portrait?<CardArt src={artImage(portrait)} alt={`${p.name}的立绘`} size="ledger" fit="contain"/>:<span className="ledger-thumb-empty" aria-hidden="true"><span className="mono">{p.name[0]}</span></span>}
                <strong className={nameClass}>{p.name}</strong>
                <small>{n} 笔{p.net!==0?` · ${p.net>0?'赚':'花'} ${Math.abs(p.net)} 两`:''}</small>
              </button>;
            })}
          </div>
          {personBook?<>
            <p className="ledger-summary">{personBook.name}：得 {personBook.got.length} 笔 · 出 {personBook.given.length} 笔{personBook.pricedIn>0?` · 入 ${personBook.pricedIn} 两`:''}{personBook.pricedOut>0?` · 支 ${personBook.pricedOut} 两`:''}{personBook.net!==0?` · 净${personBook.net>0?'赚':'花'} ${Math.abs(personBook.net)} 两`:' · 未写价的账不计净额'}</p>
            <section className="ledger-book"><h3 className="card-book-title">得到</h3>
              {personBook.got.map(({entry})=><LedgerRow key={entry.id} entry={entry} got={ledgerUnlocked.has(entry.id)} label={`${entry.from} → ${personBook.name}`}/>)}
            </section>
            <section className="ledger-book"><h3 className="card-book-title">给出</h3>
              {personBook.given.map(({entry})=><LedgerRow key={entry.id} entry={entry} got={ledgerUnlocked.has(entry.id)} label={`${personBook.name} → ${entry.to}`}/>)}
            </section>
          </>:<section className="ledger-book"><h3 className="card-book-title">全部流转 · 按剧情先后</h3>
            {ledgerEntries.map(entry=><LedgerRow key={entry.id} entry={entry} got={ledgerUnlocked.has(entry.id)} label={`${entry.from} → ${entry.to}`}/>)}
          </section>}
          </>:<>
          <p className="atlas-note">挑一样东西，看它从哪里来、经过谁的手、最后落在谁那里——什么时候、哪一回、什么情形、价格几何。在这个年代，人在账上也是被转手的一方。</p>
          <div className="ledger-people" role="listbox" aria-label="账上的物品">
            {ledgerItems.map(t=>{
              const got=t.entries.filter(e=>ledgerUnlocked.has(e.id)).length;
              // 物品贴图取这条流转链上已入账那一笔的货品图；未入账时只留空位，
              // 不提前泄露这张画对应的是什么东西。
              // 人被转手也算「物」，挂的是那个被转手的人的立绘。
              const hit=t.entries.find(e=>ledgerUnlocked.has(e.id)&&ledgerEntryArt(e));
              const art=hit?ledgerEntryArt(hit):undefined;
              const src=hit?(hit.art??artImage(art!)):undefined;
              const nameClass=t.label.length>6?'long-name':'';
              // 点一样东西：摊开它的卡片，看它从哪里来、经过谁的手、落在谁那里。
              // 再点一次同一样东西：收起这一栏，回到按物视角的列表。
              return <button key={t.key} role="option" aria-selected={ledgerItem===t.key} className={`cat-${t.category} ${ledgerItem===t.key?'active':''}`}
                onClick={()=>{
                  if(ledgerItem===t.key){setLedgerItem(null);setPreviewCard(null);return;}
                  setLedgerItem(t.key);setPreviewCard(itemCard(t,ledgerUnlocked));
                }}>
                {src?<CardArt src={src} alt={`${t.label}的货品图`} size="ledger" fit={hit?.category==='person'?'contain':'cover'}/>:<span className="ledger-thumb-empty" aria-hidden="true"><span className="mono">{t.label[0]}</span></span>}
                <strong className={nameClass}>{t.label}</strong>
                <small>{categoryNames[t.category]} · {got}/{t.entries.length} 笔</small>
              </button>;
            })}
          </div>
          {itemBook&&<section className="ledger-book">
            <h3 className="card-book-title">{itemBook.label}的流转链 · 共 {itemBook.entries.length} 笔</h3>
            {itemBook.entries.map(entry=><LedgerRow key={entry.id} entry={entry} got={ledgerUnlocked.has(entry.id)} label={`${entry.from} → ${entry.to}`}/>)}
            {(()=>{const hit=itemBook.entries.find(e=>ledgerUnlocked.has(e.id)&&ledgerEntryArt(e));
              if(!hit)return null;const art=ledgerEntryArt(hit)!;
              return <img className="ledger-art" src={hit.art??artImage(art)} alt={`${itemBook.label}的货品图`} loading="lazy" decoding="async"/>;})()}
          </section>}
          </>}
        </>}
      </div>}

      {modal==='cast'&&<div className="cast-gallery">{(Object.keys(cast) as ActorId[]).filter(id=>id!=='sedan').map(id=><article key={id}>
        <button className="gallery-portrait" aria-label={`查看${cast[id].fullName}资料`} onClick={()=>setModal(id)}><Portrait actor={id} closeup/></button>
        <strong>{cast[id].fullName}</strong><small>{cast[id].relation}</small>
        <button className="text-button" onClick={()=>{const first=story.find(s=>s.actions.some(a=>a.type==='show'&&a.actor===id));if(first){setModal(null);setAutomatic(false);setOverview(false);setTravel(null);engine.seek(first.id);}}}>定位出场 →</button>
      </article>)}</div>}
      {character&&<div className="character-detail"><div className="mini-portrait"><Portrait actor={modal as ActorId} closeup/></div><div><span className="source-badge">{character.relation}</span><p>{character.description}</p><small>人物资料与原文文本仍待底本校订。</small></div></div>}
      <div className="modal-footer"><span>阅读时，地图演出已暂停</span><button className="next-button" onClick={()=>setModal(null)}>返回故事 <Icon name="arrow"/></button></div>
    </dialog>
  </main>;
}
