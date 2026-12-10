#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成第 31 回的剧情、段落、证据数据。

第 31 回底本是维基文库原文全文（docs/chapter31-source.txt），写法沿用第 24/25/30 回
确立的**底本切片式生成**：不手写正文，按**子句索引**切片，正文与 source.paragraphLead
都是切出来的；起点用「标题回锚底本」自愈，终点由下一个节点起点推导。

用法：
    python3 scripts/build_chapter31.py            # 生成
    python3 scripts/build_chapter31.py --check    # 只校验已有文件

第 31 回《撕扇子作千金一笑　因麒麟伏白首双星》分场（底本段 1–7）：

  怡红院  —— 袭人吐血心灰 → 宝玉问药、漱口 → 五更请王济仁
  贾母院  —— 端阳赏午，众人无兴（王夫人治席）
  怡红院  —— 宝玉长吁 → 晴雯跌折扇子 → 拌嘴 → 要撵 → 众丫头跪求 → 黛玉来劝
  怡红院  —— 晚归遇晴雯 → 撕扇作千金一笑
  贾母院  —— 湘云来了 → 宝钗叙旧 → 绛纹石戒指 → 黛玉点出「金麒麟会说话」
  大观园  —— 湘云翠缕论阴阳（复用蔷薇花架 qiangwei）
  蔷薇架下 —— 翠缕捡得金麒麟；怡红院 —— 宝玉寻麒麟、湘云出示

**本回没有新角色，也没有新地图**：出场人物（晴雯、翠缕、碧痕、秋纹、麝月、佳蕙、
湘云、鸳鸯、袭人、宝玉、黛玉、宝钗、王夫人、贾母、迎春、凤姐）都已在 cast；
底本只被提及的王济仁、薛姨妈、周奶娘、鸳鸯、金钏儿、平儿等不上台，台词归旁白。
"""
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'docs' / 'chapter31-source.txt'
STORY = ROOT / 'design' / 'chapter31-story.json'
SECTION_FILE = ROOT / 'design' / 'chapter31-sections.json'
EVIDENCE = ROOT / 'design' / 'chapter31-evidence.json'

QUOTE_MAP = {c: '"' for c in '“”「」『』‘’'}


def normalize(text: str) -> str:
    return ''.join(QUOTE_MAP.get(c, c) for c in text)


def load_base():
    raw = BASE.read_text(encoding='utf-8')
    raw = re.sub(r'<section(?:begin|end)="[^"]*"\s*/>', '', raw)
    raw = re.sub(r'==注释==.*', '', raw, flags=re.S)
    body = raw.split('================================================')[-1]

    paras, offsets = [], []
    cursor = body.index('\n\n') + 2 if '\n\n' in body else 0
    for chunk in body.split('\n\n'):
        chunk = chunk.strip()
        if not chunk:
            continue
        start = body.index(chunk, cursor)
        offsets.append(start)
        paras.append(chunk)
        cursor = start + len(chunk)

    norm_chars, origin = [], []
    for i, ch in enumerate(body):
        norm_chars.append(QUOTE_MAP.get(ch, ch))
        origin.append(i)
    norm_body = ''.join(norm_chars)

    norm_ranges = []
    for off, p in zip(offsets, paras):
        norm_ranges.append((off, off + len(normalize(p))))
    return body, paras, offsets, norm_body, origin, norm_ranges


BODY, PARAS, OFFSETS, NORM_BODY, ORIGIN, NORM_RANGES = load_base()


def split_sentences(text: str):
    """按**子句**切分：句末标点（。！？）与句中标点（；，：、）都算断点。
    闭合引号归到**前**一个子句（沿用第 23–25 回口径）。
    """
    text = re.sub(r'([，：、；])([”’])', r'\1\2', text)
    parts = re.split(r'(?<=[。！？；，：、])', text)
    out = []
    for s in parts:
        if not s:
            continue
        if out and s[0] in '”’」』':
            out[-1] = out[-1] + s[0]
            s = s[1:]
            if not s:
                continue
        out.append(s)
    return out


SENTENCES = {i: split_sentences(p) for i, p in enumerate(PARAS)}


def cut_sent(para: int, s_from: int, s_to: int, extend=True):
    """切出底本第 para 段的第 [s_from, s_to) 个子句。返回 (正文, 起句原文)。

    正文延伸到该子句所在整句的末尾；下一子句以「“「『」开头就是另一段
    引语的第一句，不吞（第 24 回净改进）。lead 仍取子句起点，逐字可查。
    """
    sents = SENTENCES[para]
    if not (0 <= s_from < s_to <= len(sents)):
        raise ValueError(f'第 {para} 段子句号 [{s_from}, {s_to}) 越界（共 {len(sents)} 句）')
    lead = sents[s_from]
    raw = ''.join(sents[s_from:s_to])
    if extend:
        end = s_to
        while end < len(sents):
            if sents[end].lstrip()[:1] in '“「『':
                break
            end += 1
            if re.search(r'[。！？]', sents[end - 1]):
                break
        if end > s_to:
            raw = ''.join(sents[s_from:end])
    if not raw.startswith(lead):
        raise ValueError(f'第 {para} 段第 {s_from} 句定位失败：{lead[:20]}')
    return raw, lead


def to_display(text: str) -> str:
    """底本弯引号 → 「」『』，只换标点不动字。"""
    return text.replace('‘', '『').replace('’', '』').replace('“', '「').replace('”', '」')


# ---------------------------------------------------------------- 动作速记
def parse_actions(codes):
    out = []
    for code in codes:
        kind = code[0]
        if kind == 'S':
            _, actor, at = code.split(':')
            out.append({'type': 'show', 'actor': actor, 'at': at})
        elif kind == 'H':
            _, actor = code.split(':')
            out.append({'type': 'hide', 'actor': actor})
        elif kind == 'M':
            _, actor, path = code.split(':')
            out.append({'type': 'move', 'actor': actor, 'via': path.split('>')})
        elif kind == 'E':
            _, actor, kind2, dur = code.split(':')
            out.append({'type': 'effect', 'actor': actor, 'kind': kind2, 'duration': float(dur)})
        else:
            raise ValueError(f'看不懂的动作记法：{code}')
    return out


# ---------------------------------------------------------------- 段落定义
SECTIONS = [
    ('c31-tuxue', '怡红院 · 袭人心灰', 'yihong'),
    ('c31-wenbing', '怡红院 · 问药与漱口', 'yihong'),
    ('c31-duanwu', '贾母院 · 端阳赏午', 'dinner'),
    ('c31-wuxing', '怡红院 · 宝玉长吁短叹', 'yihong'),
    ('c31-shanzi', '怡红院 · 跌折扇子', 'yihong'),
    ('c31-banchao', '怡红院 · 袭人赶到劝架', 'yihong'),
    ('c31-tanzhou', '怡红院 · 宝玉要撵晴雯', 'yihong'),
    ('c31-guiqian', '怡红院 · 众丫头跪求', 'yihong'),
    ('c31-daiyu', '怡红院 · 黛玉来和劝', 'yihong'),
    ('c31-guijiu', '怡红院 · 晚归遇晴雯', 'yihong'),
    ('c31-sifan', '怡红院 · 撕扇千金一笑', 'yihong'),
    ('c31-xiangyun', '贾母院 · 湘云来了', 'dinner'),
    ('c31-jiezhi', '贾母院 · 戒指与金麒麟', 'dinner'),
    ('c31-qujing', '贾母院 · 贾母遣湘云逛园', 'dinner'),
    ('c31-yinyang', '大观园 · 翠缕问阴阳', 'qiangwei'),
    ('c31-qilin', '蔷薇架下 · 捡得金麒麟', 'qiangwei'),
    ('c31-qilinren', '怡红院 · 麒麟相认', 'yihong'),
]


# ---------------------------------------------------------------- 节点定义
# (段id, 节点id, 说话人, 小标题(底本原文片段), 地点, 底本段号, 起始子句号, 结束子句号, 动作)
CUTS = [
    # ---------------- c31-tuxue：段 1 前半（怡红院里间） ----------------
    ('c31-tuxue', 'C31-001', 'narrator', '话说袭人见了自己吐的鲜血在地', '怡红院', 0, 0, 13,
     ['S:xiren:xiren_kang', 'S:baoyu:baoyu_kang']),
    ('c31-tuxue', 'C31-002', 'baoyu', '你心里觉的怎么样', '怡红院', 0, 13, 15,
     ['E:baoyu:greet:1.2']),
    ('c31-tuxue', 'C31-003', 'xiren', '好好的，觉怎么呢', '怡红院', 0, 15, 17,
     ['E:xiren:greet:1.2']),

    # ---------------- c31-wenbing：段 1 后半 ----------------
    ('c31-wenbing', 'C31-004', 'narrator', '宝玉的意思即刻便要叫人烫黄酒', '怡红院', 0, 17, 21,
     ['E:baoyu:rest:1.2']),
    ('c31-wenbing', 'C31-005', 'xiren', '你这一闹不打紧', '怡红院', 0, 21, 31,
     ['E:xiren:greet:1.6']),
    ('c31-wenbing', 'C31-006', 'narrator', '宝玉听了有理', '怡红院', 0, 31, 41,
     ['E:baoyu:rest:1.4']),
    ('c31-wenbing', 'C31-007', 'narrator', '一交五更，宝玉也顾不的梳洗', '怡红院', 0, 41, 46,
     ['E:baoyu:rest:1.2']),
    ('c31-wenbing', 'C31-008', 'narrator', '王济仁问原故', '怡红院', 0, 46, 51,
     ['E:xiren:rest:1.4']),
    ('c31-wenbing', 'C31-009', 'narrator', '宝玉记了，回园依方调治', '怡红院', 0, 51, 54,
     ['E:baoyu:rest:1.2']),

    # ---------------- c31-duanwu：段 2（端阳赏午） ----------------
    ('c31-duanwu', 'C31-010', 'narrator', '这日正是端阳佳节', '贾母院', 1, 0, 4,
     ['S:wang:wang_place', 'S:baoyu:baoyu_greet', 'S:baochai:tea_place',
      'S:daiyu:daiyu_place', 'S:feng:feng_place', 'S:yingchun:yingchun_place']),
    ('c31-duanwu', 'C31-011', 'narrator', '王夫人治了酒席', '贾母院', 1, 4, 9,
     ['E:baoyu:rest:1.2']),
    ('c31-duanwu', 'C31-012', 'narrator', '王夫人见宝玉没精打彩', '贾母院', 1, 9, 13,
     ['E:wang:rest:1.2']),
    ('c31-duanwu', 'C31-013', 'narrator', '林黛玉见宝玉懒懒的', '贾母院', 1, 13, 17,
     ['E:daiyu:rest:1.2']),
    ('c31-duanwu', 'C31-014', 'narrator', '凤姐昨日晚间王夫人就告诉了他', '贾母院', 1, 17, 22,
     ['E:feng:rest:1.2']),
    ('c31-duanwu', 'C31-015', 'narrator', '贾迎春姊妹见众人无意思', '贾母院', 1, 22, 26,
     ['E:yingchun:rest:1.2']),

    # ---------------- c31-wuxing：段 3 前半 ----------------
    ('c31-wuxing', 'C31-016', 'daiyu', '林黛玉天性喜散不喜聚', '怡红院', 2, 0, 11,
     ['E:daiyu:rest:1.6']),
    ('c31-wuxing', 'C31-017', 'narrator', '故此人以为喜之时', '怡红院', 2, 11, 13, []),
    ('c31-wuxing', 'C31-018', 'narrator', '那宝玉的情性只愿常聚', '怡红院', 2, 13, 20,
     ['E:baoyu:rest:1.2']),
    ('c31-wuxing', 'C31-019', 'narrator', '今日之筵，大家无兴散了', '怡红院', 2, 20, 26,
     ['S:baoyu:baoyu_kang', 'E:baoyu:rest:1.4']),

    # ---------------- c31-shanzi：段 3 后半 ----------------
    ('c31-shanzi', 'C31-020', 'narrator', '偏生晴雯上来换衣服', '怡红院', 2, 26, 29,
     ['S:qingwen:outer_room', 'E:qingwen:idle:1.2']),
    ('c31-shanzi', 'C31-021', 'baoyu', '蠢才，蠢才', '怡红院', 2, 29, 35,
     ['E:baoyu:anger:1.4']),
    ('c31-shanzi', 'C31-022', 'qingwen', '二爷近来气大的很', '怡红院', 2, 35, 41,
     ['E:qingwen:anger:1.6']),
    ('c31-shanzi', 'C31-023', 'qingwen', '就是跌了扇子，也是平常的事', '怡红院', 2, 41, 48,
     ['E:qingwen:anger:1.6']),
    ('c31-shanzi', 'C31-024', 'qingwen', '要嫌我们就打发我们', '怡红院', 2, 48, 52,
     ['E:qingwen:anger:1.4']),
    ('c31-shanzi', 'C31-025', 'baoyu', '你不用忙，将来有散的日子', '怡红院', 2, 52, 57,
     ['E:baoyu:anger:1.4']),

    # ---------------- c31-banchao：段 4 前半 ----------------
    ('c31-banchao', 'C31-026', 'xiren', '好好的，又怎么了', '怡红院', 3, 0, 6,
     ['S:xiren:mirror_place', 'E:xiren:greet:1.4']),
    ('c31-banchao', 'C31-027', 'qingwen', '姐姐既会说，就该早来', '怡红院', 3, 6, 17,
     ['E:qingwen:anger:1.8']),
    ('c31-banchao', 'C31-028', 'xiren', '袭人听了这话', '怡红院', 3, 17, 24,
     ['E:xiren:anger:1.4']),
    ('c31-banchao', 'C31-029', 'xiren', '好妹妹，你出去逛逛', '怡红院', 3, 24, 27,
     ['E:xiren:greet:1.4']),
    ('c31-banchao', 'C31-030', 'qingwen', '晴雯听他说我们两个字', '怡红院', 3, 27, 32,
     ['E:qingwen:anger:1.4']),
    ('c31-banchao', 'C31-031', 'qingwen', '我倒不知道你们是谁', '怡红院', 3, 32, 41,
     ['E:qingwen:anger:1.8']),
    ('c31-banchao', 'C31-032', 'xiren', '袭人羞的脸紫胀起来', '怡红院', 3, 41, 44,
     ['E:xiren:rest:1.2']),

    # ---------------- c31-tanzhou：段 4 中段 ----------------
    ('c31-tanzhou', 'C31-033', 'baoyu', '你们气不忿，我明儿偏抬举他', '怡红院', 3, 44, 47,
     ['E:baoyu:anger:1.4']),
    ('c31-tanzhou', 'C31-034', 'xiren', '他一个糊涂人', '怡红院', 3, 47, 53,
     ['E:xiren:greet:1.4']),
    ('c31-tanzhou', 'C31-035', 'qingwen', '我原是糊涂人', '怡红院', 3, 53, 56,
     ['E:qingwen:anger:1.4']),
    ('c31-tanzhou', 'C31-036', 'xiren', '姑娘倒是和我拌嘴呢', '怡红院', 3, 56, 64,
     ['E:xiren:anger:1.6']),
    ('c31-tanzhou', 'C31-037', 'xiren', '我才也不过为了事', '怡红院', 3, 64, 75,
     ['E:xiren:anger:1.6']),
    ('c31-tanzhou', 'C31-038', 'baoyu', '你也不用生气', '怡红院', 3, 75, 81,
     ['E:baoyu:greet:1.4']),
    ('c31-tanzhou', 'C31-039', 'qingwen', '为什么我出去', '怡红院', 3, 81, 88,
     ['E:qingwen:anger:1.6']),
    ('c31-tanzhou', 'C31-040', 'baoyu', '我何曾经过这个吵闹', '怡红院', 3, 88, 93,
     ['E:baoyu:anger:1.4']),
    ('c31-tanzhou', 'C31-041', 'narrator', '说著，站起来就要走', '怡红院', 3, 93, 95,
     ['M:baoyu:baoyu_kang>inner_room>curtain>baoyu_outer']),
    ('c31-tanzhou', 'C31-042', 'xiren', '往那里去', '怡红院', 3, 95, 98,
     ['M:xiren:mirror_place>cui_lv_place', 'E:xiren:greet:1.2']),
    ('c31-tanzhou', 'C31-043', 'baoyu', '回太太去', '怡红院', 3, 98, 100,
     ['E:baoyu:anger:1.2']),
    ('c31-tanzhou', 'C31-044', 'xiren', '好没意思', '怡红院', 3, 100, 109,
     ['E:xiren:greet:1.6']),
    ('c31-tanzhou', 'C31-045', 'baoyu', '太太必不犯疑', '怡红院', 3, 109, 112,
     ['E:baoyu:anger:1.2']),
    ('c31-tanzhou', 'C31-046', 'qingwen', '我多早晚闹著要去了', '怡红院', 3, 112, 118,
     ['E:qingwen:anger:1.8']),
    ('c31-tanzhou', 'C31-047', 'baoyu', '这也奇了', '怡红院', 3, 118, 125,
     ['E:baoyu:anger:1.4']),

    # ---------------- c31-guiqian：段 4 后半 ----------------
    ('c31-guiqian', 'C31-048', 'narrator', '袭人见拦不住', '怡红院', 3, 125, 133,
     ['S:bihen:mirror_place', 'S:qiuwen:zijun_place', 'S:she_yue:baochai_place']),
    ('c31-guiqian', 'C31-049', 'narrator', '宝玉忙把袭人扶起来', '怡红院', 3, 133, 138,
     ['M:baoyu:baoyu_outer>curtain>inner_room>kang',
      'M:xiren:cui_lv_place>baochai_place>baoyu_outer>curtain>inner_room>xiren_kang']),
    ('c31-guiqian', 'C31-050', 'baoyu', '叫我怎么样才好', '怡红院', 3, 138, 141,
     ['E:baoyu:rest:1.8']),
    ('c31-guiqian', 'C31-051', 'xiren', '袭人见宝玉流下泪来', '怡红院', 3, 141, 143,
     ['E:xiren:rest:1.6']),

    # ---------------- c31-daiyu：段 5 ----------------
    ('c31-daiyu', 'C31-052', 'narrator', '晴雯在旁哭著', '怡红院', 4, 0, 4,
     ['H:qingwen', 'H:bihen', 'H:qiuwen', 'S:daiyu:outer_room']),
    ('c31-daiyu', 'C31-053', 'daiyu', '大节下怎么好好的哭起来', '怡红院', 4, 4, 7,
     ['E:daiyu:greet:1.4']),
    ('c31-daiyu', 'C31-054', 'narrator', '宝玉和袭人嗤的一笑', '怡红院', 4, 7, 8,
     ['E:baoyu:greet:1.2']),
    ('c31-daiyu', 'C31-055', 'daiyu', '二哥哥不告诉我', '怡红院', 4, 8, 11,
     ['E:daiyu:greet:1.2']),
    ('c31-daiyu', 'C31-056', 'narrator', '一面说，一面拍著袭人的肩', '怡红院', 4, 11, 14,
     ['M:daiyu:outer_room>baoyu_outer>curtain>inner_room']),
    ('c31-daiyu', 'C31-057', 'daiyu', '好嫂子，你告诉我', '怡红院', 4, 14, 19,
     ['E:daiyu:greet:1.4']),
    ('c31-daiyu', 'C31-058', 'xiren', '林姑娘你闹什么', '怡红院', 4, 19, 23,
     ['E:xiren:greet:1.4']),
    ('c31-daiyu', 'C31-059', 'daiyu', '你说你是丫头', '怡红院', 4, 23, 26,
     ['E:daiyu:greet:1.4']),
    ('c31-daiyu', 'C31-060', 'baoyu', '你何苦来替他招骂名儿', '怡红院', 4, 26, 31,
     ['E:baoyu:greet:1.4']),
    ('c31-daiyu', 'C31-061', 'xiren', '林姑娘，你不知道我的心事', '怡红院', 4, 31, 35,
     ['E:xiren:rest:1.6']),
    ('c31-daiyu', 'C31-062', 'daiyu', '你死了，别人不知怎么样', '怡红院', 4, 35, 39,
     ['E:daiyu:greet:1.2']),
    ('c31-daiyu', 'C31-063', 'baoyu', '你死了，我作和尚去', '怡红院', 4, 39, 42,
     ['E:baoyu:greet:1.4']),
    ('c31-daiyu', 'C31-064', 'xiren', '你老实些罢', '怡红院', 4, 42, 45,
     ['E:xiren:greet:1.2']),
    ('c31-daiyu', 'C31-065', 'daiyu', '林黛玉将两个指头一伸', '怡红院', 4, 45, 51,
     ['E:daiyu:greet:1.4']),
    ('c31-daiyu', 'C31-066', 'narrator', '宝玉听得，知道是他点前儿的话', '怡红院', 4, 51, 52,
     ['E:baoyu:greet:1.2']),

    # ---------------- c31-guijiu：段 6 前半（晚归） ----------------
    ('c31-guijiu', 'C31-067', 'narrator', '一时黛玉去后', '怡红院', 5, 0, 6,
     ['H:daiyu', 'H:baoyu']),
    ('c31-guijiu', 'C31-068', 'narrator', '晚间回来，已带了几分酒', '怡红院', 5, 6, 11,
     ['H:xiren', 'S:baoyu:baoyu_outer', 'S:qingwen:yard']),

    # ---------------- c31-sifan：段 6 中段（撕扇） ----------------
    ('c31-sifan', 'C31-069', 'baoyu', '疼的好些了', '怡红院', 5, 11, 16, []),
    ('c31-sifan', 'C31-070', 'qingwen', '何苦来，又招我', '怡红院', 5, 16, 19,
     ['E:qingwen:greet:1.2']),
    ('c31-sifan', 'C31-071', 'narrator', '宝玉一看，原来不是袭人', '怡红院', 5, 19, 22, []),
    ('c31-sifan', 'C31-072', 'baoyu', '你的性子越发惯娇了', '怡红院', 5, 22, 34,
     ['E:baoyu:greet:1.6']),
    ('c31-sifan', 'C31-073', 'qingwen', '怪热的，拉拉扯扯作什么', '怡红院', 5, 34, 39,
     ['E:qingwen:greet:1.4']),
    ('c31-sifan', 'C31-074', 'baoyu', '你既知道不配', '怡红院', 5, 39, 42,
     ['E:baoyu:greet:1.2']),
    ('c31-sifan', 'C31-075', 'qingwen', '你不来便使得', '怡红院', 5, 42, 51,
     ['E:qingwen:greet:1.6']),
    ('c31-sifan', 'C31-076', 'baoyu', '我才又吃了好些酒', '怡红院', 5, 51, 56,
     ['E:baoyu:greet:1.4']),
    ('c31-sifan', 'C31-077', 'qingwen', '罢，罢，我不敢惹爷', '怡红院', 5, 56, 64,
     ['E:qingwen:greet:1.6']),
    ('c31-sifan', 'C31-078', 'qingwen', '后来洗完了', '怡红院', 5, 64, 72,
     ['E:qingwen:greet:1.4']),
    ('c31-sifan', 'C31-079', 'qingwen', '今儿也凉快', '怡红院', 5, 72, 81,
     ['E:qingwen:greet:1.4']),
    ('c31-sifan', 'C31-080', 'baoyu', '既这么著，你也不许洗去', '怡红院', 5, 80, 84,
     ['E:baoyu:greet:1.2']),
    ('c31-sifan', 'C31-081', 'qingwen', '我慌张的很', '怡红院', 5, 84, 90,
     ['E:qingwen:greet:1.2']),
    ('c31-sifan', 'C31-082', 'baoyu', '你爱打就打', '怡红院', 5, 90, 105,
     ['E:baoyu:greet:1.8']),
    ('c31-sifan', 'C31-083', 'qingwen', '既这么说，你就拿了扇子来我撕', '怡红院', 5, 105, 112,
     ['E:qingwen:greet:1.4']),
    ('c31-sifan', 'C31-084', 'narrator', '晴雯果然接过来', '怡红院', 5, 112, 119,
     ['E:qingwen:idle:1.4']),
    ('c31-sifan', 'C31-085', 'narrator', '正说著，只见麝月走过来', '怡红院', 5, 119, 125,
     ['S:she_yue:outer_room', 'E:she_yue:greet:1.2']),
    ('c31-sifan', 'C31-086', 'narrator', '晴雯接了，也撕了几半子', '怡红院', 5, 125, 131,
     ['E:qingwen:idle:1.2']),
    ('c31-sifan', 'C31-087', 'baoyu', '打开扇子匣子你拣去', '怡红院', 5, 131, 139,
     ['E:baoyu:greet:1.4']),
    ('c31-sifan', 'C31-088', 'baoyu', '你就搬去', '怡红院', 5, 139, 145,
     ['E:baoyu:greet:1.2']),
    ('c31-sifan', 'C31-089', 'qingwen', '我也乏了，明儿再撕罢', '怡红院', 5, 145, 149,
     ['E:qingwen:rest:1.2']),
    ('c31-sifan', 'C31-090', 'baoyu', '古人云，千金难买一笑', '怡红院', 5, 149, 155,
     ['E:baoyu:greet:1.4']),
    ('c31-sifan', 'C31-091', 'narrator', '袭人才换了衣服走出来', '怡红院', 5, 155, 159,
     ['S:xiren:baochai_place', 'S:jiahui:mirror_place']),

    # ---------------- c31-xiangyun：段 6 后半（湘云来了） ----------------
    ('c31-xiangyun', 'C31-092', 'narrator', '至次日午间', '贾母院', 5, 159, 166,
     ['S:grandmother:grandmother_place', 'S:wang:wang_place', 'S:baochai:tea_place',
      'S:daiyu:daiyu_place', 'S:shi_xiangyun:grandmother_greet', 'S:yingchun:yingchun_place']),
    ('c31-xiangyun', 'C31-093', 'narrator', '宝钗，黛玉等忙迎至阶下相见', '贾母院', 5, 166, 174, []),
    ('c31-xiangyun', 'C31-094', 'grandmother', '天热，把外头的衣服脱脱罢', '贾母院', 5, 174, 178,
     ['E:grandmother:greet:1.2']),
    ('c31-xiangyun', 'C31-095', 'wang', '也没见穿上这些作什么', '贾母院', 5, 178, 180,
     ['E:wang:greet:1.2']),
    ('c31-xiangyun', 'C31-096', 'shi_xiangyun', '都是二婶婶叫穿的', '贾母院', 5, 180, 183,
     ['E:shi_xiangyun:greet:1.4']),
    ('c31-xiangyun', 'C31-097', 'baochai', '姨娘不知道', '贾母院', 5, 183, 203,
     ['E:baochai:greet:1.8']),
    ('c31-xiangyun', 'C31-098', 'daiyu', '这算什么', '贾母院', 5, 203, 215,
     ['E:daiyu:greet:1.8']),
    ('c31-xiangyun', 'C31-099', 'narrator', '说著，大家想著前情，都笑了', '贾母院', 5, 215, 218, []),

    # ---------------- c31-jiezhi：段 6 末段（戒指与金麒麟） ----------------
    ('c31-jiezhi', 'C31-100', 'baochai', '周妈，你们姑娘还是那么淘气不淘气了', '贾母院', 5, 218, 222,
     ['E:baochai:greet:1.4']),
    ('c31-jiezhi', 'C31-101', 'yingchun', '淘气也罢了', '贾母院', 5, 222, 229,
     ['E:yingchun:greet:1.4']),
    ('c31-jiezhi', 'C31-102', 'wang', '只怕如今好了', '贾母院', 5, 229, 234,
     ['E:wang:greet:1.4']),
    ('c31-jiezhi', 'C31-103', 'grandmother', '今儿还是住著，还是家去呢', '贾母院', 5, 234, 237,
     ['E:grandmother:greet:1.2']),
    ('c31-jiezhi', 'C31-104', 'narrator', '周奶娘笑道', '贾母院', 5, 237, 240, []),
    ('c31-jiezhi', 'C31-105', 'shi_xiangyun', '宝玉哥哥不在家么', '贾母院', 5, 240, 242,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-jiezhi', 'C31-106', 'baochai', '他再不想著别人，只想宝兄弟', '贾母院', 5, 242, 247,
     ['E:baochai:greet:1.4']),
    ('c31-jiezhi', 'C31-107', 'grandmother', '如今你们大了，别提小名儿了', '贾母院', 5, 247, 250,
     ['E:grandmother:greet:1.2']),
    ('c31-jiezhi', 'C31-108', 'baoyu', '云妹妹来了', '贾母院', 5, 250, 256,
     ['S:baoyu:baoyu_greet', 'E:baoyu:greet:1.4']),
    ('c31-jiezhi', 'C31-109', 'wang', '这里老太太才说这一个', '贾母院', 5, 256, 259,
     ['E:wang:greet:1.4']),
    ('c31-jiezhi', 'C31-110', 'daiyu', '你哥哥得了好东西', '贾母院', 5, 259, 262,
     ['E:daiyu:greet:1.4']),
    ('c31-jiezhi', 'C31-111', 'shi_xiangyun', '什么好东西', '贾母院', 5, 262, 264,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-jiezhi', 'C31-112', 'baoyu', '你信他呢', '贾母院', 5, 264, 268,
     ['E:baoyu:greet:1.2']),
    ('c31-jiezhi', 'C31-113', 'shi_xiangyun', '袭人姐姐好', '贾母院', 5, 268, 270,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-jiezhi', 'C31-114', 'baoyu', '多谢你记挂', '贾母院', 5, 270, 272,
     ['E:baoyu:greet:1.2']),
    ('c31-jiezhi', 'C31-115', 'shi_xiangyun', '我给他带了好东西来了', '贾母院', 5, 272, 277,
     ['E:shi_xiangyun:greet:1.4']),
    ('c31-jiezhi', 'C31-116', 'baoyu', '什么好的', '贾母院', 5, 277, 280,
     ['E:baoyu:greet:1.4']),
    ('c31-jiezhi', 'C31-117', 'shi_xiangyun', '这是什么', '贾母院', 5, 280, 283,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-jiezhi', 'C31-118', 'narrator', '众人看时', '贾母院', 5, 283, 286, []),
    ('c31-jiezhi', 'C31-119', 'daiyu', '你们瞧瞧他这主意', '贾母院', 5, 286, 294,
     ['E:daiyu:greet:1.6']),
    ('c31-jiezhi', 'C31-120', 'shi_xiangyun', '你才糊涂呢', '贾母院', 5, 294, 316,
     ['E:shi_xiangyun:greet:1.8']),
    ('c31-jiezhi', 'C31-121', 'narrator', '说著，把四个戒指放下', '贾母院', 5, 316, 319, []),
    ('c31-jiezhi', 'C31-122', 'shi_xiangyun', '袭人姐姐一个', '贾母院', 5, 319, 325,
     ['E:shi_xiangyun:greet:1.4']),
    ('c31-jiezhi', 'C31-123', 'narrator', '众人听了都笑道', '贾母院', 5, 325, 327, []),
    ('c31-jiezhi', 'C31-124', 'baoyu', '还是这么会说话，不让人', '贾母院', 5, 327, 330,
     ['E:baoyu:greet:1.4']),
    ('c31-jiezhi', 'C31-125', 'daiyu', '他不会说话，他的金麒麟会说话', '贾母院', 5, 330, 336,
     ['E:daiyu:anger:1.4', 'H:daiyu']),
    ('c31-jiezhi', 'C31-126', 'narrator', '幸而诸人都不曾听见', '贾母院', 5, 336, 338, []),
    ('c31-jiezhi', 'C31-127', 'baoyu', '忽见宝钗一笑', '贾母院', 5, 338, 345,
     ['E:baoyu:greet:1.4']),

    # ---------------- c31-qujing：段 7 开头（贾母遣逛） ----------------
    ('c31-qujing', 'C31-128', 'grandmother', '吃了茶歇一歇', '贾母院', 6, 0, 5,
     ['E:grandmother:greet:1.4']),
    ('c31-qujing', 'C31-129', 'narrator', '湘云答应了，将三个戒指儿包上', '贾母院', 6, 5, 9, []),

    # ---------------- c31-yinyang：段 7 中段（论阴阳） ----------------
    ('c31-yinyang', 'C31-130', 'narrator', '众奶娘丫头跟著', '大观园 · 蔷薇花架', 6, 9, 16,
     ['S:shi_xiangyun:garden_path', 'S:cui_lv:fence_hole']),
    ('c31-yinyang', 'C31-131', 'shi_xiangyun', '你们不必跟著', '大观园 · 蔷薇花架', 6, 16, 20,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-yinyang', 'C31-132', 'narrator', '众人听了，自去寻姑觅嫂', '大观园 · 蔷薇花架', 6, 20, 23, []),
    ('c31-yinyang', 'C31-133', 'cui_lv', '这荷花怎么还不开', '大观园 · 蔷薇花架', 6, 23, 25,
     ['E:cui_lv:greet:1.2']),
    ('c31-yinyang', 'C31-134', 'shi_xiangyun', '时侯没到', '大观园 · 蔷薇花架', 6, 25, 27,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-yinyang', 'C31-135', 'cui_lv', '这也和咱们家池子里的一样', '大观园 · 蔷薇花架', 6, 27, 30,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-136', 'shi_xiangyun', '他们这个还不如咱们的', '大观园 · 蔷薇花架', 6, 30, 32,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-yinyang', 'C31-137', 'cui_lv', '他们那边有棵石榴', '大观园 · 蔷薇花架', 6, 32, 37,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-138', 'shi_xiangyun', '花草也是同人一样', '大观园 · 蔷薇花架', 6, 37, 41,
     ['E:shi_xiangyun:greet:1.4']),
    ('c31-yinyang', 'C31-139', 'cui_lv', '我不信这话', '大观园 · 蔷薇花架', 6, 41, 46,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-140', 'shi_xiangyun', '我说你不用说话，你偏好说', '大观园 · 蔷薇花架', 6, 46, 59,
     ['E:shi_xiangyun:greet:1.8']),
    ('c31-yinyang', 'C31-141', 'cui_lv', '这么说起来，从古至今', '大观园 · 蔷薇花架', 6, 59, 64,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-142', 'shi_xiangyun', '糊涂东西，越说越放屁', '大观园 · 蔷薇花架', 6, 64, 74,
     ['E:shi_xiangyun:greet:1.8']),
    ('c31-yinyang', 'C31-143', 'cui_lv', '这糊涂死了我', '大观园 · 蔷薇花架', 6, 74, 80,
     ['E:cui_lv:greet:1.6']),
    ('c31-yinyang', 'C31-144', 'shi_xiangyun', '阴阳可有什么样儿', '大观园 · 蔷薇花架', 6, 80, 90,
     ['E:shi_xiangyun:greet:1.8']),
    ('c31-yinyang', 'C31-145', 'cui_lv', '是了，是了', '大观园 · 蔷薇花架', 6, 90, 98,
     ['E:cui_lv:greet:1.6']),
    ('c31-yinyang', 'C31-146', 'shi_xiangyun', '阿弥陀佛', '大观园 · 蔷薇花架', 6, 98, 101,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-yinyang', 'C31-147', 'cui_lv', '这些大东西有阴阳也罢了', '大观园 · 蔷薇花架', 6, 101, 110,
     ['E:cui_lv:greet:1.6']),
    ('c31-yinyang', 'C31-148', 'shi_xiangyun', '怎么有没阴阳的呢', '大观园 · 蔷薇花架', 6, 110, 115,
     ['E:shi_xiangyun:greet:1.4']),
    ('c31-yinyang', 'C31-149', 'cui_lv', '原来这样，我可明白了', '大观园 · 蔷薇花架', 6, 115, 122,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-150', 'shi_xiangyun', '这边正面就是阳', '大观园 · 蔷薇花架', 6, 122, 125,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-yinyang', 'C31-151', 'cui_lv', '姑娘，这个难道也有阴阳', '大观园 · 蔷薇花架', 6, 125, 132,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-152', 'shi_xiangyun', '走兽飞禽，雄为阳', '大观园 · 蔷薇花架', 6, 132, 139,
     ['E:shi_xiangyun:greet:1.6']),
    ('c31-yinyang', 'C31-153', 'cui_lv', '这是公的，到底是母的呢', '大观园 · 蔷薇花架', 6, 139, 142,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-154', 'shi_xiangyun', '这连我也不知道', '大观园 · 蔷薇花架', 6, 142, 144,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-yinyang', 'C31-155', 'cui_lv', '怎么东西都有阴阳', '大观园 · 蔷薇花架', 6, 144, 148,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-156', 'shi_xiangyun', '下流东西，好生走罢', '大观园 · 蔷薇花架', 6, 148, 151,
     ['E:shi_xiangyun:anger:1.4']),
    ('c31-yinyang', 'C31-157', 'cui_lv', '这有什么不告诉我的呢', '大观园 · 蔷薇花架', 6, 151, 155,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-158', 'shi_xiangyun', '你知道什么', '大观园 · 蔷薇花架', 6, 155, 157,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-yinyang', 'C31-159', 'cui_lv', '姑娘是阳，我就是阴', '大观园 · 蔷薇花架', 6, 157, 160,
     ['E:cui_lv:greet:1.4']),
    ('c31-yinyang', 'C31-160', 'narrator', '说著，湘云拿手帕子握著嘴', '大观园 · 蔷薇花架', 6, 160, 163,
     ['E:shi_xiangyun:greet:1.4']),
    ('c31-yinyang', 'C31-161', 'cui_lv', '说是了，就笑的这样了', '大观园 · 蔷薇花架', 6, 163, 166,
     ['E:cui_lv:greet:1.2']),
    ('c31-yinyang', 'C31-162', 'shi_xiangyun', '很是，很是', '大观园 · 蔷薇花架', 6, 166, 169,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-yinyang', 'C31-163', 'cui_lv', '人规矩主子为阳，奴才为阴', '大观园 · 蔷薇花架', 6, 169, 173,
     ['E:cui_lv:greet:1.6']),
    ('c31-yinyang', 'C31-164', 'shi_xiangyun', '你很懂得', '大观园 · 蔷薇花架', 6, 173, 178,
     ['E:shi_xiangyun:greet:1.2',
      'M:shi_xiangyun:fence_hole>outside_trellis',
      'M:cui_lv:garden_path>fence_hole>outside_trellis']),

    # ---------------- c31-qilin：段 7 后段（捡麒麟） ----------------
    ('c31-qilin', 'C31-165', 'shi_xiangyun', '你瞧那是谁掉的首饰', '蔷薇架下', 6, 178, 181,
     ['M:shi_xiangyun:outside_trellis>under_trellis', 'E:shi_xiangyun:greet:1.4']),
    ('c31-qilin', 'C31-166', 'cui_lv', '可分出阴阳来了', '蔷薇架下', 6, 181, 186,
     ['M:cui_lv:outside_trellis>under_trellis>rose_bush', 'E:cui_lv:greet:1.4']),
    ('c31-qilin', 'C31-167', 'cui_lv', '是件宝贝，姑娘瞧不得', '蔷薇架下', 6, 188, 195,
     ['E:cui_lv:greet:1.6']),
    ('c31-qilin', 'C31-168', 'shi_xiangyun', '拿来我看', '蔷薇架下', 6, 195, 197,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-qilin', 'C31-169', 'cui_lv', '请看', '蔷薇架下', 6, 197, 200,
     ['M:cui_lv:rose_bush>under_trellis', 'E:cui_lv:greet:1.2']),
    ('c31-qilin', 'C31-170', 'narrator', '湘云举目一验', '蔷薇架下', 6, 200, 206,
     ['E:shi_xiangyun:rest:1.4']),
    ('c31-qilin', 'C31-171', 'baoyu', '你两个在这日头底下作什么呢', '蔷薇架下', 6, 206, 210,
     ['S:baoyu:fence_hole', 'E:baoyu:greet:1.4']),
    ('c31-qilin', 'C31-172', 'shi_xiangyun', '正要去呢，咱们一处走', '蔷薇架下', 6, 210, 213,
     ['M:shi_xiangyun:under_trellis>fence_hole', 'M:cui_lv:under_trellis>fence_hole',
      'E:shi_xiangyun:greet:1.4']),

    # ---------------- c31-qilinren：段 7 末段（怡红院相认） ----------------
    ('c31-qilinren', 'C31-173', 'narrator', '说著，大家进入怡红院来', '怡红院', 6, 213, 219,
     ['S:xiren:gate_step', 'S:shi_xiangyun:baochai_place', 'S:cui_lv:mirror_place',
      'S:baoyu:baoyu_outer']),
    ('c31-qilinren', 'C31-174', 'baoyu', '你该早来', '怡红院', 6, 219, 224,
     ['M:xiren:gate_step>yard>outer_room', 'E:baoyu:greet:1.4']),
    ('c31-qilinren', 'C31-175', 'narrator', '说著，一面在身上摸掏', '怡红院', 6, 224, 229, []),
    ('c31-qilinren', 'C31-176', 'xiren', '什么东西', '怡红院', 6, 229, 231,
     ['E:xiren:greet:1.2']),
    ('c31-qilinren', 'C31-177', 'baoyu', '前儿得的麒麟', '怡红院', 6, 231, 233,
     ['E:baoyu:anger:1.2']),
    ('c31-qilinren', 'C31-178', 'xiren', '你天天带在身上的', '怡红院', 6, 233, 236,
     ['E:xiren:greet:1.4']),
    ('c31-qilinren', 'C31-179', 'baoyu', '这可丢了，往那里找去', '怡红院', 6, 236, 241,
     ['E:baoyu:anger:1.6']),
    ('c31-qilinren', 'C31-180', 'shi_xiangyun', '你几时又有了麒麟了', '怡红院', 6, 241, 245,
     ['E:shi_xiangyun:greet:1.4']),
    ('c31-qilinren', 'C31-181', 'baoyu', '前儿好容易得的呢', '怡红院', 6, 245, 249,
     ['E:baoyu:greet:1.4']),
    ('c31-qilinren', 'C31-182', 'shi_xiangyun', '幸而是顽的东西', '怡红院', 6, 249, 253,
     ['E:shi_xiangyun:greet:1.4']),
    ('c31-qilinren', 'C31-183', 'shi_xiangyun', '你瞧瞧，是这个不是', '怡红院', 6, 253, 256,
     ['E:shi_xiangyun:greet:1.2']),
    ('c31-qilinren', 'C31-184', 'narrator', '宝玉一见由不得欢喜非常', '怡红院', 6, 256, 259,
     ['E:baoyu:greet:1.4']),
]


def _strip_punct(text: str) -> str:
    return re.sub(r'[\s，。、；：？！」』“”‘’「」『』（）()…—·《》〈〉\-`\'"]', '', text)


def _title_anchor(sents, para, title, after):
    """在本段里找标题的最佳落点，返回子句号；找不到返回 None。

    after：只考虑严格大于该位置的子句，保证全局单调递增。
    打分用「标题前缀在候选窗口里匹配了多少字」（启 24 回口径）。
    """
    tn = _strip_punct(title)
    if not tn:
        return None
    best = None
    for j in range(len(sents)):
        if (para, j) <= after:
            continue
        acc = ''
        for k in range(j, min(j + 12, len(sents))):
            acc += _strip_punct(sents[k])
            if len(acc) >= len(tn):
                break
        n = 0
        for x, y in zip(tn, acc):
            if x != y:
                break
            n += 1
        if n == 0:
            continue
        cand = (n, -j)
        if best is None or cand > best:
            best = cand
    if best and best[0] >= max(6, int(len(tn) * 0.6)):
        return -best[1]
    return None


def align_cuts(cuts):
    """自愈 CUTS 的起点并推导终点。返回 (新 CUTS, 报告)。"""
    report = []
    fixed = []
    after = (-1, -1)
    for c in cuts:
        chap, nid, spk, title, place, para, s_from, s_to, acts = c
        sents = SENTENCES[para]
        anchor = _title_anchor(sents, para, title, after)
        if anchor is None:
            anchor = s_from
            if (para, anchor) <= after:
                anchor = after[1] + 1
            report.append((nid, para, s_from, anchor, '保留原起点（标题不是底本片段）'))
        elif anchor != s_from:
            report.append((nid, para, s_from, anchor, '标题回锚'))
        fixed.append([chap, nid, spk, title, place, para, anchor, s_to, acts])
        after = (para, anchor)
    # 终点 = 下一个节点的起点；段末节点吃到本段末尾
    for i in range(len(fixed) - 1):
        if fixed[i][5] == fixed[i + 1][5]:
            fixed[i][7] = fixed[i + 1][6]
        else:
            fixed[i][7] = len(SENTENCES[fixed[i][5]])
    fixed[-1][7] = len(SENTENCES[fixed[-1][5]])
    return fixed, report


def cut_bounds(cuts):
    limits = []
    for i, c in enumerate(cuts):
        para = c[5]
        if i + 1 < len(cuts) and cuts[i + 1][5] == para:
            limits.append(cuts[i + 1][6])
        else:
            limits.append(len(SENTENCES[para]))
    return limits


DESIGN_NOTES = [
    ('C31-D1', 'c31-tuxue',
     '袭人吐血、问药、五更请医三段都在 `yihong`（怡红院里间）',
     '底本段 1「因此只在榻上由宝玉去伏侍」「一交五更……将王济仁叫来，亲自确问」，'
     '与第 30 回「夜间秉灯照见地下口鲜血」同一处所；第 30 回已用 `yihong` 演怡红院。',
     '用 `xiren_kang`（袭人卧榻）、`baoyu_kang`（宝玉榻），不新开图。'),
    ('C31-D2', 'c31-duanwu',
     '端阳赏午用 `dinner`（贾母院 · 后房与晚膳）',
     '底本段 2「午间，王夫人治了酒席，请薛家母女等赏午」；席上有王夫人、宝钗、宝玉、'
     '黛玉、凤姐、迎春，正好落在 `dinner` 的 wang_place/tea_place/baoyu_greet/'
     'daiyu_place/feng_place/yingchun_place。',
     '六人照底本点名入席；贾母本回未出席，不 show。'),
    ('C31-D3', 'c31-duanwu',
     '薛姨妈本回在席，但无动作无台词，不上台（设计推定）',
     '底本只说「请薛家母女等赏午」，此后全回再无一字写她；'
     '按本项目「只被提及的人物不凭空加入当下场景」的先例处理。',
     '叙述保留「薛家母女」，薛姨妈不 show、不另立节点。'),
    ('C31-D4', 'c31-banchao',
     '周奶娘不入 cast，她的台词归旁白（沿用第 30 回靛儿先例）',
     '底本段 6 写「宝钗笑向那周奶妈道……周奶娘笑道」，'
     '周奶娘只是奶妈身份的一次应答，本回无外貌、无动作描写。',
     'speaker 用 narrator；宝钗那一句仍用 `baochai`。'),
    ('C31-D5', 'c31-tanzhou',
     '宝玉要撵晴雯一段在 `yihong`，碧痕、秋纹、麝月随众丫头进屋跪求',
     '底本段 4「碧痕，秋纹，麝月等众丫鬟……便一齐进来都跪下了」；'
     '三人皆已在 cast（第 24 回起有立绘），照录并 show。',
     '用 `mirror_place`/`zijun_place`/`baochai_place` 三处外间站位（锚点名为旧回遗留，'
     '读者界面只显示「外间」，不显示锚点名）。'),
    ('C31-D6', 'c31-sifan',
     '撕扇一段在怡红院**院中**乘凉枕榻，不是里间',
     '底本段 6「晚间回来……只见院中早把乘凉枕榻设下，榻上有个人睡著」，'
     '后文「袭人麝月都洗了澡」「大家乘凉」也在院中。',
     '用 `yard`（晴雯）与 `baoyu_outer`（宝玉）两处相邻站位。'
     '**「院中乘凉枕榻」这个道具本身本项目没有**：`yihong` 的床榻 `plain-kang` 在里间（INNER），'
     '院中只有 `qin-room`/`tea-table`/`round-stool`/`lamp-stand` 一套夏日外间陈设；'
     '故此把撕扇排在 OUTER 区（外间），人站在 `yard`/`baoyu_outer`，'
     '有人进区则屋面掀开（`zoneOccupied` 判定），读作敞着通风的夏夜。'
     '「院中」二字与底本原文有出入，属设计推定。'),
    ('C31-D7', 'c31-sifan',
     '麝月的扇子被宝玉夺去给晴雯撕，麝月只出一次声，不另起冲突',
     '底本段 6「一把将他手里的扇子也夺了递与晴雯」「这是怎么说，拿我的东西开心儿？」',
     '麝月 `she_yue` 照录台词并 show；不把她写成争风吃醋。'),
    ('C31-D8', 'c31-yinyang',
     '论阴阳一段复用 `qiangwei`（蔷薇花架），不新建大观园园路图',
     '底本段 7 写「出来便往大观园来……便往怡红院来找袭人」「一面走，一面走，'
     '刚到蔷薇架下」；论阴阳发生在往蔷薇架走的园路上，捡麒麟发生在架下。'
     '第 30 回已建 `qiangwei`（园路/篱笆洞儿/架外/架下/蔷薇丛），正好覆盖这段动线。',
     '用 `garden_path`→`fence_hole`→`outside_trellis`→`under_trellis`→`rose_bush`；'
     '荷花与石榴是园中别处的景致，底本未指名地点，不另设图。'),
    ('C31-D9', 'c31-qilin',
     '宝玉丢的麒麟正是第 29 回从贾母处揣走的那一只',
     '第 29 回底本：贾母「看见有个赤金点翠的麒麟」，宝玉「将那麒麟忙拿起来揣在怀里」；'
     '本回底本说宝玉「前儿得的麒麟」丢了，翠缕在蔷薇架下拾得「比自己佩的又大又有文彩」'
     '的金麒麟，正与湘云宫绦上的那一枚相对。',
     '本回只演底本写到的「遗落—拾得—相认」，不追写后文回目。'),
    ('C31-D10', 'c31-wuxing',
     '底本引号不配对处照录不改（设计推定之外的事实记录）',
     '维基文库本回段 3 作「他说，”人有聚就有散……所以倒是不开的好。”」，'
     '开引用成了闭引号；第 24、29 回底本也有同类写法，本项目一律照录不改字。',
     '正文与 lead 逐字取自底本，只做「弯引号→直角引号」的排版替换。'),
    ('C31-D11', 'c31-jiezhi',
     '鸳鸯、金钏儿、平儿只在湘云报戒指名单时被点名，不登台',
     '底本段 6 湘云说「袭人姐姐一个，鸳鸯姐姐一个，金钏儿姐姐一个，平儿姐姐一个」；'
     '这四人此刻都不在场（湘云在贾母房，不在怡红院）。',
     '只保留叙述与名单文字，不 show。'),
    ('C31-D12', 'c31-qilin',
     '捡麒麟一段的走位：湘云先到架下，翠缕拾得后送回，二人再与宝玉会合',
     '底本段 7「一面走，一面走，刚到蔷薇架下，湘云道：你瞧那是谁掉的首饰」——'
     '湘云说这句话时已在架下；翠缕随后跑去拾起，再「拿来我看」「请看」交到湘云手里。',
     '锚点：`outside_trellis`（架外）→ `under_trellis`（架下）→ `rose_bush`（蔷薇丛）。'
     '湘云 C31-165 移到 `under_trellis`；翠缕 C31-166 走到 `rose_bush` 拾物，'
     'C31-169 送回 `under_trellis`；C31-172 二人同往 `fence_hole` 与宝玉会合。'
     '**这样排是因为镜头跟着 focus 走**：focus 落在 `rose_bush` 时，'
     '留在 `outside_trellis` 的湘云会整个掉出画面。'
     '同一锚点两人同到时由引擎的 `resolveDestinations` 自动分到相邻空格。'),
]


def build():
    steps = []
    cuts, report = align_cuts(CUTS)
    if report:
        print(f'区间自愈：{len(report)} 处起点被重算')
        for r in report:
            print(f'  {r[0]} p{r[1]}: {r[2]} -> {r[3]}  {r[4]}')
    for sec_id, node_id, speaker, title, place, para, s_from, s_to, actions in cuts:
        text, lead = cut_sent(para, s_from, s_to)
        steps.append({
            'id': node_id,
            'chapter': sec_id,
            'scene': None,
            'title': title,
            'place': place,
            'focus': '',
            'speaker': speaker,
            'text': to_display(text),
            'actions': parse_actions(actions),
            'source': {
                'chapter': 31,
                'paragraphLead': lead,
                'textKind': 'verbatim',
                'layer': 'present',
            },
            '_pos': (para, s_from),
        })
    return steps


def assign_scenes(steps):
    """定场景与 focus。focus 是锚点名；last_focus 按**场景**记。"""
    scene_of = {s[0]: s[2] for s in SECTIONS}
    last_focus = {}
    for step in steps:
        if step['chapter'] not in scene_of:
            raise ValueError(f'{step["id"]} 的段 id {step["chapter"]} 不在 SECTIONS 里')
        step['scene'] = scene_of[step['chapter']]
        focus = ''
        for act in step['actions']:
            if act['type'] == 'show':
                focus = act['at']
                break
        if not focus:
            for act in step['actions']:
                if act['type'] == 'move' and act['via']:
                    focus = act['via'][-1]
                    break
        if not focus:
            focus = last_focus.get(step['scene'], '')
        step['focus'] = focus
        if focus:
            last_focus[step['scene']] = focus


def check(steps):
    """写盘前的自校：唯一 id / 单调 / 正文与 lead 非空且逐字 / focus 非空 / 舞台连续性。"""
    errors = []
    seen_ids = set()
    last = None
    for step in steps:
        if step['id'] in seen_ids:
            errors.append(f'{step["id"]}: 节点 id 重复')
        seen_ids.add(step['id'])
        pos = step['_pos']
        if last is not None and pos <= last:
            errors.append(f'{step["id"]}: 底本位置 {pos} 不大于上一个 {last}')
        last = pos
        if not step['text'].strip():
            errors.append(f'{step["id"]}: 正文为空')
        if not step['source']['paragraphLead'].strip():
            errors.append(f'{step["id"]}: paragraphLead 为空')
        if not step.get('focus'):
            errors.append(f'{step["id"]}: focus 为空（段首既无 show 也无 move 时会断链）')
        stripped_lead = re.sub(r'[\s，。、；：？！」』“”‘’「」『』（）()…—·《》〈〉\-`\']', '', step['source']['paragraphLead'])
        if stripped_lead and stripped_lead not in re.sub(
                r'[\s，。、；：？！」』“”‘’「」『』（）()…—·《》〈〉\-`\']', '', BODY):
            errors.append(f'{step["id"]}: paragraphLead 在底本里查不到：{step["source"]["paragraphLead"][:30]}')
    # 舞台连续性：引擎只在换场景时清台，同场景可见性保持。
    onstage = {}
    cur_scene = None
    for step2 in steps:
        if step2['scene'] != cur_scene:
            onstage = {}
            cur_scene = step2['scene']
        for act in step2['actions']:
            if act['type'] == 'show':
                onstage[act['actor']] = step2['id']
            elif act['type'] == 'hide':
                onstage.pop(act['actor'], None)
            elif act['type'] == 'move' and act['actor'] not in onstage:
                errors.append(f'{step2["id"]}: 要移动 {act["actor"]}，但他从未在台上出现')
    return errors


def check_anchors(steps):
    """锚点必须在该场景的 Anchors 层里真实存在且可通行。"""
    errors = []
    anchors = {}
    for tmj in (ROOT / 'maps').glob('*.tmj'):
        data = json.loads(tmj.read_text(encoding='utf-8'))
        props = {p.get('name'): p.get('value') for p in (data.get('properties') or []) if isinstance(p, dict)}
        sid = props.get('sceneId')
        if not sid:
            continue
        names = set()
        for layer in (data.get('layers') or []):
            if isinstance(layer, dict) and layer.get('type') == 'objectgroup' and 'anchor' in (layer.get('name') or '').lower():
                names = {o.get('name') for o in (layer.get('objects') or [])}
        anchors[sid] = names

    # 探针文件名带回号，避免与别的回次互相覆盖。
    probe_path = ROOT / 'artifacts' / 'probe_walkable_tmp_c31.mjs'
    probe_path.parent.mkdir(exist_ok=True)
    probe_path.write_text(
        "import {readdirSync,readFileSync} from 'node:fs';\n"
        "import {parseTiledMap} from '../src/model.ts';\n"
        "const out={};\n"
        "for(const f of readdirSync(new URL('../maps',import.meta.url).pathname).filter(x=>x.endsWith('.tmj'))){\n"
        "  const j=JSON.parse(readFileSync(new URL('../maps/'+f,import.meta.url).pathname,'utf8'));\n"
        "  const props={};for(const p of (j.properties||[]))props[p.name]=p.value;\n"
        "  if(!props.sceneId)continue;\n"
        "  const m=parseTiledMap(j);\n"
        "  const w={};\n"
        "  for(const[name,p]of Object.entries(m.anchors))w[name]=m.walkable.has(p.col+','+p.row);\n"
        "  out[props.sceneId]=w;\n"
        "}\n"
        "console.log(JSON.stringify(out));\n", encoding='utf-8')
    proc = subprocess.run(['node', '--experimental-strip-types', str(probe_path)],
                          capture_output=True, text=True, cwd=str(ROOT))
    if proc.returncode != 0:
        raise RuntimeError('walkable 探针失败：' + proc.stderr[:400])
    walkable = json.loads(proc.stdout.strip().split('\n')[-1])

    for step in steps:
        scene = step['scene']
        names = anchors.get(scene)
        if names is None:
            errors.append(f'{step["id"]}: 场景 {scene} 不存在')
            continue
        w = walkable.get(scene, {})
        for act in step['actions']:
            at = act.get('at')
            if at and at not in names:
                errors.append(f'{step["id"]}: 锚点 {at} 不在场景 {scene} 中')
            elif at and not w.get(at):
                errors.append(f'{step["id"]}: 锚点 {at} 在场景 {scene} 中不可通行')
            for anchor in act.get('via') or []:
                if anchor not in names:
                    errors.append(f'{step["id"]}: 路径锚点 {anchor} 不在场景 {scene} 中')
                elif not w.get(anchor):
                    errors.append(f'{step["id"]}: 路径锚点 {anchor} 在场景 {scene} 中不可通行')
        if step['focus'] and step['focus'] not in names:
            errors.append(f'{step["id"]}: focus {step["focus"]} 不在场景 {scene} 中')
        elif step['focus'] and not w.get(step['focus']):
            errors.append(f'{step["id"]}: focus {step["focus"]} 在场景 {scene} 中不可通行')
    return errors


def build_evidence(steps):
    evidence = []
    for step in steps:
        excerpt = step['text']
        if len(excerpt) > 120:
            excerpt = excerpt[:120] + '…'
        evidence.append({
            'id': step['id'].replace('C31-', 'C31-E'),
            'classification': 'explicit',
            'paragraphLead': step['source']['paragraphLead'],
            'excerpt': excerpt,
            'claim': step['title'],
            'narrativeLayer': 'present',
            'speaker': None if step['speaker'] == 'narrator' else step['speaker'],
            'appliesTo': [step['id']],
            'designDecision': None,
            'uncertainty': None,
        })
    for eid, sec_id, claim, uncertainty, decision in DESIGN_NOTES:
        first = next(s for s in steps if s['chapter'] == sec_id)
        evidence.append({
            'id': eid,
            'classification': 'design',
            'paragraphLead': first['source']['paragraphLead'],
            'excerpt': None,
            'claim': claim,
            'narrativeLayer': 'present',
            'speaker': None,
            'appliesTo': [s['id'] for s in steps if s['chapter'] == sec_id],
            'designDecision': decision,
            'uncertainty': uncertainty,
        })
    return {
        'schemaVersion': 1,
        'template': False,
        'chapter': 31,
        'source': {
            'edition': '维基文库《紅樓夢》第 031 回（繁体原文页）',
            'url': 'https://zh.wikisource.org/w/index.php?title=紅樓夢/第031回&action=raw',
            'retrievedAt': '2026-12-11',
            'localText': 'docs/chapter31-source.txt',
            'processing': 'MediaWiki action=raw 取回 wikitext，去模板与导航行，OpenCC 转简体；'
                         '按维基段落拆行，正文未作增删。',
        },
        'paragraphCount': len(PARAS),
        'nodeCount': len(steps),
        'sectionCount': len(SECTIONS),
        'mapCount': len({s[2] for s in SECTIONS}),
        'evidence': evidence,
    }


def main() -> int:
    steps = build()
    assign_scenes(steps)

    errors = check(steps) + check_anchors(steps)
    if errors:
        print('第31回校验未通过，未写盘：')
        for e in errors:
            print('  ERROR', e)
        return 1

    if '--check' in sys.argv:
        print(f'第31回校验通过：{len(steps)} 节点 / {len(SECTIONS)} 段')
        return 0

    for step in steps:
        step.pop('_pos', None)
    STORY.write_text(json.dumps(steps, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    sections = []
    for sec_id, title, scene in SECTIONS:
        start = next(st['id'] for st in steps if st['chapter'] == sec_id)
        sections.append({'id': sec_id, 'title': title, 'scene': scene, 'start': start, 'book': 31})
    SECTION_FILE.write_text(json.dumps(sections, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    evidence = build_evidence(steps)
    EVIDENCE.write_text(json.dumps(evidence, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'第31回已写入：{len(steps)} 节点 / {len(sections)} 段 / {len(evidence["evidence"])} 条证据')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
