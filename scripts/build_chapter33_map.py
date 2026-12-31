#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三十三回的新舞台：贾政外书房（jiazheng_study）。

第三十三回《手足耽耽小动唇舌　不肖种种大承笞挞》有一场**必须新开**的景：

  贾政外书房 —— 这一回的骨头全在这间屋里。忠顺府长史官来求琪官、宝玉受审、
     贾环告密、宝玉被按在凳上打、贾政夺板盖三四十下、王夫人抱住板子、
     贾母扶着丫头喘吁吁走来、贾政跪下认罪——十余人先后挤进挤出，
     最后连藤屉子春凳都要抬出来。

  现有图都撑不起：
    - `yucun`（京城 · 贾政书房）只有 4 个锚点（visitor/host/guest/door），
      是第 8 回雨村求见时用的小书房，一间屋子四个人；
    - `wang`（王夫人院）有 11 个锚点，但那是**王夫人**的院子，语义不对，
      且 para 6「贾政的小厮走来，逼著他出去了」表明打骂发生在**贾政这边**；
    - `central` 是荣禧堂中轴，不是书房。

**为什么是「外书房」三进**：

  底本 para 1：「信步来至厅上。刚转过屏门，不想对面来了一人正往里走」——
  宝玉在**厅**上转过**屏门**，迎面撞见从**里**往外走的贾政。这一句直接定下形制：
  厅在外、书房在内、中间隔一道屏门。

  底本 para 5：「正在厅上干转，怎得个人来往里头去捎信……只见一个老姆姆出来」——
  老姆姆是**从里头出来**的，又回到「厅上」与宝玉相遇。厅是内外的公共空间。

  底本 para 6：「只见贾政的小厮走来，逼著他出去了。贾政一见，眼都红紫了」——
  贾政「回身」送过长史官后**没有离开**这片区域，宝玉被带进来打；
  打的地方要能容下贾政、宝玉、两个按人的小厮、掌板的、众门客。

  底本 para 7：「王夫人不敢先回贾母，只得忙穿衣出来……忙忙赶往书房中来」——
  王夫人从**院外**冲进来；「此时里面的人闻得王夫人出来，那李宫裁王熙凤与
  迎春姊妹早已出来了」——凤姐等人在**外圈**闻声赶来，不该站在板子旁边。

  底本 para 7：「只听窗外颤巍巍的声气说道……只见贾母扶著丫头，喘吁吁的走来」——
  贾母的声音从**窗外**传来，走进来；她要能走到贾政面前让他跪下。

  底本 para 7：「我和你太太宝玉立刻回南京去」「只令快打点行李车轿回去」——
  这是威胁性的场面话，本回并未真的走人；轿马不出场。

于是形制定为三进 + 一个院：

  OUTER 院（南）  —— 王夫人、贾母、凤姐等从这一侧进；老姆姆也从这里出入。
  HALL  厅（中）  —— 宝玉与贾政相撞；老姆姆送信；贾政命人拿宝玉；门客劝架。
  INNER 书房（北）—— 长史官求琪官；宝玉受审；打骂；王夫人抱板子；贾母走来。

  三进之间靠两条 route 串起来，**走廊在删 blocker 之后生成**，所以 furniture
  footprint 不能压在 L 形走廊上——这是第 23 回以后踩过的坑。

坐标纪律同第 23/24/25/30 回：
  - 网格 128×64 菱形，unit = tileheight = 64（不是 tilewidth）。
  - 锚点 col = x/64 - 0.5、row = y/64 - 0.5；footprint 不带 -0.5。
  - 路线走廊 L 形且在删 blocker 之后才生效；家具 footprint 别压在走廊上。
  - 写完必须跑 npm run check:anchors 与 npm run map:framing。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from stage_defs import eave, fit, is_shell  # noqa: E402

MAP_DIR = ROOT / 'maps'


def at(c, r, dx=0.0, dy=0.0):
    """把屏幕像素偏移换成等距格坐标（同 stage_defs.at）。"""
    return (c + dx / 128 + dy / 64, r + dy / 64 - dx / 128)


scenes = {
    # ------------------------------------------------------------------
    # 贾政外书房：院（南）— 厅（中）— 书房（北），中间一道屏门
    # ------------------------------------------------------------------
    'jiazheng_study': {
        'name': '荣国府 · 贾政外书房',
        'theme': 'interior',
        # 三进贴邻，中间不留空行：留空则「转过屏门」「从里头出来」这两步断路。
        # 院在最南（行 27-33），厅在中（行 19-26），书房在最北（行 9-18）。
        # ★ zone id **必须匹配 `^(A\d*|B|C|D|E|F)$`**（见 src/model.ts 的可通行格规则）：
        #   不匹配的 id 不进可走集合。`yihong` 的 OUTER/INNER 与 `wang` 的 ROOM/EAST
        #   其实都**不**匹配，它们能走是靠另外的 A1/A3 区域与 Routes 走廊兜住；
        #   本图三进都要能走，所以直接用 A1/A2/A3，别学 OUTER/INNER。
        'zones': [
            [15, 27, 11, 7, False, 'A1'],
            [14, 19, 13, 8, True, 'A2'],
            [14, 9, 13, 10, True, 'A3'],
        ],
        'anchors': {
            # --- 院（南侧外院）：王夫人、贾母、凤姐从这一侧来 ---
            'court_gate': [19, 32],        # 院门
            'court_yard': [20, 30],        # 院中
            'wang_arrive': [17, 29],       # 王夫人冲进来的落点
            # 凤姐、迎春、李纨、贾母都在院中：各占一格，且避开院角花石（garden-rock 24,28
            # 与两株花树）的遮挡——原来挤在 (23,29)/(22,30) 会被石头与树盖住，
            # 贾母更会被迎春占了落点而挤到旁边。
            'grandmother_arrive': [22, 29],  # 贾母扶着丫头走来
            'feng_arrive': [16, 28],      # 凤姐闻声赶来
            'yingchun_arrive': [18, 28],  # 迎春闻声赶来
            'liwan_arrive': [20, 29],     # 李纨闻声赶来

            # --- 厅（中）：宝玉与贾政相撞、老姆姆送信、贾政命拿人 ---
            'hall_step': [20, 26],        # 屏门内侧台阶（转过屏门处）
            'screen_gate': [20, 24],      # 屏门所在
            'hall_center': [19, 22],      # 厅中（宝玉怔立、贾政训斥）
            'hall_door': [17, 21],        # 厅西侧通往贾政内室的门口
            # 受刑的凳子：底本段 6 贾政在**书房**里「喝令小厮把宝玉按在凳上」，自己夺板子打，
            # 所以要落在书房（A3）内、紧挨贾政书案（study_host）的右前方，不能在厅上。
            'bench': [22, 16],
            'keeper': [16, 24],           # 掌板小厮站位
            'onlooker': [22, 25],         # 众门客劝架处

            # --- 书房（北）：长史官来求琪官、宝玉受审、打骂 ---
            'study_entry': [20, 18],      # 书房门（宝玉被带进来）
            'study_host': [19, 15],       # 贾政主位（书案后）
            'study_guest': [23, 16],      # 长史官客位
            'study_center': [20, 13],     # 书房中（长史官与宝玉对话处）
            'study_window': [16, 11],     # 书房西窗（贾母的声音从窗外来）
        },
        # 两条动线：一条串院与厅（外人进来的路），一条串厅与书房（内室的路）。
        # 每一个锚点都必须落在某条 route 的 anchor_ids 里，否则 show 会抛「不可通行」。
        # ★ 走廊是 L 形（先沿列再沿行），所以跨区的相邻两点若不在同一行/列上，
        #   必须插中间途经点，否则 A* 走不通（check:anchors 会报「路线断连」）。
        'routes': {
            'court': ['court_gate', 'court_yard', 'wang_arrive', 'feng_arrive',
                      'yingchun_arrive', 'liwan_arrive', 'grandmother_arrive', 'hall_step'],
            'hall': ['hall_step', 'screen_gate', 'hall_center', 'bench', 'keeper',
                     'onlooker', 'hall_door', 'study_entry', 'study_host', 'study_guest',
                     'study_center', 'study_window'],
        },
        'terraces': [[15, 27, 11, 7, 'path']],
        # 院墙：整座外书房用一个院落围起来，南面留门（院门在 col19/row32）。
        # 没有墙时只有一块大棋盘和两座孤零零的厅屋，读不出「三进院落」。
        'walls': [[11, 7, 29, 7], [11, 7, 11, 35], [29, 7, 29, 35],
                  [11, 35, 18, 35], [21, 35, 29, 35]],
        # 室内题材不铺花圃：缺省会落回荣国府的七块旧花埔，DX 上浮着几块
        # 绿毯子（实测截图），与本图无关。显式关掉。
        'flowerbeds': False,
        'labels': [
            ('外院', 20, 33),
            ('贾政外书房 · 厅', 20, 27),
            ('屏门', 20, 25),
            ('书房', 20, 10),
        ],
        'props': [
            # 屋顶：罩住书房（北）与厅（中），院是露天
            ('main-hall', 20, 12, 0.42, 'A3'),
            ('main-hall', 20, 22, 0.42, 'A2'),
            # 书房陈设：贾政书案、书架、灯架、瓶炉
            ('writing-desk', 19, 16, 0.9, 'A3'),
            ('bookshelf', 17, 13, 0.9, 'A3'),
            ('bookshelf', 24, 12, 0.9, 'A3'),
            ('lamp-stand', 22, 11, 0.7, 'A3'),
            ('vase-stand', 16, 16, 0.9, 'A3'),
            # 厅陈设：屏门（隔开厅与书房）、条案、官帽椅、圆凳
            ('wood-screen', 20, 25, 0.9, 'A2'),
            ('writing-desk', 16, 23, 0.85, 'A2'),
            ('official-chair', 18, 23, 0.9, 'A2'),
            ('round-stool', 23, 25, 0.9, 'A2'),
            ('brazier', 15, 26, 0.9, 'A2'),
            # 院：花木与盆景
            ('garden-tree', 16, 31, 0.9),
            ('garden-tree', 25, 31, 0.9),
            ('garden-rock', 24, 28, 0.9),
        ],
    },
}


def make_obj(name, c, r, **kwargs):
    obj = {'id': 0, 'name': name, 'x': c * 64, 'y': r * 64, 'width': 0, 'height': 0,
           'rotation': 0, 'visible': True}
    obj.update(kwargs)
    return obj


def build_map(key, scene):
    counter = [1]

    def obj(name, c, r, **kwargs):
        o = make_obj(name, c, r, **kwargs)
        o['id'] = counter[0]
        counter[0] += 1
        return o

    zones = []
    rects = {}
    for i, z in enumerate(scene['zones']):
        c, r, w, h = z[:4]
        zid = z[5] if len(z) > 5 else f'A{i}'
        props = []
        if len(z) > 4 and z[4]:
            props.append({'name': 'indoor', 'value': True, 'type': 'bool'})
        zone = obj(f'{zid} {scene["name"]}', c, r, width=w * 64, height=h * 64)
        if props:
            zone['properties'] = props
        zones.append(zone)
        rects[zid] = tuple(z[:4])
    for name, (c, r) in scene['anchors'].items():
        assert any(z['x'] / 64 <= c < (z['x'] + z['width']) / 64
                   and z['y'] / 64 <= r < (z['y'] + z['height']) / 64 for z in zones), \
            f'{key}: anchor {name} ({c},{r}) stands outside every floor'
    anchors = [obj(n, c + .5, r + .5, point=True) for n, (c, r) in scene['anchors'].items()]
    paths = [obj('动线 %s' % rid, 0, 0, properties=[
        {'name': 'route_id', 'value': rid, 'type': 'string'},
        {'name': 'anchor_ids', 'value': ','.join(names), 'type': 'string'},
    ]) for rid, names in scene['routes'].items()]

    art = []
    footprints = []
    anchor_cells = list(scene['anchors'].values())
    for prop in scene['props']:
        asset, c, r, scale = prop[0], prop[1], prop[2], fit(prop[0], prop[3])
        interior_zone = prop[4] if len(prop) > 4 else None
        if is_shell(asset):
            c, r = eave(c, r, interior_zone, rects)
        if asset not in assets:
            print(f'  跳过缺失资产 {asset}')
            continue
        a = assets[asset]
        x = (c - r) * 64 + (a['width'] / 2 - a['anchor'][0]) * scale
        y = (c + r + 1) * 32 + (a['height'] - a['anchor'][1]) * scale
        # 壳类（main-hall 等）的 visibility 必须是 `exterior`：屋顶在时看得见屋，
        # 屋里站了人（roofOff）就整座壳隐去，露出地板、陈设和人物。写成
        # `interior` 会反着来——人一进书房，屋顶反倒罩下来盖住在场的人（第 33 回
        # 实测：贾环站在厅阶被厅屋整座压在下面，画面里找不到人）。
        art_props = [
            {'name': 'asset', 'value': asset, 'type': 'string'},
            {'name': 'visibility',
             'value': 'exterior' if is_shell(asset) else ('interior' if interior_zone else 'always'),
             'type': 'string'}]
        if interior_zone:
            art_props.append({'name': 'interiorZone', 'value': interior_zone, 'type': 'string'})
        art.append(obj(asset, 0, 0, x=y + x / 2, y=y - x / 2, gid=gids[asset],
                       width=a['width'] * scale, height=a['height'] * scale, type='art',
                       properties=art_props))
        if asset in ('wood-screen', 'tea-table', 'garden-rock', 'altar-table', 'square-table',
                     'writing-desk', 'plain-kang', 'wang-cabinet') and [c, r] not in anchor_cells:
            footprints.append(obj(asset, c, r, width=64, height=64, type='collision'))

    layers = []
    for name, entries in [('PlanZones', zones), ('PlanBlockers', []), ('Anchors', anchors),
                          ('Routes', paths), ('Art', art), ('ArtFootprints', footprints)]:
        layers.append({'id': len(layers) + 1, 'name': name, 'type': 'objectgroup', 'x': 0, 'y': 0,
                       'opacity': 1, 'visible': name == 'Art', 'draworder': 'topdown',
                       'objects': entries})
    labels = [obj(label, c + .5, r + .5, point=True) for label, c, r in scene['labels']]
    layers.append({'id': len(layers) + 1, 'name': 'Labels', 'type': 'objectgroup', 'x': 0, 'y': 0,
                   'opacity': 1, 'visible': False, 'objects': labels})

    tmj = {
        'type': 'map', 'version': '1.10', 'orientation': 'isometric', 'renderorder': 'right-down',
        'width': 40, 'height': 40, 'tilewidth': 128, 'tileheight': 64, 'infinite': False,
        'layers': layers, 'tilesets': [{'firstgid': 1, 'source': 'rongguo-art.tsj'}],
        'nextlayerid': len(layers) + 1, 'nextobjectid': counter[0],
        'properties': [{'name': 'sceneId', 'type': 'string', 'value': key},
                       {'name': 'title', 'type': 'string', 'value': scene['name']},
                       {'name': 'theme', 'type': 'string', 'value': scene['theme']}]
                      + ([{'name': 'terraces', 'type': 'string',
                           'value': ';'.join(','.join(str(v) for v in t) for t in scene['terraces'])}]
                         if scene.get('terraces') else [])
                      + ([{'name': 'walls', 'type': 'string',
                           'value': ';'.join(','.join(str(v) for v in w) for w in scene['walls'])}]
                         if scene.get('walls') else [])
                      + ([{'name': 'flowerbeds', 'type': 'bool', 'value': False}]
                         if scene.get('flowerbeds') is False else []),
    }
    MAP_DIR.mkdir(parents=True, exist_ok=True)
    (MAP_DIR / f'{key}.tmj').write_text(json.dumps(tmj, ensure_ascii=False, indent=2) + '\n')
    return len(scene['anchors'])


manifest_path = ROOT / 'public/assets/rongguo/manifest.json'
assets = json.loads(manifest_path.read_text())['assets']
ts = json.loads((ROOT / 'maps/rongguo-art.tsj').read_text())
gids = {next(p['value'] for p in t['properties'] if p['name'] == 'asset'): t['id'] + 1 for t in ts['tiles']}


if __name__ == '__main__':
    for key, scene in scenes.items():
        n = build_map(key, scene)
        print(f'maps/{key}.tmj 已写出（{n} 个锚点）')
