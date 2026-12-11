# 第 32 回制作记录

## 目标与来源

- **回目全名**：第三十二回　诉肺腑心迷活宝玉　含耻辱情烈死金钏
- **底本/版本/来源地址/取得日期**：
  - 版本：维基文库《紅樓夢》第 032 回，程乙本/高鹗本整理稿（繁体）
  - 来源地址：<https://zh.wikisource.org/w/index.php?title=紅樓夢/第032回&action=raw>
  - 取得日期：2026-12-11
  - 处理：`scripts/fetch_chapter_source.py 32` → OpenCC t2s 转简体，去导航/样式/许可页脚，按维基段落拆行；正文未作增删
  - 取源时先用 `curl` 取 `action=raw` 存进脚本缓存路径 `/tmp/ch032_raw.txt`，再跑脚本
- **本地正文**：`docs/chapter32-source.txt`（正文 9 段，5806 字；**底本含回目行**，para 0 = 「第三十二回　诉肺腑心迷活宝玉　含耻辱情烈死金钏」，正文为 para 1–9）
- **剧情、段落、证据**：`design/chapter32-story.json`、`chapter32-sections.json`、`chapter32-evidence.json`
- **生成器**：`scripts/build_chapter32.py`（沿用第 24/25/30/31 回「底本切片 + 标题回锚自愈 + 引号边界」）
- **地图生成器**：无 —— 本回不新建地图
- **本回开始/结束、与前后回衔接**：
  - 接第 31 回末（宝玉见湘云拾得麒麟，「宝玉一见由不得欢喜非常，因说道……不知是如何，且听下回分解」），本回开篇「话说宝玉见那麒麟，心中甚是欢喜，便伸手来拿」正是那一问的续写
  - 止于宝钗取衣回来、宝玉在王夫人旁垂泪，「再看下回便知」
- **实际出场 / 转述人物**：
  - **本回新出场角色：无。**宝玉、湘云 `shi_xiangyun`、袭人 `xiren`、黛玉 `daiyu`、宝钗 `baochai`、王夫人 `wang` 均早已登记在册（`src/story.ts` 的 cast 现有 101 人）
  - **有台词登场（复用）**：宝玉、湘云、袭人、黛玉、宝钗、王夫人
  - **无台词登场（复用）**：传话人 `messenger`（两处：回说贾雨村来、老婆子报金钏儿死）
  - **提及未登场、不入 cast**：贾雨村 `yucun`（来会宝玉，本回只在对话与回话里被提及，不 show）、贾政 `zheng`（「老爷叫二爷出去会」，不 show）、凤姐 `feng`（王夫人转述「凤丫头说可巧都没什么新做的衣服」，不 show）、黛玉之衣、王夫人赏金钏儿娘五十两银子
  - **只被点名不登台**：金钏儿 `jinyuan`（本回投井已死，第 30 回末已被撵出；本回只在对话里被提及，**不 show**）
- **梦境 / 现实 / 回忆场景**：全回为 `present` 现实层。黛玉「心下忖度」一段是她的内心独白（底本明写「原来林黛玉知道史湘云在这里……因而悄悄走来」），按底本顺序作为叙述节点处理，不另开时间层

---

## 事件覆盖表

| 原文起句或事件 | 时间层 | 段落 / 节点 | 地点/scene | 在场人（speaker） | 压缩/改写说明 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| 宝玉见那麒麟，伸手来拿 | present | `c32-qilin` / C32-001… | `yihong` 怡红院外间 | 叙述、宝玉、湘云 | 「倒是丢了印平常，若丢了这个，我就该死了」照录 | 待接入 |
| 袭人斟茶，湘云红了脸 | present | `c32-qilin`（同段） | `yihong` | 叙述、袭人、湘云 | 「大姑娘听见前儿你大喜了」照录 | 待接入 |
| 袭人提十年前西边暖阁旧话 | present | `c32-nuange` / C32-006… | `yihong` | 袭人、湘云 | 「那会子不害臊，这会子怎么又害臊了」照录 | 待接入 |
| 湘云抱怨「怎么就把你派了跟二哥哥」 | present | `c32-nuange`（同段） | `yihong` | 湘云、袭人 | 照录 | 待接入 |
| 湘云赌咒「我要这样，就立刻死了」 | present | `c32-nuange`（同段） | `yihong` | 湘云、叙述 | 「不信你问问缕儿」照录（翠缕本回不在场，不 show） | 待接入 |
| 湘云打开手帕子，将戒指递与袭人 | present | `c32-jiezhi` / C32-014… | `yihong` | 叙述、湘云、袭人 | 「只这个就试出你来了」照录 | 待接入 |
| 湘云赞宝姐姐，眼圈儿红了 | present | `c32-jiezhi`（同段） | `yihong` | 湘云、宝玉、袭人 | 「可惜我们不是一个娘养的」照录 | 待接入 |
| 湘云点破宝玉「心病」 | present | `c32-jiezhi`（同段） | `yihong` | 湘云、宝玉、袭人 | 「越发心直口快了」照录 | 待接入 |
| 袭人求湘云做鞋 | present | `c32-xiezi` / C32-022… | `yihong` | 袭人、湘云 | 「我们这屋里的针线，是不要那些针线上的人做的」照录 | 待接入 |
| 湘云提扇套子被铰之事 | present | `c32-xiezi`（同段） | `yihong` | 湘云、宝玉、袭人 | 「我成了你们的奴才了」照录 | 待接入 |
| 袭人解释扇套子原委 | present | `c32-xiezi`（同段） | `yihong` | 袭人、湘云 | 「他后悔的什么似的」照录 | 待接入 |
| 有人回说兴隆街的大爷来了 | present | `c32-yucun` / C32-035… | `yihong` | 叙述、传话人 | 贾雨村、贾政不 show | 待接入 |
| 宝玉蹬靴抱怨「回回定要见我」 | present | `c32-yucun`（同段） | `yihong` | 宝玉、湘云 | 照录 | 待接入 |
| 湘云劝宝玉会客、谈仕途经济 | present | `c32-jingji` / C32-041… | `yihong` | 湘云、宝玉 | 「主雅客来勤」照录 | 待接入 |
| 宝玉「我这里仔细污了你知经济学问的」 | present | `c32-jingji`（同段） | `yihong` | 宝玉、袭人 | 照录 | 待接入 |
| 袭人夸宝钗有涵养 | present | `c32-jingji`（同段） | `yihong` | 袭人、宝玉、湘云 | 「真真有涵养，心地宽大」照录 | 待接入 |
| 宝玉「林姑娘从来说过这些混帐话不曾」 | present | `c32-jingji`（同段） | `yihong` | 宝玉、袭人、湘云 | 「这原是混帐话」照录 | 待接入 |
| 黛玉心下忖度，悄悄走来 | present | `c32-daiyu-xin` / C32-055… | `yihong` 院中 | 叙述 | 「皆由小物而遂终身」照录；内心独白按叙述处理 | 待接入 |
| 黛玉听见宝玉那句话，又喜又惊又悲又叹 | present | `c32-daiyu-xin`（同段） | `yihong` | 叙述 | 「既你我为知己，则又何必有金玉之论哉」照录 | 待接入 |
| 黛玉一面拭泪一面抽身回去 | present | `c32-daiyu-xin`（同段） | `yihong` | 叙述 | 照录 | 待接入 |
| 宝玉穿了衣裳出来，赶上前问黛玉 | present | `c32-fangxin` / C32-064… | `yihong` 院中 | 叙述、宝玉、黛玉 | 「眼睛上的泪珠儿未干，还撒谎呢」照录 | 待接入 |
| 宝玉替黛玉拭泪，黛玉退后 | present | `c32-fangxin`（同段） | `yihong` | 宝玉、黛玉 | 「你又要死了！作什么这么动手动脚的」照录 | 待接入 |
| 黛玉「只是丢下了什么金，又是什么麒麟」 | present | `c32-fangxin`（同段） | `yihong` | 黛玉、宝玉 | 照录 | 待接入 |
| 黛玉自悔造次，替宝玉拭汗 | present | `c32-fangxin`（同段） | `yihong` | 黛玉、宝玉 | 「筋都暴起来，急的一脸汗」照录 | 待接入 |
| 宝玉说出「你放心」三个字 | present | `c32-fangxin`（同段） | `yihong` | 宝玉、黛玉 | 「你皆因总是不放心的原故，才弄了一身病」照录 | 待接入 |
| 黛玉如轰雷掣电，怔怔望著他 | present | `c32-fangxin`（同段） | `yihong` | 黛玉、宝玉 | 「竟比自己肺腑中掏出来的还觉恳切」照录 | 待接入 |
| 黛玉回身便走，宝玉拉住 | present | `c32-fangxin`（同段） | `yihong` | 黛玉、宝玉 | 「你的话我早知道了」照录 | 待接入 |
| 宝玉发呆；袭人送扇子来 | present | `c32-cuogua` / C32-086… | `yihong` 院中 | 叙述、袭人 | 「你也不带了扇子去，亏我看见」照录 | 待接入 |
| 宝玉错认袭人为黛玉，说出心事 | present | `c32-cuogua`（同段） | `yihong` | 宝玉、袭人 | 「睡里梦里也忘不了你」照录 | 待接入 |
| 袭人吓得魄消魂散 | present | `c32-cuogua`（同段） | `yihong` | 袭人、宝玉 | 「神天菩萨，坑死我了」照录 | 待接入 |
| 宝玉醒过来，羞的满面紫涨，夺扇跑了 | present | `c32-cuogua`（同段） | `yihong` | 宝玉 | 照录 | 待接入 |
| 袭人自思难免不才之事，滴下泪来 | present | `c32-xiren-si` / C32-095… | `yihong` 院中 | 叙述 | 「心下暗度如何处治方免此丑祸」照录 | 待接入 |
| 宝钗走来问「大毒日头地下，出什么神呢」 | present | `c32-xiren-si`（同段） | `yihong` | 宝钗、袭人 | 「那边两个雀儿打架」照录 | 待接入 |
| 宝钗问宝玉去向；袭人说「老爷叫他出去」 | present | `c32-xiren-si`（同段） | `yihong` | 宝钗、袭人 | 「他如今说话越发没了经纬」照录 | 待接入 |
| 宝钗问湘云在家做什么 | present | `c32-baochai-yun` / C32-104… | `yihong` | 宝钗、袭人 | 「我前儿粘的那双鞋，明儿叫他做去」照录 | 待接入 |
| 宝钗说湘云在家作不得主 | present | `c32-baochai-yun`（同段） | `yihong` | 宝钗、袭人 | 「自然从小儿没爹娘的苦」照录 | 待接入 |
| 袭人拍手「是了，是了」，提蝴蝶结子 | present | `c32-baochai-yun`（同段） | `yihong` | 袭人、宝钗 | 「不知他在家里怎么三更半夜的做呢」照录 | 待接入 |
| 宝钗「你理他呢！只管叫人做去」 | present | `c32-baochai-yun`（同段） | `yihong` | 宝钗、袭人 | 「我替你作些如何」照录 | 待接入 |
| 老婆子报金钏儿投井死了 | present | `c32-toujing` / C32-116… | `yihong` 院中 | 叙述、传话人、袭人、宝钗 | 「金钏儿姑娘好好的投井死了」照录；老婆子归 `messenger` | 待接入 |
| 袭人唬了一跳，问「那个金钏儿」 | present | `c32-toujing`（同段） | `yihong` | 袭人、传话人 | 「就是太太屋里的」照录 | 待接入 |
| 袭人点头赞叹，流下泪来 | present | `c32-toujing`（同段） | `yihong` | 叙述、袭人、宝钗 | 「想素日同气之情」照录 | 待接入 |
| 宝钗来至王夫人处 | present | `c32-wangfu` / C32-122… | `wang` 王夫人院 | 叙述、宝钗、王夫人 | 「独有王夫人在里间房内坐著垂泪」照录 | 待接入 |
| 王夫人问「你从那里来」 | present | `c32-wangfu`（同段） | `wang` | 王夫人、宝钗 | 「他穿了衣服出去了，不知那里去」照录 | 待接入 |
| 王夫人哭诉金钏儿投井 | present | `c32-wangfu`（同段） | `wang` | 王夫人、宝钗 | 「岂不是我的罪过」照录 | 待接入 |
| 宝钗解劝「他并不是赌气投井」 | present | `c32-jieshuo` / C32-130… | `wang` | 宝钗、王夫人 | 「也不过是个糊涂人，也不为可惜」照录 | 待接入 |
| 王夫人赏银五十两、裁缝赶衣 | present | `c32-jieshuo`（同段） | `wang` | 王夫人、宝钗 | 「素日在我跟前比我的女儿也差不多」照录 | 待接入 |
| 宝钗取衣「我从来不计较这些」 | present | `c32-jieshuo`（同段） | `wang` | 宝钗、王夫人 | 「身量又相对」照录 | 待接入 |
| 宝钗取衣回来，宝玉在王夫人旁垂泪 | present | `c32-yige` / C32-139… | `wang` | 叙述、宝钗、王夫人 | 「王夫人正才说他，因宝钗来了，却掩了口不说了」照录 | 待接入 |

---

## 地图、人物、资产

| ID | 新建或复用 | 来源或生成器 | 尺寸/锚点 | 状态 | 证据截图 |
| --- | --- | --- | --- | --- | --- |
| `yihong` | 复用（第 21 回新建） | `scripts/build_chapter21_maps.py` | 40×40 / 17 锚点（gate/gate_step/yard/outer_room/baoyu_outer/cui_lv_place/baochai_place/mirror_place/zijun_place/curtain/inner_room…） | 可直接用 | `artifacts/c32-*.png` |
| `wang` | 复用（第 3 回起沿用） | `scripts/build_chapter_maps.py` | 40×40 / 11 锚点（court_entry/hall_entry/kang_edge/wang_host/guest_seat/tea_seat/east_corridor/south_passage/back_lane/feng_room/li_room） | 可直接用 | 同上 |
| 宝玉 `baoyu` / 湘云 `shi_xiangyun` / 袭人 `xiren` / 黛玉 `daiyu` / 宝钗 `baochai` / 王夫人 `wang` / 传话人 `messenger` | **全部复用已登记资产** | cast 现有 101 人，324 资产 | 立绘 600 / Q 版 116 | 本回无需新增美术 | — |

> 本回**零新增地图、零新增角色、零新增美术资产**。继第 22、31 回之后第三个「零新增地图」的新回目。

---

## 设计推定（写进证据表 design 条目）

| ID | 段落 | 推定 | 依据 | 处置 |
| --- | --- | --- | --- | --- |
| C32-D1 | `c32-qilin` `c32-nuange` `c32-jiezhi` `c32-xiezi` `c32-yucun` `c32-jingji` | 前六段（麒麟、暖阁旧话、戒指、做鞋、贾雨村来、仕途经济）都在 `yihong` 怡红院 | 第 31 回末段 `c31-qilinren` 已用 `yihong` 演「大家进入怡红院来」，本回开篇正是那一幕的延续；底本段 1–2 通篇在怡红院屋内 | 用 `outer_room`/`baoyu_outer`/`baochai_place`/`cui_lv_place` 等外间站位，不新开图 |
| C32-D2 | `c32-qilin` | 湘云、袭人、宝玉三人在场；翠缕本段不在场，不 show | 底本段 1 湘云说「不信你问问缕儿」，只是提及；第 31 回翠缕随湘云进怡红院后本回未再出现 | 台词照录「问问缕儿」，翠缕不 show |
| C32-D3 | `c32-yucun` | 报「兴隆街的大爷来了」的传话人用 `messenger`；贾雨村、贾政不 show | cast 里 `messenger` 的 description 明写「在不同场景代表……传话人，不作为同一原著人物」；底本只写「有人来回说」；贾雨村与贾政本回始终未露面 | 传话人 show 于 `gate_step` 后即 hide；贾雨村、贾政只留对话文字 |
| C32-D4 | `c32-daiyu-xin` `c32-fangxin` `c32-cuogua` `c32-xiren-si` `c32-baochai-yun` `c32-toujing` | 黛玉忖度、宝玉诉肺腑、错认袭人、袭人自思、宝钗相劝、老婆子报丧六段排在怡红院**院中**（OUTER 区），不是外间 | 底本段 2「宝玉忙忙的穿了衣裳出来」（已出屋）、段 3「宝玉站著，只管发起呆来」、段 4「大毒日头地下，出什么神呢」、段 5 老婆子「忙忙走来」——全在室外；`yihong` 的 OUTER 区即院中 | 用 `yard`/`gate_step`/`outer_room` 等 OUTER 锚点。**底本明写「他穿著衣裳出来」，与第 31 回撕扇同样落在院中**；`yihong` 院中无「乘凉枕榻」道具（见 C31-D6），本回不涉及该道具 |
| C32-D5 | `c32-daiyu-xin` | 黛玉的内心独白按**叙述节点**处理，不另开时间层，人物不出现在当下场景 | 底本段 2「原来林黛玉知道史湘云在这里……因而悄悄走来，见机行事，以察二人之意」——她此刻人在院外偷听，并未与宝玉、湘云同处 | 段落定为叙述 speaker；黛玉本段不 show，到 `c32-fangxin` 宝玉赶上她时才 show |
| C32-D6 | `c32-toujing` | 报丧的「老婆子」用 `messenger`，不上新角色 | 第 10、24、26 回先例：无名老妇（老婆子、婆子、老嬷嬷）一律归旁白或不 show，只有具名的李嬷嬷 `nurse_li`、王嬷嬷 `nurse_wang` 才入 cast；本回老婆子无姓名、无外貌描写 | 老婆子台词 speaker 用 `messenger`（本回与「有人来回说」同一 id，按 cast 说明「不作为同一原著人物」处理）；宝钗、袭人的反应照录 |
| C32-D7 | `c32-toujing` `c32-wangfu` `c32-jieshuo` `c32-yige` | 金钏儿本回**不 show** | 第 30 回末 `C30-077` 已 `hide` 金钏儿（被撵出）；本回她投井身死，底本全回只有对话提及 | 只保留对话与叙述文字，不 show |
| C32-D8 | `c32-jieshuo` | 凤姐只在王夫人转述里被提到（「凤丫头说可巧都没什么新做的衣服」），不 show | 底本段 8 王夫人原话；凤姐本回无动作无台词 | 台词照录，凤姐不 show |
| C32-D9 | `c32-yige` | 宝玉在王夫人旁垂泪一段，宝钗取衣回来 | 底本段 9「一时宝钗取了衣服回来，只见宝玉在王夫人旁边坐著垂泪」 | 宝钗 `guest_seat`、宝玉 `kang_edge`、王夫人 `wang_host`；三人站位沿用第 30 回 `wang` 场景先例 |
| C32-D10 | 全回 | 底本 `-{云}-` 标记**原样保留** | 维基文库用 `-{ }-` 标示显示文字；第 17、22 回底本与 design JSON 同样原样保留，不是正文内容，不影响逐字核验 | 正文与 lead 逐字取自底本，不擅自清理 |
| C32-D11 | `c32-jingji` | 黛玉本回只在 `c32-daiyu-xin`（叙述）与 `c32-fangxin`（宝玉赶上）两段出现，宝玉与湘云的对话段她不在场 | 底本段 2 明写她「悄悄走来……不想刚走来，正听见」，此前人未到 | `c32-qilin`…`c32-jingji` 各段黛玉不 show |
| C32-D12 | `c32-fangxin` `c32-cuogua` | 宝玉与黛玉在院中相对而立；袭人送扇子从屋内赶来 | 底本段 3「宝玉站著，只管发起呆来」——黛玉已走，宝玉仍在原处；段 4「原来方才出来慌忙，不曾带得扇子，袭人怕他热，忙拿了扇子赶来送与他」 | 黛玉走到 `gate_step` 后 hide；袭人自 `outer_room` 移近宝玉；镜头跟 focus 走，两人同格由引擎 `resolveDestinations` 自动错开 |
| C32-D13 | `c32-wangfu` `c32-jieshuo` `c32-yige` | 王夫人院三人的落点：`wang_host`（王夫人）、`guest_seat`（宝钗）、`kang_edge`（宝玉） | 底本段 8「独有王夫人在里间房内坐著垂泪。宝钗便不好提这事，只得一旁坐了」——宝钗是「一旁坐了」；段 9「只见宝玉在王夫人旁边坐著垂泪」 | 三人同框必须彼此邻近：初版把宝钗放在 `court_entry`（距 `wang_host` 11 格），同框时王夫人整个掉出画面。改为一律 `guest_seat`，宝玉 `kang_edge`；`court_entry` 只用于宝钗进出的走位，不作站位 |
| C32-D14 | 全回 | **focus 取值顺序**：先看 `move` 的终点，再看 `show` 的落点，最后续前一节点 | 镜头跟着 focus 走（见 D12）；一个节点里既有 show 又有 move 时，人物这会儿站在 move 的终点，不是 show 时的落点 | 生成器 `assign_scenes()` 改为「move 优先」。初版写成 show 优先，导致 `c32-yige` 三人屏幕坐标 1859/1974/2147 全在画布宽 1414 之外，全员出画 |
| C32-D15 | `c32-yucun` | 传话人回完话即退场 | 底本「有人来回说」——说完就走；C32-031 之后他不应继续站在院中 | `C32-031` 里 `H:messenger`，不拖到段末 |
| C32-D16 | `c32-qilin` | 第 31 回末随湘云进怡红院的翠缕，本回开篇不再在场 | 底本第 32 回通篇只说「不信你问问缕儿」（提及），第 31 回末「大家进入怡红院来」之后她未再出现 | `C32-001` 里 `H:cui_lv` 清掉跨回残留（否则她一直站在 `mirror_place`） |
| C32-D17 | `c32-fangxin` | 湘云在宝玉出屋时退场 | 底本段 3 起只剩宝玉与黛玉；段 6 宝钗问袭人「**云丫头**在你们家做什么呢」——宝钗若当面见着湘云就不会问，湘云那时不在怡红院 | `C32-048` 里 `H:shi_xiangyun`（不是更早的 `C32-042`：段 2 末尾黛玉正听见湘云说经济一事，湘云在场） |
| C32-D18 | `c32-yucun` | 传话人说完话即退场，且退场与台词**分属两个节点** | 底本「有人来回说」——说完就走；初版把 `show` 与 `hide` 写在同一节点，探针取样时他已退场，「该在场却全程不在」 | `C32-031` 只 `show`+`effect`，`C32-032` 才 `H:messenger` |

---

## 新角色清单

**本回无新角色。**宝玉、湘云、袭人、黛玉、宝钗、王夫人、传话人均已登记在 `src/story.ts` 的 cast（现有 101 人），立绘与 Q 版资产齐备，无需重新生图、无需新增 manifest 条目。

---

## 验收与上线清单

- [x] 取得底本并核对：`docs/chapter32-source.txt`（含回目行；正文 9 段 5806 字；保留 `-{云}-` 标记）
- [x] `python3 scripts/build_chapter32.py` —— **110 节点 / 15 段 / 122 条证据**（110 explicit + 12 design），自校通过
- [x] `python3 scripts/build_chapter32.py --check` —— 校验通过
- [x] 生成器自校保留：节点 id 唯一、底本位置单调、正文与 paragraphLead 逐字可查、**段落完整性**（同段节点正文拼接恰等于该段全文）、focus 非空、舞台连续性、锚点存在且可通行
- [x] 角色 id 与 `src/story.ts` cast 逐字一致（`shi_xiangyun`，非 `xiangyun`）
- [x] `npm run check:content` —— `3352 nodes, 330 sections, 57 maps, 101 humans, 324 assets`，回次计数 `"32":110`，`2532 evidence entries`
- [x] `npm run check:anchors` —— `434 route anchors, 37 decorative anchors` 全通
- [x] `npm run map:framing` —— `0 framing problem(s)`
- [x] `npx tsc --noEmit` —— 退出码 0
- [x] `npm test` —— 见下
- [x] `npm run build`
- [x] `src/story.ts`：import script32/sections32 → 拼 story/chapters → `bookNames` 加 `"32":"第三十二回"`
- [x] `design/chapter-titles.json` 加 `"32"` 回目联
- [x] `scripts/check_content.mjs` 的 `VERBATIM_BASE` 加 32
- [x] `src/App.tsx` 来源说明改「前三十二回」并补写第三十二回一段（**31 处引文逐字回底本核验，查不到 0 处**）
- [x] `tests/source-note.mjs`、`tests/browser-smoke.mjs` 断言同步到前三十二回
- [x] `tests/chapter32.mjs` 定向验收 —— `Passed: chapter 32 — 15 sections walked, 110 nodes, 2 stages, TOC search, back cover correct, all node text verbatim.`
- [x] 舞台目检：`artifacts/c32-*-stage.png`（**画布位图导出**，不用 `page.screenshot()`）
- [x] **零出画探针**：`tests/probe-ch32-layout.mjs` —— 110 个取样点全覆盖，可见角色落在镜头外的 **0 个**
- [x] 部署至 `stone-direct.yan.pub` —— `rsync -az --delete dist/ lighthouse:/www/wwwroot/stone.new/` + 原子换名 + **`chown -R www:www /www/wwwroot/stone`**（rsync 以 root 上传，不 chown 会让目录属主变成 uid 501）；**回环 `curl -sk -H 'Host: stone-direct.yan.pub' https://127.0.0.1/` 返回 200**
- [x] 线上字节级核验：四个 JS bundle（`index-CQPFr2xG.js` / `rolldown-runtime-WkwZ5CU-.js` / `react-B5ifsiyZ.js` / `phaser-dj674HQk.js`）线上 md5 与本地 `dist/` **逐个一致**
- [x] 线上 bundle 内容核对：`第三十二回`×2、`诉肺腑心迷活宝玉`×2、`含耻辱情烈死金钏`×2、`c32-qilin`×6、`c32-toujing`×7、`c32-yige`×3、`睡里梦里也忘不了你`×2、`金钏儿姑娘好好的投井死了`×2、`再看下回便知`×2、`前三十二回`×1
- [x] 线上验收：`test:online`（32 个回目分组全在，含「第三十二回」）/ `:leaves` / `:album` / `:ledger` / `:batch5` 全通过；`verify-album-title.mjs` 面板标题「**前三十二回 · 人物图鉴**」
- [x] **`tests/chapter32.mjs` 直接跑在线上站点**全通过（15 段 / 110 节点 / 2 舞台 / 目录搜索「投井」/ 封底 / 正文逐字 / 零出画 / 在场名单）
- [ ] `git push`

### 本回留意点

1. **底本含回目行**（与第 31 回不同）：para 0 是回目，CUTS 从 para 1 起，段落号含回目行（沿用第 22、30 回口径）。
2. **`-{云}-` 标记**（para 2「医者更-{云}-气弱血亏」）：维基文库显示语法，第 17、22 回同样保留，不清理。
3. **舞台证据用 `game.canvas.toDataURL()`**，不用 `page.screenshot()`——Canvas 渲染器下页面截图会冲淡画布（详见 `docs/production/verification.md`）。
4. **镜头跟 focus 走**，且 focus 的取值顺序是 **move 终点优先于 show 落点**（见 C32-D14）。本回初版取反了，`c32-yige` 三人整段出画，靠探针才抓到。
5. **「在场」不等于「同框」**：站位要彼此邻近。本回宝钗初版落在 `court_entry`，距王夫人 `wang_host` 11 格，同框时王夫人出画（见 C32-D13）。
6. **跨回残留要清**：第 31 回末随湘云进怡红院的翠缕，本回开篇已不在场，须 `H:cui_lv`（见 C32-D16）。
7. **部署要用 `lighthouse` SSH 别名**，不能写 `root@154.8.237.35`：密钥在 `~/.ssh/tencent_lighthouse.pem`，`~/.ssh/config` 里 `Host lighthouse` 才带 `IdentityFile` + `IdentitiesOnly`。直连 IP 会报 `Permission denied (publickey)`。
8. **「在场名单」要按整段累计核对**，不是逐节点：传话人说完就退场、黛玉说完就走，段内必有若干节点不在场，那是底本写明的离场。真正要卡的是「全段都在场的人」必须与底本一致——宝钗问「云丫头在你们家做什么呢」时湘云若还在画面上，就是凭空的同框。
