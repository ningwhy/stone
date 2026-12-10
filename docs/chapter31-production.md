# 第 31 回制作记录

## 目标与来源

- **回目全名**：第三十一回　撕扇子作千金一笑　因麒麟伏白首双星
- **底本/版本/来源地址/取得日期**：
  - 版本：维基文库《紅樓夢》第 031 回，程乙本/高鹗本整理稿（繁体）
  - 来源地址：<https://zh.wikisource.org/w/index.php?title=紅樓夢/第031回&action=raw>
  - 取得日期：2026-12-11
  - 处理：`scripts/fetch_chapter_source.py 31` → OpenCC t2s 转简体，去导航/样式/许可页脚，按维基段落拆行；正文未作增删
  - ⚠️ 取源时遇维基限流（返回 Wikimedia Error 页）。**先用 `curl` 取 `action=raw` 存进脚本缓存路径 `/tmp/ch031_raw.txt`，再跑脚本**才拿到正文。
- **本地正文**：`docs/chapter31-source.txt`（正文 7 段，**底本不含回目行**；段落按维基段落拆分，para 0 为首段「话说袭人见了自己吐的鲜血在地」）
- **剧情、段落、证据**：`design/chapter31-story.json`、`chapter31-sections.json`、`chapter31-evidence.json`
- **生成器**：`scripts/build_chapter31.py`（沿用第 24/25/30 回「底本切片 + 标题回锚自愈 + 引号边界」）
- **地图生成器**：无 —— 本回不新建地图
- **本回开始/结束、与前后回衔接**：
  - 接第 30 回末（宝玉误踢袭人、夜间秉灯照见地下口鲜血），本回开篇「话说袭人见了自己吐的鲜血在地」正是那一口血；第 30 回制作记录里的伏笔在此兑现
  - 止于宝玉见了湘云拾得的那只金麒麟，「宝玉一见由不得欢喜非常，因说道……不知是如何，且听下回分解」——底本在此断叙，第 32 回再续
- **实际出场 / 转述人物**：
  - **本回新出场角色：无。**晴雯、翠缕、碧痕、秋纹、麝月、佳蕙、湘云、鸳鸯均早已登记在册（`src/story.ts` 的 cast 现有 101 人）
  - **有台词登场（复用）**：宝玉、袭人、晴雯、黛玉、湘云 `shi_xiangyun`、翠缕 `cui_lv`、麝月 `she_yue`、宝钗、贾母、王夫人、迎春
  - **有台词登场（复用，本回首次开口）**：碧痕 `bihen`、秋纹 `qiuwen`、佳蕙 `jiahui` 皆在 cast，本回只在动作里出场（跪求、拾扇）
  - **提及未登场、不入 cast**：周奶娘（两次应答，台词归旁白）、薛姨妈（在席但全回无动作无台词）、王济仁（问方后不再出场）、贾母所赐麒麟之来历只在前回想及
  - **只被点名不登台**：鸳鸯、金钏儿、平儿（湘云报戒指名单）
- **梦境 / 现实 / 回忆场景**：全回为 `present` 现实层。宝钗叙湘云穿宝玉衣裳、黛玉叙湘云披斗篷扑雪人，均是席上对谈追述旧事，不另开时间层，人物不出现在当下场景

---

## 事件覆盖表

| 原文起句或事件 | 时间层 | 段落 / 节点 | 地点/scene | 在场人（speaker） | 压缩/改写说明 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| 袭人见自己吐的血，冷了半截 | present | `c31-tuxue` / C31-001… | `yihong` 怡红院里间 | 叙述、袭人、宝玉 | 「少年吐血，年月不保」照录 | 已接入 |
| 宝玉问症，袭人勉强笑答 | present | `c31-tuxue`（同段） | `yihong` | 宝玉、袭人 | 「好好的，觉怎么呢！」照录 | 已接入 |
| 宝玉要烫黄酒、叫山羊血黎洞丸 | present | `c31-wenbing` / C31-004… | `yihong` | 叙述、宝玉 | 底本原句照录 | 已接入 |
| 袭人拉其手劝，别闹得人皆知 | present | `c31-wenbing`（同段） | `yihong` | 叙述、袭人 | 「正经明儿你打发小子问问王太医去」照录 | 已接入 |
| 宝玉斟茶给袭人漱口；一交五更叫王济仁 | present | `c31-wenbing` / C31-006… | `yihong` | 叙述、宝玉 | 底本原句照录 | 已接入 |
| 端阳佳节，王夫人治酒席赏午 | present | `c31-duanwu` / C31-010… | `dinner` 贾母院 | 叙述 | 「蒲艾簪门，虎符系臂」照录 | 已接入 |
| 宝玉没精打彩，黛玉懒懒，凤姐随气色 | present | `c31-duanwu`（同段） | `dinner` | 叙述 | 四人反应照录 | 已接入 |
| 「大家坐了一坐就散了」 | present | `c31-duanwu`（同段） | `dinner` | 叙述 | 照录 | 已接入 |
| 黛玉论「人有聚就有散」 | present | `c31-wuxing` / C31-016… | `yihong` | 叙述、黛玉 | 「聚时欢喜，到散时岂不冷清」照录 | 已接入 |
| 宝玉只愿常聚，怕散了添悲；回房长吁短叹 | present | `c31-wuxing`（同段） | `yihong` | 叙述 | 照录 | 已接入 |
| 晴雯换衣失手跌折扇股 | present | `c31-shanzi` / C31-020… | `yihong` | 叙述、宝玉、晴雯 | 「蠢才，蠢才！」照录 | 已接入 |
| 晴雯冷笑着顶回「要踢要打凭爷去」 | present | `c31-shanzi`（同段） | `yihong` | 晴雯 | 「再挑好的使」照录 | 已接入 |
| 宝玉气得「将来有散的日子」 | present | `c31-shanzi`（同段） | `yihong` | 宝玉 | 照录 | 已接入 |
| 袭人赶来劝，被晴雯一句「我们」刺到 | present | `c31-banchao` / C31-026… | `yihong` | 叙述、袭人、晴雯 | 「脸紫胀起来」照录 | 已接入 |
| 宝玉说要撵晴雯，起身要走 | present | `c31-tanzhou` / C31-033… | `yihong` | 宝玉、袭人、晴雯 | 「我回太太去，你也大了」照录 | 已接入 |
| 袭人跪下，碧痕秋纹麝月等一齐跪下 | present | `c31-guiqian` / C31-048… | `yihong` | 叙述、宝玉、袭人 | 「这个心使碎了也没人知道」照录 | 已接入 |
| 黛玉来和劝，唤袭人「好嫂子」 | present | `c31-daiyu` / C31-052… | `yihong` | 叙述、黛玉、袭人、宝玉 | 「你死了，我作和尚去」照录 | 已接入 |
| 薛大爷请，宝玉赴宴尽席而散 | present | `c31-guijiu` / C31-067… | `yihong` → `dinner` | 叙述 | 底本原句照录 | 已接入 |
| 晚间带酒回院，榻上睡的却是晴雯 | present | `c31-sifan` / C31-069… | `yihong` **院中** | 叙述、宝玉、晴雯 | 底本原句照录 | 已接入 |
| 晴雯提碧痕打发洗澡、水淹床腿旧事 | present | `c31-sifan`（同段） | `yihong` | 晴雯、宝玉 | 照录 | 已接入 |
| 宝玉说破「爱物」之理，递扇与晴雯 | present | `c31-sifan` / C31-082… | `yihong` | 宝玉 | 「你要撕著玩也可以使得」照录 | 已接入 |
| 晴雯连撕几半，宝玉「响的好，再撕响些」 | present | `c31-sifan`（同段） | `yihong` | 叙述、宝玉、晴雯 | 照录 | 已接入 |
| 麝月劝「少作些孽」，扇子被夺去也撕 | present | `c31-sifan`（同段） | `yihong` | 麝月、宝玉、晴雯 | 照录 | 已接入 |
| 「千金难买一笑，几把扇子能值几何」 | present | `c31-sifan`（同段） | `yihong` | 宝玉 | 照录 | 已接入 |
| 次日午间湘云来，宝钗叙她爱穿宝玉衣裳 | present | `c31-xiangyun` / C31-092… | `dinner` | 贾母、王夫人、湘云、宝钗、黛玉 | 照录 | 已接入 |
| 黛玉叙她披斗篷扑雪人；迎春嫌她爱说话 | present | `c31-jiezhi` / C31-100… | `dinner` | 宝钗、迎春、王夫人、贾母、湘云 | 周奶娘台词归旁白 | 已接入 |
| 湘云带四个绛纹石戒指分与四人 | present | `c31-jiezhi`（同段） | `dinner` | 叙述、湘云、宝玉、黛玉 | 鸳鸯金钏儿平儿只被点名 | 已接入 |
| 黛玉「他的金麒麟会说话」 | present | `c31-jiezhi`（同段） | `dinner` | 黛玉、宝玉 | 照录 | 已接入 |
| 贾母命湘云逛园去 | present | `c31-qujing` / C31-128… | `dinner` | 贾母 | 照录 | 已接入 |
| 翠缕一路问阴阳，湘云讲阴阳二气 | present | `c31-yinyang` / C31-130… | `qiangwei` 蔷薇架（园路） | 叙述、湘云、翠缕 | 「不过是个气，器物赋了成形」照录 | 已接入 |
| 翠缕问扇子、树叶、虫蚁有无阴阳 | present | `c31-yinyang`（同段） | `qiangwei` | 翠缕、湘云 | 照录 | 已接入 |
| 湘云照脸啐「下流东西，好生走罢」 | present | `c31-yinyang`（同段） | `qiangwei` | 湘云、翠缕 | 照录 | 已接入 |
| 蔷薇架下翠缕拾得金晃晃的首饰 | present | `c31-qilin` / C31-165… | `qiangwei` | 叙述、湘云、翠缕 | 「文彩辉煌的一个金麒麟」照录 | 已接入 |
| 湘云擎在掌上默默不语；宝玉来，湘云藏起 | present | `c31-qilin`（同段） | `qiangwei` | 湘云、翠缕、宝玉 | 照录 | 已接入 |
| 怡红院中宝玉摸遍身上，麒麟不见了 | present | `c31-qilinren` / C31-173… | `yihong` | 宝玉、袭人、湘云 | 「前儿得的麒麟」照录 | 已接入 |
| 湘云放手「你瞧瞧，是这个不是？」 | present | `c31-qilinren`（同段） | `yihong` | 湘云、宝玉 | 两麒麟相认，底本断于「且听下回分解」 | 已接入 |

---

## 地图、人物、资产

| ID | 新建或复用 | 来源或生成器 | 尺寸/锚点 | 状态 | 证据截图 |
| --- | --- | --- | --- | --- | --- |
| `yihong` | 复用（第 21 回新建） | `scripts/build_chapter21_maps.py` | 40×40 / 17 锚点（yard/gate_step/outer_room/xiren_kang/baoyu_kang/curtain/inner_room） | 可直接用 | `artifacts/c31-*.png` |
| `dinner` | 复用（贾母院宴集） | `scripts/build_chapter_maps.py` | 40×40 / 13 锚点（grandmother_greet/wang_place/tea_place/baoyu_greet/daiyu_place/feng_place/yingchun_place） | 可直接用 | 同上 |
| `qiangwei` | 复用（第 30 回新建） | `scripts/build_chapter30_maps.py` | 40×40 / 5 锚点（garden_path/fence_hole/outside_trellis/under_trellis/rose_bush） | 可直接用 | 同上 |
| 晴雯 `qingwen` / 翠缕 `cui_lv` / 碧痕 `bihen` / 秋纹 `qiuwen` / 麝月 `she_yue` / 佳蕙 `jiahui` / 湘云 `shi_xiangyun` | **全部复用已登记资产** | cast 现有 101 人，324 资产 | 立绘 600 / Q 版 116 | 本回无需新增美术 | — |

> 本回**零新增地图、零新增角色、零新增美术资产**。这是继第 22 回之后第二个「零新增地图」的新回目。

---

## 设计推定（写进证据表 design 条目）

| ID | 段落 | 推定 | 依据 | 处置 |
| --- | --- | --- | --- | --- |
| C31-D1 | `c31-tuxue` `c31-wenbing` | 袭人吐血、问药、五更请医三段都在 `yihong`（怡红院里间） | 底本段 1「因此只在榻上由宝玉去伏侍」「一交五更……将王济仁叫来，亲自确问」，与第 30 回「夜间秉灯照见地下口鲜血」同一处所 | 用 `xiren_kang`/`baoyu_kang`，不新开图 |
| C31-D2 | `c31-duanwu` | 端阳赏午用 `dinner`（贾母院 · 后房与晚膳） | 底本段 2「午间，王夫人治了酒席，请薛家母女等赏午」；席上人正好落在 `dinner` 的各锚点 | 六人照底本点名入席；贾母本回未出席，不 show |
| C31-D3 | `c31-duanwu` | 薛姨妈在席但无动作无台词，不上台 | 底本只说「请薛家母女等赏午」，此后全回再无一字写她；按「只被提及的人物不凭空加入当下场景」的先例处理 | 叙述保留「薛家母女」，薛姨妈不 show |
| C31-D4 | `c31-banchao` `c31-tanzhou` | 周奶娘不入 cast，台词归旁白（沿用第 30 回靛儿先例） | 底本段 6「宝钗笑向那周奶妈道……周奶娘笑道」，本回无外貌、无动作描写 | speaker 用 narrator；宝钗那一句仍用 `baochai` |
| C31-D5 | `c31-tanzhou` `c31-guiqian` | 碧痕、秋纹、麝月随众丫头进屋跪求 | 底本段 4「碧痕，秋纹，麝月等众丫鬟……便一齐进来都跪下了」；三人皆已在 cast | 照录并 show；用 `mirror_place`/`zijun_place`/`baochai_place` 三处外间站位 |
| C31-D6 | `c31-sifan` | 撕扇一段在怡红院**院中**乘凉枕榻，不是里间 | 底本段 6「晚间回来……只见院中早把乘凉枕榻设下，榻上有个人睡著」，后文「袭人麝月都洗了澡」「大家乘凉」也在院中 | 用 `yard`（晴雯）与 `baoyu_outer`（宝玉）两处相邻站位。**「院中乘凉枕榻」这个道具本项目没有**：`yihong` 的床榻 `plain-kang` 在里间（INNER），院中只有 `qin-room`/`tea-table`/`round-stool`/`lamp-stand` 一套夏日外间陈设；故此排在 OUTER 区（外间），有人进区则屋面掀开（`zoneOccupied` 判定），读作敞着通风的夏夜。「院中」二字与底本原文有出入，属设计推定 |
| C31-D7 | `c31-sifan` | 麝月的扇子被宝玉夺去给晴雯撕，麝月只出一次声 | 底本段 6「一把将他手里的扇子也夺了递与晴雯」「这是怎么说，拿我的东西开心儿？」 | 照录台词并 show；不把她写成争风吃醋 |
| C31-D8 | `c31-yinyang` | 论阴阳一段复用 `qiangwei`（蔷薇花架），不新建大观园园路图 | 底本段 7「出来便往大观园来……便往怡红院来找袭人」「一面走，一面走，刚到蔷薇架下」；第 30 回已建 `qiangwei` | 用 `garden_path`→`fence_hole`→`outside_trellis`→`under_trellis`→`rose_bush`；荷花与石榴底本未指名地点，不另设图 |
| C31-D9 | `c31-qilin` `c31-qilinren` | 宝玉丢的麒麟正是第 29 回从贾母处揣走的那一只 | 第 29 回底本：贾母「看见有个赤金点翠的麒麟」，宝玉「将那麒麟忙拿起来揣在怀里」；本回翠缕拾得「比自己佩的又大又有文彩」的金麒麟，正与湘云宫绦上的那枚相对 | 只演底本写到的「遗落—拾得—相认」，不追写后文回目 |
| C31-D10 | `c31-wuxing` | 底本引号不配对处照录不改 | 维基文库本回段 3 作「他说，”人有聚就有散……所以倒是不开的好。”」，开引用成了闭引号；第 24、29 回底本同类写法 | 正文与 lead 逐字取自底本，只做「弯引号→直角引号」的排版替换 |
| C31-D11 | `c31-jiezhi` | 鸳鸯、金钏儿、平儿只在湘云报戒指名单时被点名，不登台 | 底本段 6 湘云说「袭人姐姐一个，鸳鸯姐姐一个，金钏儿姐姐一个，平儿姐姐一个」；四人此刻都不在场 | 只保留叙述与名单文字，不 show |
| C31-D12 | `c31-qilin` | 捡麒麟一段的走位：湘云先到架下，翠缕拾得后送回，二人再与宝玉会合 | 底本段 7「刚到蔷薇架下，湘云道：你瞧那是谁掉的首饰」——说这句话时她已在架下；翠缕随后跑去拾起，再「拿来我看」「请看」交到湘云手里 | 湘云 C31-165 移到 `under_trellis`；翠缕 C31-166 走到 `rose_bush` 拾物、C31-169 送回 `under_trellis`；C31-172 二人同往 `fence_hole` 与宝玉会合。**这样排是因为镜头跟着 focus 走**：focus 落在 `rose_bush` 时，留在 `outside_trellis` 的湘云会整个掉出画面。同一锚点两人同到时由引擎 `resolveDestinations` 自动分到相邻空格 |

---

## 新角色清单

**本回无新角色。**晴雯、翠缕、碧痕、秋纹、麝月、佳蕙、湘云均已登记在 `src/story.ts` 的 cast（现有 101 人），立绘与 Q 版资产齐备，无需重新生图、无需新增 manifest 条目。

---

## 验收与上线清单

- [x] 取得底本并核对：`docs/chapter31-source.txt`（7 段；维基限流时先 curl 缓存 `/tmp/ch031_raw.txt`）
- [x] `python3 scripts/build_chapter31.py` —— **184 节点 / 17 段 / 196 证据（184 explicit + 12 design）**，自校通过
- [x] `python3 scripts/build_chapter31.py --check` —— 校验通过
- [x] 生成器自校保留：节点 id 唯一、底本位置单调、正文与 paragraphLead 逐字可查、focus 非空、舞台连续性、锚点存在且可通行
- [x] 角色 id 与 `src/story.ts` cast 逐字一致（`shi_xiangyun`，非 `xiangyun`；`check:content` 已拦过一次并修正）
- [x] `npm run check:content` —— 3242 节点 / 315 段 / 57 图 / 101 人 / 324 资产 / 2410 证据
- [x] `npm run check:anchors` —— 434 路线锚点全通
- [x] `npm run map:framing` —— 0 framing problem(s)
- [x] `npx tsc --noEmit` —— 通过
- [x] `npm test` —— 通过
- [x] `npm run build` —— 通过
- [x] `src/story.ts`：import script31/sections31 → 拼 story/chapters → `bookNames` 加 `"31":"第三十一回"`
- [x] `design/chapter-titles.json` 加 `"31"` 回目联（底本不含回目行，取通行本回目）
- [x] `scripts/check_content.mjs` 的 `VERBATIM_BASE` 加 31
- [x] `src/App.tsx` 来源说明改「前三十一回」并补写第三十一回一段（25 处引文已逐字回底本核验）
- [x] `tests/source-note.mjs`、`tests/browser-smoke.mjs` 断言同步到前三十一回
- [x] `tests/chapter31.mjs` 定向验收（逐段推进 / 目录搜索「撕扇」/ 封底 / 正文逐字出自底本）
- [x] 舞台目检：`artifacts/c31-*-stage.png`（画布位图导出，见下「坑 3」）逐段核对人物站位与道具
- [x] 部署至 `stone-direct.yan.pub`（2026-12-11，`rsync -az --delete dist/ → /www/wwwroot/stone.new/` → 原子换名，回环 curl 返 200）
- [x] 线上验收：`test:online`（回目分组含「第三十一回」，31 组）/ `:leaves` / `:album` / `:ledger` / `:batch5` 全通过；`verify-album-title.mjs` 面板标题「前三十一回 · 人物图鉴」；`tests/chapter31.mjs` 直接跑在线上站点全通过（17 段 / 184 节点 / 3 舞台 / 目录搜索 / 封底 / 正文逐字）

### 本回踩过的坑

1. **角色 id 与 cast 不一致**：`xiangyun` 不是合法 actor id（cast 里是 `shi_xiangyun`）。`check:content` 直接拦下 40 余处。修法是改**生成器**再重生成，不手改 JSON。
2. **「原文与改编」说明里的引文必须逐字回底本核**：
   - 「古人云，『千金难买一笑』」——底本内层用的是 `‘’`，写成 `『』` 归一后与底本对不上，必须照抄底本的引号形状；
   - 「因麒麟伏白首双星」——**底本不含回目行**，这个回目在底本里查不到，只能不带引号写，或改用通行本回目。这正是 `tests/source-note.mjs` 存在的理由。
3. ★ **`page.screenshot()` 不能当舞台画面的证据**：本项目用 Phaser 的 **Canvas 渲染器**，
   这台无头 Chrome 上页面截图会把画布冲淡——同一坐标，画布像素是 `(192,182,150)`（黛玉身上的衣色），
   页面截图却是 `(244,240,221)`（背景）。曾据此误判「贾母院场景空无一物、人物没画出来」，
   差点去改本来正常的渲染代码。
   **要看舞台就导画布**：`window.__mapScene.game.canvas.toDataURL('image/png')`，
   它与 `getImageData` 一致，是当前帧的真实画面。`tests/chapter31.mjs` 的 `stageShot()` 就是这么做的，
   产物 `artifacts/c31-*-stage.png` 才是舞台证据；`artifacts/c31-*.png` 只留 UI 外壳。
   另注：VLM 读低分辨率截图里的中文标签会**编造**地名（「凝晖堂」「迎探惜处」等在项目里根本不存在），
   核对标签要靠画布位图或直接读运行时状态，不要靠截图上的字。
