# 第 33 回制作记录

## 目标与来源

- **回目全名**：第三十三回　手足耽耽小动唇舌　不肖种种大承笞挞
- **底本/版本/来源地址/取得日期**：
  - 版本：维基文库《紅樓夢》第 033 回，程乙本/高鹗本整理稿（繁体）
  - 来源地址：<https://zh.wikisource.org/w/index.php?title=紅樓夢/第033回&action=raw>
  - 取得日期：2026-12-11
  - 处理：`scripts/fetch_chapter_source.py 33` → OpenCC t2s 转简体，去导航/样式/许可页脚，按维基段落拆行；正文未作增删
  - 取源时维基限流返回 Wikimedia 错误页，**清缓存重试并把 URL 里的中文标题百分号编码**后取回
- **本地正文**：`docs/chapter33-source.txt`（正文 10 段，4798 字；**底本含回目行**，para 0 = 「第三十三回　手足耽耽小动唇舌　不肖种种大承笞挞」，正文为 para 1–10）
- **剧情、段落、证据**：`design/chapter33-story.json`、`chapter33-sections.json`、`chapter33-evidence.json`
- **生成器**：`scripts/build_chapter33.py`（沿用第 24/25/30/31/32 回「底本切片 + 标题回锚自愈 + 引号边界」）
- **地图生成器**：`scripts/build_chapter33_map.py` —— 新建「贾政外书房」
- **本回开始/结束、与前后回衔接**：
  - 接第 32 回末（宝钗取衣回来、宝玉在王夫人旁垂泪，「再看下回便知」），本回开篇「却说王夫人唤他母亲上来，拿几件簪环当面赏与」正是王夫人处置金钏儿后事
  - 止于袭人进前来经心服侍，「且听下回分解」
- **梦境 / 现实 / 回忆场景**：全回为 `present` 现实层。宝玉「一心总为金钏儿感伤，恨不得此时也身亡命殒，跟了金钏儿去」是内心想法，按叙述节点处理，不另开时间层。

---

## 美术缺口盘点（2026-12-11 实测）

盘点方法：`node --experimental-strip-types -e "import('./src/story.ts')"` 读出 cast（102 条），
与 `public/assets/rongguo/manifest.json` 的 `assets`（324 条）逐条比对
`-portrait` / `-chibi` 成对情况。

### 既有角色资产：全部齐备，零缺口

| 角色 | id | portrait | chibi |
| --- | --- | --- | --- |
| 王夫人 | `wang` | ✓ 248×600 | ✓ 45×116 |
| 宝玉 | `baoyu` | ✓ 346×600 | ✓ 50×116 |
| 宝钗 | `baochai` | ✓ 319×600 | ✓ 49×116 |
| 贾政 | `zheng` | ✓ 349×600 | ✓ 57×116 |
| 贾母 | `grandmother` | ✓ 296×600 | ✓ 52×116 |
| 王熙凤 | `feng` | ✓ 190×600 | ✓ 45×116 |
| 迎春 | `yingchun` | ✓ | ✓ |
| 李纨（李宫裁） | `liwan` | ✓ 258×600 | ✓ 43×116 |
| 薛姨妈 | `xueyima` | ✓ 247×600 | ✓ 49×116 |
| 香菱 | `xiangling` | ✓ 166×600 | ✓ 71×116 |
| 袭人 | `xiren` | ✓ 241×600 | ✓ 46×116 |
| 史湘云 | `shi_xiangyun` | ✓ 188×600 | ✓ 76×116 |
| 贾环 | `jia_huan` | ✓ 169×600 | ✓ 66×116 |
| 贾琏 | `jia_lian` | ✓ 180×600 | ✓ 48×116 |
| 焙茗 | `ming_yan` | ✓ | ✓ |
| 传话人 / 丫鬟 / 引路嬷嬷 | `messenger` / `maid` / `guide` | ✓ | ✓ |

> cast 102 人中 101 人资产成对；唯一「缺」的是 `sedan`（轿子道具，非人物，本就无立绘）。

### 关键辨认：**琪官不必新造**

- 第 28 回底本明写蒋玉菡自认「就是我的小名儿」——**琪官即蒋玉菡**。
- cast 里 `jiang_yuhan` 的 relation 已写「唱小旦的伶人 · **艺名琪官**」，资产齐备（215×600 / 53×116）。
- 本回琪官**本人不出场**（长史官来要人，宝玉提紫檀堡），只用其名号 → 复用 `jiang_yuhan` 或只在对话里提及，**不生图**。

### 关键辨认：**底本「来兴」≠ cast 里的「来升」**

- cast 的 `lai_sheng` = **来升**，relation「宁国府总管」，第 10/14/16 回有戏。
- 第 33 回底本作「快叫**贾琏、赖大、来兴**」——**来兴**是荣府家仆，与宁国府的来升是两个人。
- **不得错配**。本回新造 `lai_xing`（来兴），`lai_sheng` 保留原义不参与本回。

### 新角色清单（4 人，各需 立绘 + Q 版 = 8 个资产）

| id | 中文名 | 底本依据 | 是否有台词 | 决定 |
| --- | --- | --- | --- | --- |
| `changshi` | 忠顺府长史官 | para 2「却是忠顺府长史官」；para 3 有 7 处台词与冷笑 | **有**（7 段） | **新造**。王府官宦，辨识度要求高 |
| `laomumu` | 老姆姆 | para 5「只见一个老姆姆出来」；「老婆子偏生又聋」 | **有**（2 段） | **新造**。「耳聋」是情节关键，需要自己的脸 |
| `laida` | 赖大 | para 4「喝令快叫贾琏、赖大、来兴」 | 无 | **新造**（用户决定）：荣府有名字的家仆，将来别回可能用得上 |
| `lai_xing` | 来兴 | para 4 同上 | 无 | **新造**（用户决定）：与 `lai_sheng` 来升严格区分 |

### 不登台、不生图的人物（按项目惯例「只被提及的人物不凭空加入当下场景」）

| 人物 | 底本情形 | 处理 |
| --- | --- | --- |
| 贾珠 | para 7 王夫人哭唤「便叫著『贾珠』哭道」，已死 | 只在对话里被提及，不 show、不生图 |
| 金钏儿 | para 1 王夫人处置后事；para 4 贾环告状；已死 | 只被提及，不 show（第 32 回已 hide，本回不复活） |
| 赵姨娘 | para 4 贾环「我听见我母亲说」 | 只被提及，不 show |
| 琪官／蒋玉菡 | para 2/3 长史官索要；para 10 焙茗提「琪官金钏姐姐的事」 | 只被提及，不 show（复用 `jiang_yuhan` 资产备用） |
| 雨村 | para 1「会过雨村回来听见了」 | 只被提及，不 show |
| 贾珠 | 同上 | 同上 |
| 小厮 / 掌板人 / 众门客 | para 4/6/7 | 群像，归 `messenger` 或旁白 |
| 婆子（抬春凳的） | para 8 | 群像，归 `guide`／`messenger` |

> **说明**：本回底本写「**老姆姆**」而不写「老婆子」，且「老姆姆」三字在第 33 回前从未出现过（第 10/24/26/32 回的「老婆子」是无名群体）。本回老姆姆有独立台词与「耳聋」这一关键性格，故按具名角色新造，不归 `messenger`。

---

## 事件覆盖表

| 原文起句或事件 | 时间层 | 段落 / 节点 | 地点/scene | 在场人（speaker） | 压缩/改写说明 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| 王夫人赏金钏儿娘簪环、命僧人念经 | present | `c33-kuiyin` | `wang` 王夫人院 | 叙述、王夫人 | 底本从「却说王夫人唤他母亲上来」起 | 待接入 |
| 宝玉知金钏儿自尽，五内摧伤 | present | `c33-kuiyin`（同段） | `wang` | 叙述、宝玉 | 「恨不得此时也身亡命殒」照录 | 待接入 |
| 宝玉被王夫人数落，无可回说 | present | `c33-kuiyin`（同段） | `wang` | 叙述、宝玉、王夫人 | 照录 | 待接入 |
| 宝钗进来，宝玉方得便出来 | present | `c33-kuiyin`（同段） | `wang` | 叙述、宝钗、宝玉 | 照录 | 待接入 |
| 宝玉低头感叹，撞见贾政 | present | `c33-zhuangjian` | `jiazheng_study` 外厅 | 叙述、宝玉、贾政 | 「站住！」照录 | 待接入 |
| 贾政训斥「仍是葳葳蕤蕤」 | present | `c33-zhuangjian`（同段） | `jiazheng_study` | 贾政、宝玉 | 照录 | 待接入 |
| 宝玉怔呵呵的站著 | present | `c33-zhuangjian`（同段） | `jiazheng_study` | 叙述 | 照录 | 待接入 |
| 忠顺府长史官来求琪官 | present | `c33-qiguan` | `jiazheng_study` 书房 | 长史官、贾政 | 「若是别的戏子呢，一百个也罢了」照录 | 待接入 |
| 贾政命唤宝玉 | present | `c33-qiguan`（同段） | `jiazheng_study` | 叙述、贾政、宝玉 | 照录 | 待接入 |
| 宝玉哭辩「连『琪官』两个字不知为何物」 | present | `c33-qiguan`（同段） | `jiazheng_study` | 宝玉、贾政 | 照录 | 待接入 |
| 长史官问红汗巾子 | present | `c33-qiguan`（同段） | `jiazheng_study` | 长史官、宝玉 | 「既云不知此人，那红汗巾子怎么到了公子腰里」照录 | 待接入 |
| 宝玉说紫檀堡，长史官走 | present | `c33-qiguan`（同段） | `jiazheng_study` | 宝玉、长史官 | 照录 | 待接入 |
| 贾政命宝玉「不许动」 | present | `c33-qiguan`（同段） | `jiazheng_study` | 叙述、贾政 | 照录 | 待接入 |
| 贾环带小厮乱跑，贾政喝令「快打，快打」 | present | `c33-jiahuan` | `jiazheng_study` 外厅 | 叙述、贾政、贾环 | 照录 | 待接入 |
| 贾环报金钏儿投井 | present | `c33-jiahuan`（同段） | `jiazheng_study` | 贾环、贾政 | 「那井里淹死了一个丫头」照录 | 待接入 |
| 贾政惊疑「我家从无这样事情」 | present | `c33-jiahuan`（同段） | `jiazheng_study` | 贾政 | 照录 | 待接入 |
| 贾政命叫贾琏、赖大、来兴 | present | `c33-jiahuan`（同段） | `jiazheng_study` | 叙述、贾政 | 赖大/来兴只报名字 | 待接入 |
| 贾环悄悄告状「拉著太太的丫头金钏儿强奸不遂」 | present | `c33-jiahuan`（同段） | `jiazheng_study` | 贾环、贾政 | 照录 | 待接入 |
| 贾政喝「拿宝玉来」，扬言剃发自了 | present | `c33-jiahuan`（同段） | `jiazheng_study` | 贾政 | 「我把这冠带家私一应交给他」照录 | 待接入 |
| 宝玉求老姆姆送信 | present | `c33-liumu` | `jiazheng_study` 院 | 宝玉、老姆姆 | 「快进去告诉：老爷要打我呢」照录 | 待接入 |
| 老姆姆耳聋，把「要紧」听作「跳井」 | present | `c33-liumu`（同段） | `jiazheng_study` | 老姆姆、宝玉 | 「跳井让他跳去，二爷怕什么」照录 | 待接入 |
| 宝玉被按在凳上打十来下 | present | `c33-dafu` | `jiazheng_study` 书房 | 叙述、贾政、宝玉 | 「堵起嘴来，著实打死！」照录 | 待接入 |
| 贾政夺板狠命盖三四十下 | present | `c33-dafu`（同段） | `jiazheng_study` | 贾政 | 「明日酿到他弑君杀父」照录 | 待接入 |
| 王夫人赶来抱住板子 | present | `c33-wangfu-lai` | `jiazheng_study` | 王夫人、贾政 | 「我如今已将五十岁的人」照录 | 待接入 |
| 王夫人哭贾珠 | present | `c33-wangfu-lai`（同段） | `jiazheng_study` | 叙述、王夫人 | 「若有你活著，便死一百个我也不管了」照录 | 待接入 |
| 凤姐、迎春、李纨出来 | present | `c33-wangfu-lai`（同段） | `jiazheng_study` | 叙述、凤姐、迎春、李纨 | 惟有宫裁放声哭 | 待接入 |
| 贾母来「先打死我，再打死他」 | present | `c33-jiamu-lai` | `jiazheng_study` | 贾母、贾政、王夫人 | 「我和你太太宝玉立刻回南京去」照录 | 待接入 |
| 贾政跪下认罪 | present | `c33-jiamu-lai`（同段） | `jiazheng_study` | 贾政、贾母 | 照录 | 待接入 |
| 凤姐骂人抬藤屉子春凳 | present | `c33-jiamu-fang` | `dinner` 贾母院 | 凤姐、众人 | 「打的这么个样儿，还要搀著走」照录 | 待接入 |
| 抬宝玉送至贾母房 | present | `c33-jiamu-fang`（同段） | `dinner` | 叙述 | 照录 | 待接入 |
| 王夫人哭贾珠，贾政退出去 | present | `c33-jiamu-fang`（同段） | `dinner` | 王夫人、贾政 | 「你替珠儿早死了」照录 | 待接入 |
| 薛姨妈等同在，袭人满心委屈 | present | `c33-xiiren` | `dinner` | 叙述、袭人、宝钗、香菱、湘云、薛姨妈 | 照录 | 待接入 |
| 袭人出二门问焙茗原故 | present | `c33-xiiren`（同段） | `yihong` 二门 | 袭人、焙茗 | 「你也不早来透个信儿」照录 | 待接入 |
| 焙茗说「是为琪官金钏姐姐的事」 | present | `c33-xiiren`（同段） | `yihong` | 焙茗、袭人 | 「那琪官的事，多半是薛大爷素日吃醋」照录 | 待接入 |
| 抬宝玉入怡红院床上卧好 | present | `c33-xiiren`（同段） | `yihong` | 叙述、众人 | 「好生抬到他房内去」照录 | 待接入 |
| 袭人进来经心服侍 | present | `c33-xiiren`（同段） | `yihong` | 叙述、袭人 | 「问他端的。且听下回分解」照录 | 待接入 |

---

## 地图、人物、资产

| ID | 新建或复用 | 来源或生成器 | 尺寸/锚点 | 状态 | 证据截图 |
| --- | --- | --- | --- | --- | --- |
| `wang` | 复用（第 3 回起沿用） | `scripts/build_chapter_maps.py` | 40×40 / 11 锚点 | 可直接用 | `artifacts/c33-*.png` |
| `jiazheng_study` | **新建** | `scripts/build_chapter33_map.py` | 40×40 / 19 锚点（院 6、厅 6、书房 7） | 已建成（院墙、花圃关闭、壳 visibility=exterior） | `artifacts/c33-*.png` |
| `dinner` | 复用（贾母院 · 后房与晚膳） | `scripts/build_chapter_maps.py` | 40×40 / 13 锚点 | 可直接用 | 同上 |
| `yihong` | 复用（怡红院，第 21 回新建） | `scripts/build_chapter21_maps.py` | 40×40 / 17 锚点 | 可直接用 | 同上 |
| 长史官 `changshi` / 老姆姆 `laomumu` / 赖大 `laida` / 来兴 `lai_xing` | **新建 4 人** | 本地 MLX 后端（ComfyUI 离线时的替代） | 立绘 ×600 / Q 版 ×116；成品 197×600/52×116、174×600/51×116、213×600/58×116、199×600/59×116 | 已入库（8 资产） | `artifacts/c33-*.png` |

> `yucun`（京城 · 贾政书房）**不动**：那是第 8 回雨村求见用的小书房，只有 4 个锚点，
> 撑不起第 33 回责打宝玉的十余人场面，故另建 `jiazheng_study`。

---

## 设计推定（写进证据表 design 条目）

| ID | 段落 | 推定 | 依据 | 处置 |
| --- | --- | --- | --- | --- |
| C33-D1 | `c33-kuiyin` | 开篇在王夫人院，金钏儿的母亲与僧人都不登台 | 底本段 1「却说王夫人唤他母亲上来，拿几件簪环当面赏与，又吩咐请几众僧人念经超度」——王夫人处置金钏儿后事；「他母亲磕头谢了出去」；「几众僧人」只是吩咐。 | 王夫人 `wang_host`、宝玉 `guest_seat`；金钏儿母亲、僧人归旁白，不 show。 |
| C33-D2 | `c33-kuiyin` | 宝玉为金钏儿感伤是内心活动，按叙述节点处理，不另开时间层 | 底本段 1「心中早又五内摧伤……恨不得此时也身亡命殒，跟了金钏儿去」；「如今见了他父亲说这些话，究竟不曾听见，只是怔呵呵的站著」。 | 段落 speaker 为叙述；宝玉不另演「寻死」，只在文本里留出这句。 |
| C33-D3 | `c33-zhuangjian` | 宝玉与贾政相撞在贾政外书房的**厅**上，不在书房里 | 底本段 1「信步来至厅上。刚转过屏门，不想对面来了一人正往里走，可巧儿撞了个满怀」——宝玉在厅，贾政从里往外走。 | 新图 `jiazheng_study` 的厅（A2 区）：宝玉 `hall_step`、贾政 `hall_center`；屏门 `screen_gate` 即「刚转过屏门」那一步。 |
| C33-D4 | `c33-qiguan` | 长史官是王府属官，服饰须与府中仆役明显不同 | 底本段 2「却是忠顺府长史官」；段 3 屡次「冷笑道」——官身，且言语倨傲。 | 立绘按官宦设计：青灰或赭石官袍、束发，不着府中布衣；**新角色 `changshi`，本回首次登场**。 |
| C33-D5 | `c33-qiguan` | 长史官说完就走，不留在场上 | 底本段 3「说著，便忙忙的走了」。 | `C33-022` 里 `H:changshi`；此后段只剩贾政与宝玉。 |
| C33-D6 | `c33-jiahuan` | 贾环从外院跑进厅上，不是从书房里出来 | 底本段 4「才回身，忽见贾环带著几个小厮一阵乱跑」——贾政刚送走长史官回身，贾环从别处跑回。 | 贾环 `show` 于 `hall_step`（厅门内侧），随后被喝令站住。 |
| C33-D7 | `c33-jiahuan` | 贾环「贴膝跪下」「回头四顾」体现他的鬼祟，小厮们随即退开 | 底本段 4「忙上前拉住贾政的袍襟，贴膝跪下道……说到这里，便回头四顾一看」；「贾政知意，将眼一看众小厮，小厮们明白，都往两边后面退去」。 | 贾环在贾政近旁；小厮群用 `messenger` 表示，本段不 show（退开即可）。 |
| C33-D8 | `c33-jiahuan` | 赖大与来兴只被报名字，不登台 | 底本段 4「喝令快叫贾琏、赖大、来兴」——一句带过，无台词无动作。**注意底本作「来兴」，与 cast 里的 `lai_sheng`（来升，宁国府总管）是两个人**。 | 本回不 show（无动作无台词）。**按用户决定**：新角色 `laida` / `lai_xing` 已登记进 `src/story.ts` 的 cast 并入库立绘+Q 版各一套，供将来回目使用；`tests/engine.test.ts` 的 `notYetOnStage` 表把二人登记为「资产已入库、尚未登台」。 |
| C33-D9 | `c33-liumu` | 老姆姆从里头出来，在厅上与宝玉相遇 | 底本段 5「正在厅上干转，怎得个人来往里头去捎信……只见一个老姆姆出来」——她从内往外走，又回到「厅上」。 | 老姆姆 `show` 于 `hall_step`；**新角色 `laomumu`**。她不归 `messenger`：「老姆姆」是底本给的名字，且「耳聋」是情节关键。 |
| C33-D10 | `c33-dafu` | 打宝玉在书房里，贾政未离开这片区域 | 底本段 6「只见贾政的小厮走来，逼著他出去了。贾政一见，眼都红紫了」——贾政「回身」送过长史官后仍在原处。 | 新图书房（A3 区）：贾政 `study_host`、宝玉 `bench`（受刑的凳子）、掌板小厮 `keeper`、门客 `onlooker`。 |
| C33-D11 | `c33-wangfu-lai` | 王夫人从院外冲进来；凤姐、迎春、李纨在她之后从外圈赶来 | 底本段 7「王夫人不敢先回贾母，只得忙穿衣出来……忙忙赶往书房中来」；「此时里面的人闻得王夫人出来，那李宫裁王熙凤与迎春姊妹早已出来了」。 | 王夫人 `court_gate` → 沿路线冲进 `study_entry`；凤姐 `feng_arrive`、迎春 `yingchun_arrive`、李纨 `liwan_arrive` 都在**院中空地**（各占一格，避开院角花石遮挡），不与板子位重叠。 |
| C33-D12 | `c33-wangfu-lai` | 贾珠已死，只被王夫人哭唤，不登台 | 底本段 7「因哭出『苦命儿』来，忽又想起贾珠来，便叫著『贾珠』哭道」。 | 只在对话与叙述里出现，不 show、不生图。 |
| C33-D13 | `c33-jiamu-lai` | 贾母由丫头扶着走来，声音先从窗外传来 | 底本段 7「只听窗外颤巍巍的声气说道……只见贾母扶著丫头，喘吁吁的走来」。 | 贾母 `grandmother_arrive`（院中 (22,29)，避开迎春的落点）→ 沿路线进 `study_entry`；报信的丫鬟用 `maid`（cast 里的「通报丫鬟」）。 |
| C33-D14 | `c33-jiamu-lai` | 贾母说要「回南京去」时，轿马只是场面话，本回并未成行 | 底本段 7「说著便令人去看轿马」「一面只令快打点行李车轿回去」；但本回结尾宝玉仍躺在怡红院。 | 只作叙述，不 show 轿子；`sedan` 资产本回不派上用场。 |
| C33-D15 | `c33-jiamu-fang` | 抬宝玉的藤屉子春凳是在贾母房里抬出来的 | 底本段 8「还不快进去把那藤屉子春凳抬出来呢」——凤姐骂的是要去贾母房拿凳子的人。 | 书房段先演凤姐骂人（`c33-tai-deng`），再切到贾母院（`c33-jiamu-fang`）；抬凳的人用 `messenger`。 |
| C33-D16 | `c33-xiiren-men` | 袭人问焙茗是在**怡红院二门**，不是院子里 | 底本段 10「便越性走出来到二门前，令小厮们找了焙茗来细问」；「二门」即怡红院的院门。 | 用 `yihong` 的 `gate` / `gate_step`；问完回 `outer_room` / `kang`。 |
| C33-D17 | `c33-xiiren-men` | 薛姨妈、宝钗、香菱、湘云在贾母房里围着，不进怡红院 | 底本段 10「此时薛姨妈同宝钗、香菱、袭人、史湘云也都在这里」——「这里」指贾母房。 | 五人 `show` 于 `dinner` 的 `grandmother_greet` / `baoyu_greet` / `daiyu_place` / `tea_place` / `yingchun_place`；袭人随后才出走。 |
| C33-D18 | `c33-qiguan` | 琪官即蒋玉菡，本回只被提及，不登台、不新造角色 | 底本段 2–3 长史官索要「做小旦的琪官」；**第二十八回底本写明蒋玉菡自认「就是我的小名儿」**；cast 里 `jiang_yuhan` 的 relation 已写「唱小旦的伶人 · 艺名琪官」。 | 琪官、金钏儿、赵姨娘、雨村本回全部只被提及，不 show。 |

---

## 新角色清单

**本回新增 4 人，各需立绘 + Q 版一对**：

| id | 中文名 | 定位 | 立绘要点 |
| --- | --- | --- | --- |
| `changshi` | 长史官 | 忠顺亲王府属官 | 官袍（青灰/赭石），束发或乌纱；面容清瘦、嘴角带冷讽 |
| `laomumu` | 老姆姆 | 府中耳聋老妇 | 粗布褙子、灰白头发、佝偻；表情是听岔了的茫然 |
| `laida` | 赖大 | 荣府总管（管家） | 体面长衫，中年富态，手常拢袖；不凶相 |
| `lai_xing` | 来兴 | 荣府家仆 | 短褐，青年或壮年，站得笔直；与 `lai_sheng`（来升，宁国府总管）的画风须明显区分（来升见 manifest 真值） |

> 赖大与来兴在第 33 回只被报名字、无台词无动作。按用户决定先入库资产与
> `cast` 条目，本回**不登台**（不进 show 序列），供将来回目使用。
> `tests/engine.test.ts` 的 `notYetOnStage` 表显式登记二人为「资产已入库、尚未登台」：
> 他们不能悄悄漏掉 show；将来哪一回给了动作，测试会反向要求把名字从表里删掉。

---

## 美术生产记录（2026-12-31）

- **后端**：ComfyUI `192.168.4.66:8188` 仍不可达，改用 `local-image-studio` 的**本机 MLX 后端**
  （`scripts/gen_ch33_characters.py`；`qwen-image-2.1-turbo`，网关 `127.0.0.1:8766`，t2i 约 13s/张）。
  抠图 `qwen21 --variant bg-removal` 直调 CLI `--transparent`（约 30s/张）。
- **踩过的两个坑**：
  1. 本机 CLI `--transparent` 默认按 1024×1024 出图；源图 768×1152 必须显式传 `--width/--height`，否则抠图被拉成正方形、人物变宽。
  2. 透明输出在左右两列（x=0 与 x=W-1）各留 1px 窄条杂散像素（alpha≥110），会把脚底锚点拽到 x=0（老姆姆 Q 版实测 anchor=[0,991]）。`scripts/calibrate_ch33_chars.py` 用 `clearRectangles` 先清两侧 8px 边条再测脚底锚点，锚点写入 `art/calibration.json`。
- **种子**：`changshi 10233110/111`、`laomumu 10233120/121`、`laida 10233130/131`、`lai_xing 10233140/141`（奇数为 Q 版）。源图/抠图在 `art/source/`、`art/matted/`。
- **校准**：立绘 height 600、Q 版 height 116，Q 版 `bodyCompress split=0.42 × 底部行 factor=0.64`；`art/calibration.json` 312 条。
- **成品**：`scripts/register_ch33_chars.py` 按 `build_art_assets.py` 的同一几何写 `public/assets/rongguo/{id}-{kind}.png` → `node scripts/build_webp.mjs` → manifest 定点插入 8 条（`identity` 含 character/features/seed/faceBox，`hash`=webp md5[:12]）→ `art/alpha-report.json` 追加 8 条（`solidAlpha250Ratio ≥ .89`、`faintAlphaRatio < .07` 通过）。
- **faceBox**：自动检测（肤色掩码）只是提案，按 3×/8× 坐标栅格图目视重标后写入 `art/identity/auto-face-boxes.json`：
  `changshi [76,22,125,80]/[9,26,45,60]`、`laomumu [78,22,132,88]/[2,14,45,56]`、`laida [68,28,121,90]/[8,22,48,55]`、`lai_xing [83,20,130,80]/[5,15,51,56]`。
- **朝向**：`facing_assets.py --refresh --only <8 keys>` 测 6 张，`laomumu-portrait`、`lai_xing-chibi` 目视裁决为 `right`（`scripts/build_facing.py` REVIEWED）；`design/character-facing.json` 179 条、`docs/production/facing-list.md` 106 人。
- **目检记录（这次实际核对的项目）**：四人成品 8 张的轮廓透明、身体未被拉宽、脚底锚点落在靴底、脸部特征（长史官清瘦冷笑/乌纱官袍，老姆姆白发佝偻/布褙，赖大富态总管/长衫，来兴短褐青年）与设计表一致；图鉴裁成脸部特写在 `character-identities.mjs` 通过。

---

## 舞台与取景修正记录（2026-12-31）

首轮 `tests/chapter33.mjs` 的「零出画」「在场名单」两条断言失败（24 节点出画），逐项排查后改了五处：

1. **建筑壳的可见性写反**：`build_chapter33_map.py` 给 `main-hall` 的 `visibility` 写成了 `interior`，于是「屋里站人 → roofOff → 壳反而罩下来」，贾环在厅阶被整座厅屋压在下面（截图上找不到人）。改为壳类一律 `exterior`：屋顶在时见屋，屋里有人即整壳隐去，露出地板、陈设和人物。
2. **院墙与花圃**：新图原来 `walls=[]` 且未写 `flowerbeds`，渲染落回荣国府七块旧花圃（院子里浮着两块绿毯子）且只有大棋盘。现加一圈院墙（南面留院门），显式 `flowerbeds=false`。
3. **贾政送客与出屋**：`C33-023` 原 `M:zheng:study_host>study_center` 让贾政挤到宝玉身上、随后留在书房；改为 `study_host>study_entry>hall_center`（底本「一面送那长史官……一直送那官员去了」）。`C33-035` 改 `H:zheng` + `M:baoyu:study_center>study_entry>hall_center`（底本「宝玉正在厅上干转」），不再让贾政在厅上看着宝玉搬救兵。
4. **受刑凳位置**：`bench` 原在 `(23,22)`（厅 A2），与底本段 6「贾政在书房里喝令按在凳上、自己夺板子打」不合，贾政（书房 book案）与宝玉隔着一道屏门。移到 `(22,16)`（书房 A3，书案右前）。`bench` 进 A3 后 `study_host`/`bench` 同框成为打骂现场。
5. **取景与落点**：
   - 三进大图一屏只能装约 1570×900 世界像素，成组场景由 `scripts/build_chapter33.py` 的 `FOCUS_OVERRIDE` 指定取景锚点：024-034、055-058、060-073 取 `hall_center`；074-080（贾母房）取 `grandmother_place`；088-090（怡红院里外间）取 `curtain`。
   - 院中三人/贾母各占一格并避开院角花石：`feng_arrive (16,28)`、`yingchun_arrive (18,28)`、`liwan_arrive (20,29)`、`grandmother_arrive (22,29)`（原 `(23,29)/(22,30)` 会被 `garden-rock (24,28)` 与花树遮住，且贾母落点被迎春占着会被挤到旁边）。
   - 段界：`C33-057`「忽听丫鬟来说：老太太来了」归入 `c33-jiamu-lai`（原在 `c33-wangfu-lai` 尾，报信丫鬟 maid 与贾母段同在场）。
   - 测试读取方式：镜头会跟着行走的人走，长路中途其余人本就不必在框里；测试在推进后先点「跳过移动」等 150ms 再读「零出画」，量的是落定后的舞台。

---

## 验收与上线清单

- [x] 取得底本并核对：`docs/chapter33-source.txt`（含回目行；正文 10 段 4798 字）
- [x] 美术缺口盘点：既有 101 人资产全齐；琪官=蒋玉菡不新造；底本「来兴」≠ cast「来升」；新造 4 人
- [x] `python3 scripts/build_chapter33.py` —— 89 节点 / 12 段 / 107 条证据，自校通过
- [x] `python3 scripts/build_chapter33.py --check` —— 校验通过
- [x] 生成器自校：节点 id 唯一、底本位置单调、正文与 paragraphLead 逐字可查、段落完整性、focus 非空、舞台连续性、锚点存在且可通行
- [x] 角色 id 与 `src/story.ts` cast 逐字一致（新增 `changshi`/`laomumu`/`laida`/`lai_xing`）
- [x] 新角色美术：4 人 ×（立绘 + Q 版）= 8 个资产，抠图、校准、manifest 与 cast 登记（2026-12-31，本机 MLX 后端）
- [x] `npm run check:content`（3441 节点 / 105 人 / 332 资产 / 第 33 回 89 节点）/ `check:anchors`（453 锚点全通）/ `map:framing`（0 问题）/ `npx tsc --noEmit`（0）
- [x] `npm test` 104/104（含 `engine.test.ts` 的 `notYetOnStage` 登记）
- [x] `npm run build`
- [x] `src/story.ts`：import script33/sections33 → 拼 story/chapters → `bookNames` 加 `"33":"第三十三回"`
- [x] `design/chapter-titles.json` 加 `"33"` 回目联
- [x] `design/scene-places.json` 加 `jiazheng_study` 方位
- [x] `scripts/check_content.mjs` 的 `VERBATIM_BASE` 加 33
- [x] `src/App.tsx` 来源说明改「前三十三回」并补写第三十三回一段
- [x] `tests/source-note.mjs`、`tests/browser-smoke.mjs` 断言同步到前三十三回
- [x] `tests/chapter33.mjs` 定向验收（12 段 89 节点逐段推进、零出画、在场名单、逐字底本、目录搜索、封底）
- [x] 舞台目检：`artifacts/c33-*-stage.png`（画布位图导出）；另用探针核对了 C33-029/044/063/072 四张的在场者可见性（**不是**只凭断言通过）
- [x] 部署至 `stone-direct.yan.pub` 并线上验收（2026-12-31）—— `rsync -az --delete dist/ lighthouse:/www/wwwroot/stone.new/` → `rm -rf stone.prev && mv stone stone.prev && mv stone.new stone && chown -R www:www stone`；回环 `curl -sk -H 'Host: stone-direct.yan.pub' https://127.0.0.1/` 返 **200**；四个 bundle + index.html 的 md5 线上与本地 `dist/` **逐个一致**；`test:online` / `:leaves` / `:album` / `:ledger` / `:batch5` / `verify-album-title.mjs`（`面板标题: 前三十三回 · 人物图鉴`、`图鉴人数: 105`）全通过
- [x] `git push` —— `6a04a25`（第33回上线），`82ef40e..6a04a25 main -> main`

### 验收实跑记录（2026-12-31，最终数据）

- `npm run check:content` → `3441 nodes, 342 sections, 58 maps, 105 humans, 332 assets; … "33":89; 2639 evidence entries in 17 table(s)`。
- `npx tsc --noEmit` → exit 0；`npm run check:anchors` → `453 route anchors, 37 decorative anchors` 全通；`npm run map:framing` → `0 framing problem(s)`。
- `npm test` → **104 / 104 pass，0 fail**（约 9.2 分钟）。
- `npm run build` → 成功（`prune_dist: removed 332 PNG files (65.0 MB)`）。
- `TEST_URL=http://127.0.0.1:5188 tests/chapter33.mjs` → `Passed: chapter 33 — 12 sections walked, 89 nodes, 4 stages, TOC search, back cover correct, no one off-camera, cast matches the source, all node text verbatim.`（最终地图/调度数据下的第 3 次运行；前两次失败与修复见「舞台与取景修正记录」）。
- `tests/browser-smoke.mjs` → `Passed: all 354 nodes, 58 maps, … corrupt-save recovery.`
- `tests/source-note.mjs` → `OK 来源说明：7614 字，覆盖第 20-33 回全部段落；137 处引文全部在底本中逐字可查`。
- `tests/character-identities.mjs` → `Passed: 105 versioned portraits, 全部 105 张带 faceBox 并已裁成脸部特写…`（manifest 196 个 identity 块）。
- `tests/actor-facing.mjs` → `Passed: 88 walking frames and 573 speaker portraits (53 of them emotion variants) agree with design/character-facing.json (51 actors).`

### 舞台目检记录（2026-12-31，最终截图）

`artifacts/c33-c33-*-stage.png` 12 段各一张（画布位图导出）。本轮实际核对的项目：

- `kuiyin`：王夫人、宝钗在「王夫人起居处」；`zhuangjian`：贾政在书房、宝玉在屏门厅上；
  `qiguan`：长史官立于书房（官袍乌纱）、贾政在书案；`jiahuan`：贾环在屏门旁、贾政在厅椅、宝玉在书房；
  `liumu`：老姆姆在厅上屏门旁、宝玉在其后；`dafu`：贾政与宝玉同在书房、受刑凳在书案右前；
  `wangfu-lai`：王夫人、宝玉、贾政在书房-厅，屏门与书房书架同框；
  `jiamu-lai`：凤姐、迎春、李纨、贾母在院中空地，王夫人从院门方向入镜；`tai-deng`：院中三人 + 厅/书房四人同框；
  `jiamu-fang`：贾母、王夫人、宝玉、贾政、传话人在贾母房；`xiiren`：薛姨妈、宝钗、香菱、袭人、史湘云、王夫人、贾母在贾母房（围桌群像，标签有轻微重叠）；
  `xiiren-men`：袭人在怡红院后门/墙根，软帘、怡红院标签在册；封底舞台：宝玉在里间、袭人在怡红院门。
- 逐张核对的四项：①该段在场名单里每个人都看得见（无被建筑壳/花石/屋顶盖住）；②地图标签名（「贾政外书房 · 厅」「书房」「屏门」「外院」等）与 `maps/*.tmj` 的 object name 一致；③人物朝向与 `design/character-facing.json` 相符；④旧图 `wang`/`yihong` 的花圃是它们原有的，`jiazheng_study` 无「绿花圃」残留。
- 未逐张核对的项目：台词对白框与立绘的实际屏幕排版（由 `tests/chapter33.mjs` 的文字/立绘断言覆盖，未另逐张目检）。

### 本回留意点

1. **底本含回目行**：para 0 是回目，CUTS 从 para 1 起。
2. **琪官 = 蒋玉菡**（第 28 回底本「就是我的小名儿」），别当成新角色生图。
3. **底本「来兴」≠ cast 的「来升」**：本回新造 `lai_xing`；`lai_sheng`（来升，宁国府总管）本回不出场。
4. **长史官有 7 处台词**，是本回重要配角，不能归 `messenger`。
5. **老姆姆**在底本里是有名字的角色（「老姆姆」三字），且「耳聋」是情节关键，不归无名婆子群体。
6. **focus 取值顺序 = move 终点优先于 show 落点**（第 32 回踩过，见 MEMORY「已知坑」）。
7. **舞台证据用 `game.canvas.toDataURL()`**，不用 `page.screenshot()`。
8. **三进大图的镜头**：成组场景必须走 `FOCUS_OVERRIDE` 取景（一屏装不下书房+厅+外院）；改节点动作/落点后先跑离线取景核对或直接重跑 `tests/chapter33.mjs`。
9. **新图建筑壳 `visibility` 必须是 `exterior`**：写成 `interior` 会在屋里站人时把屋顶罩回来，截图上在场的人直接消失（断言测的是投影坐标，测不出遮挡——要靠探针导图看）。
10. **院角落点避开陈设**：院中花石 `garden-rock (24,28)` 与两株花树会遮挡 (22,30)/(23,29) 一带，凤姐/迎春/李纨/贾母各占一格已避开；再加人先看图。
