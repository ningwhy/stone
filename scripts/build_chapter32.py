#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成第 32 回的剧情、段落、证据数据。

第 32 回底本是维基文库原文全文（docs/chapter32-source.txt），写法沿用第 24/25/30/31 回
确立的**底本切片式生成**：不手写正文，按**子句索引**切片，正文与 source.paragraphLead
都是切出来的；起点用「标题回锚底本」自愈，终点由下一个节点起点推导。

用法：
    python3 scripts/build_chapter32.py            # 生成
    python3 scripts/build_chapter32.py --check    # 只校验已有文件

第 32 回《诉肺腑心迷活宝玉　含耻辱情烈死金钏》分场（底本段 1–9，para 0 是回目行）：

  怡红院 —— 麒麟相认续 → 暖阁旧话 → 递戒指 → 求做鞋 → 贾雨村来 → 仕途经济之论
  怡红院院中 —— 黛玉忖度（叙述）→ 宝玉赶上黛玉、诉肺腑 → 错认袭人 → 袭人自思
  怡红院院中 —— 宝钗相劝湘云家事 → 老婆子报金钏儿投井
  王夫人院 —— 宝钗安慰王夫人 → 解劝「不是赌气投井」→ 取衣 → 宝玉垂泪

**本回没有新角色，也没有新地图**：出场人物（宝玉、湘云、袭人、黛玉、宝钗、王夫人、
传话人）都已在 cast；底本只被提及的贾雨村、贾政、凤姐、金钏儿不上台。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'docs' / 'chapter32-source.txt'
STORY = ROOT / 'design' / 'chapter32-story.json'
SECTION_FILE = ROOT / 'design' / 'chapter32-sections.json'
EVIDENCE = ROOT / 'design' / 'chapter32-evidence.json'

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
    ('c32-qilin', '怡红院 · 麒麟相认续', 'yihong'),
    ('c32-nuange', '怡红院 · 西边暖阁旧话', 'yihong'),
    ('c32-jiezhi', '怡红院 · 递戒指与赞宝姐姐', 'yihong'),
    ('c32-xiezi', '怡红院 · 求做鞋与扇套子', 'yihong'),
    ('c32-yucun', '怡红院 · 兴隆街的大爷来了', 'yihong'),
    ('c32-jingji', '怡红院 · 仕途经济之论', 'yihong'),
    ('c32-daiyu-xin', '怡红院 · 黛玉心下忖度', 'yihong'),
    ('c32-fangxin', '怡红院 · 你放心三个字', 'yihong'),
    ('c32-cuogua', '怡红院 · 错认袭人', 'yihong'),
    ('c32-xiren-si', '怡红院 · 袭人自思', 'yihong'),
    ('c32-baochai-yun', '怡红院 · 宝钗说湘云家事', 'yihong'),
    ('c32-toujing', '怡红院 · 金钏儿投井', 'yihong'),
    ('c32-wangfu', '王夫人院 · 宝钗来安慰', 'wang'),
    ('c32-jieshuo', '王夫人院 · 不是赌气投井', 'wang'),
    ('c32-yige', '王夫人院 · 取衣与宝玉垂泪', 'wang'),
]


# ---------------------------------------------------------------- 节点定义
# (段id, 节点id, 说话人, 小标题(底本原文片段), 地点, 底本段号, 起始子句号, 结束子句号, 动作)
CUTS = [
    # ---------------- c32-qilin：段 1 前半（怡红院外间） ----------------
    ('c32-qilin', 'C32-001', 'narrator', '话说宝玉见那麒麟', '怡红院', 1, 0, 6,
     ['S:baoyu:baoyu_outer', 'S:shi_xiangyun:cui_lv_place', 'S:xiren:baochai_place',
      'H:cui_lv']),
    ('c32-qilin', 'C32-002', 'shi_xiangyun', '幸而是这个', '怡红院', 1, 6, 10,
     ['E:shi_xiangyun:greet:1.4']),
    ('c32-qilin', 'C32-003', 'baoyu', '倒是丢了印平常', '怡红院', 1, 10, 14,
     ['E:baoyu:greet:1.4']),
    ('c32-qilin', 'C32-004', 'xiren', '袭人斟了茶来与史湘云吃', '怡红院', 1, 14, 19,
     ['E:xiren:greet:1.4']),
    ('c32-qilin', 'C32-005', 'xiren', '这会子又害臊了', '怡红院', 1, 19, 26,
     ['E:xiren:greet:1.6']),

    # ---------------- c32-nuange：段 1 中段（暖阁旧话） ----------------
    ('c32-nuange', 'C32-006', 'shi_xiangyun', '你还说呢。那会子咱们那么好', '怡红院', 1, 26, 34,
     ['E:shi_xiangyun:greet:1.6']),
    ('c32-nuange', 'C32-007', 'xiren', '先姐姐长姐姐短哄著我替你梳头洗脸', '怡红院', 1, 34, 42,
     ['E:xiren:greet:1.6']),
    ('c32-nuange', 'C32-008', 'shi_xiangyun', '阿弥陀佛，冤枉冤哉', '怡红院', 1, 42, 53,
     ['E:shi_xiangyun:anger:1.6']),
    ('c32-nuange', 'C32-009', 'narrator', '话未了，忙的袭人和宝玉都劝道', '怡红院', 1, 53, 57,
     ['E:baoyu:greet:1.2']),
    ('c32-nuange', 'C32-010', 'shi_xiangyun', '你不说你的话噎人', '怡红院', 1, 57, 60,
     ['E:shi_xiangyun:anger:1.4']),

    # ---------------- c32-jiezhi：段 1 后段（递戒指、赞宝姐姐） ----------------
    ('c32-jiezhi', 'C32-011', 'narrator', '一面说，一面打开手帕子', '怡红院', 1, 60, 63,
     ['M:shi_xiangyun:cui_lv_place>outer_room', 'E:shi_xiangyun:greet:1.4']),
    ('c32-jiezhi', 'C32-012', 'xiren', '你前儿送你姐姐们的', '怡红院', 1, 63, 72,
     ['E:xiren:greet:1.6']),
    ('c32-jiezhi', 'C32-013', 'shi_xiangyun', '我只当是林姐姐给你的', '怡红院', 1, 72, 87,
     ['E:shi_xiangyun:greet:1.6']),
    ('c32-jiezhi', 'C32-014', 'baoyu', '不用提这个话', '怡红院', 1, 87, 92,
     ['E:baoyu:greet:1.4']),
    ('c32-jiezhi', 'C32-015', 'shi_xiangyun', '提这个便怎么', '怡红院', 1, 92, 98,
     ['E:shi_xiangyun:greet:1.6']),
    ('c32-jiezhi', 'C32-016', 'xiren', '云姑娘，你如今大了', '怡红院', 1, 98, 103,
     ['E:xiren:greet:1.4']),
    ('c32-jiezhi', 'C32-017', 'baoyu', '我说你们这几个人难说话', '怡红院', 1, 103, 106,
     ['E:baoyu:greet:1.4']),
    ('c32-jiezhi', 'C32-018', 'shi_xiangyun', '好哥哥，你不必说话教我恶心', '怡红院', 1, 106, 112,
     ['E:shi_xiangyun:anger:1.6']),

    # ---------------- c32-xiezi：段 2 前半（求做鞋、扇套子） ----------------
    ('c32-xiezi', 'C32-019', 'xiren', '且别说顽话，正有一件事还要求你呢', '怡红院', 2, 0, 4,
     ['E:xiren:greet:1.4']),
    ('c32-xiezi', 'C32-020', 'xiren', '有一双鞋，抠了垫心子', '怡红院', 2, 4, 10,
     ['E:xiren:greet:1.6']),
    ('c32-xiezi', 'C32-021', 'shi_xiangyun', '这又奇了', '怡红院', 2, 10, 18,
     ['E:shi_xiangyun:greet:1.6']),
    ('c32-xiezi', 'C32-022', 'xiren', '你又糊涂了', '怡红院', 2, 18, 23,
     ['E:xiren:greet:1.6']),
    ('c32-xiezi', 'C32-023', 'shi_xiangyun', '既这么说，我就替你做了罢', '怡红院', 2, 23, 31,
     ['E:shi_xiangyun:greet:1.6']),
    ('c32-xiezi', 'C32-024', 'xiren', '又来了，我是个什么', '怡红院', 2, 31, 39,
     ['E:xiren:greet:1.6']),
    ('c32-xiezi', 'C32-025', 'shi_xiangyun', '论理，你的东西也不知烦我做了多少了', '怡红院', 2, 39, 46,
     ['E:shi_xiangyun:greet:1.6']),
    ('c32-xiezi', 'C32-026', 'shi_xiangyun', '前儿我听见把我做的扇套子拿著和人家比', '怡红院', 2, 46, 53,
     ['E:shi_xiangyun:anger:1.8']),
    ('c32-xiezi', 'C32-027', 'baoyu', '前儿的那事，本不知是你做的', '怡红院', 2, 53, 56,
     ['E:baoyu:greet:1.4']),
    ('c32-xiezi', 'C32-028', 'xiren', '他本不知是你做的', '怡红院', 2, 56, 69,
     ['E:xiren:greet:1.8']),
    ('c32-xiezi', 'C32-029', 'shi_xiangyun', '越发奇了', '怡红院', 2, 69, 74,
     ['E:shi_xiangyun:anger:1.4']),
    ('c32-xiezi', 'C32-030', 'xiren', '他可不作呢', '怡红院', 2, 74, 84,
     ['E:xiren:greet:1.8']),

    # ---------------- c32-yucun：段 2 中段（贾雨村来） ----------------
    ('c32-yucun', 'C32-031', 'narrator', '正说著，有人来回说', '怡红院', 2, 84, 91,
     ['S:messenger:gate_step', 'E:messenger:greet:1.4']),
    ('c32-yucun', 'C32-032', 'baoyu', '有老爷和他坐著就罢了', '怡红院', 2, 91, 96,
     ['H:messenger', 'E:baoyu:anger:1.6']),
    ('c32-yucun', 'C32-033', 'shi_xiangyun', '自然你能会宾接客', '怡红院', 2, 96, 100,
     ['E:shi_xiangyun:greet:1.4']),
    ('c32-yucun', 'C32-034', 'baoyu', '那里是老爷，都是他自己要请我去见的', '怡红院', 2, 100, 103,
     ['E:baoyu:anger:1.4']),
    ('c32-yucun', 'C32-035', 'shi_xiangyun', '主雅客来勤', '怡红院', 2, 103, 107,
     ['E:shi_xiangyun:greet:1.4']),
    ('c32-yucun', 'C32-036', 'baoyu', '罢，罢，我也不敢称雅', '怡红院', 2, 107, 113,
     ['E:baoyu:anger:1.6']),

    # ---------------- c32-jingji：段 2 后段（仕途经济） ----------------
    ('c32-jingji', 'C32-037', 'shi_xiangyun', '还是这个情性不改', '怡红院', 2, 113, 122,
     ['E:shi_xiangyun:greet:1.8']),
    ('c32-jingji', 'C32-038', 'baoyu', '姑娘请别的姊妹屋里坐坐', '怡红院', 2, 122, 125,
     ['E:baoyu:anger:1.6']),
    ('c32-jingji', 'C32-039', 'xiren', '云姑娘快别说这话', '怡红院', 2, 125, 151,
     ['E:xiren:greet:2.0']),
    ('c32-jingji', 'C32-040', 'baoyu', '林姑娘从来说过这些混帐话不曾', '怡红院', 2, 151, 155,
     ['E:baoyu:anger:1.6']),
    ('c32-jingji', 'C32-041', 'narrator', '袭人和湘云都点头笑道', '怡红院', 2, 155, 157,
     ['E:shi_xiangyun:greet:1.2']),

    # ---------------- c32-daiyu-xin：段 2 末（黛玉忖度，叙述） ----------------
    ('c32-daiyu-xin', 'C32-042', 'narrator', '原来林黛玉知道史湘云在这里', '怡红院', 2, 157, 174,
     []),
    ('c32-daiyu-xin', 'C32-043', 'narrator', '不想刚走来，正听见史湘云说经济一事', '怡红院', 2, 174, 180,
     []),
    ('c32-daiyu-xin', 'C32-044', 'narrator', '林黛玉听了这话，不觉又喜又惊', '怡红院', 2, 180, 191,
     []),
    ('c32-daiyu-xin', 'C32-045', 'narrator', '所叹者，你既为我之知己', '怡红院', 2, 191, 199,
     []),
    ('c32-daiyu-xin', 'C32-046', 'narrator', '所悲者，父母早逝', '怡红院', 2, 199, 213,
     []),
    ('c32-daiyu-xin', 'C32-047', 'narrator', '待进去相见，自觉无味', '怡红院', 2, 213, 217,
     []),

    # ---------------- c32-fangxin：段 3（诉肺腑） ----------------
    ('c32-fangxin', 'C32-048', 'narrator', '这里宝玉忙忙的穿了衣裳出来', '怡红院', 3, 0, 8,
     ['H:shi_xiangyun', 'S:daiyu:gate_step', 'M:baoyu:baoyu_outer>yard>gate_step']),
    ('c32-fangxin', 'C32-049', 'baoyu', '妹妹往那里去', '怡红院', 3, 8, 12,
     ['E:baoyu:greet:1.4']),
    ('c32-fangxin', 'C32-050', 'daiyu', '好好的，我何曾哭了', '怡红院', 3, 12, 16,
     ['E:daiyu:greet:1.4']),
    ('c32-fangxin', 'C32-051', 'narrator', '一面说，一面禁不住抬起手来替他拭泪', '怡红院', 3, 16, 22,
     ['E:baoyu:greet:1.6']),
    ('c32-fangxin', 'C32-052', 'baoyu', '说话忘了情', '怡红院', 3, 22, 26,
     ['E:baoyu:greet:1.4']),
    ('c32-fangxin', 'C32-053', 'daiyu', '你死了倒不值什么', '怡红院', 3, 26, 31,
     ['E:daiyu:anger:1.6']),
    ('c32-fangxin', 'C32-054', 'baoyu', '你还说这话，到底是咒我还是气我呢', '怡红院', 3, 31, 35,
     ['E:baoyu:anger:1.6']),
    ('c32-fangxin', 'C32-055', 'daiyu', '你别著急，我原说错了', '怡红院', 3, 35, 46,
     ['E:daiyu:greet:1.8']),
    ('c32-fangxin', 'C32-056', 'baoyu', '你放心', '怡红院', 3, 46, 48,
     ['E:baoyu:greet:1.8']),
    ('c32-fangxin', 'C32-057', 'daiyu', '我有什么不放心的', '怡红院', 3, 48, 54,
     ['E:daiyu:greet:1.6']),
    ('c32-fangxin', 'C32-058', 'baoyu', '你果不明白这话', '怡红院', 3, 54, 60,
     ['E:baoyu:greet:1.8']),
    ('c32-fangxin', 'C32-059', 'daiyu', '果然我不明白放心不放心的话', '怡红院', 3, 60, 62,
     ['E:daiyu:greet:1.4']),
    ('c32-fangxin', 'C32-060', 'baoyu', '好妹妹，你别哄我', '怡红院', 3, 62, 72,
     ['E:baoyu:greet:2.0']),
    ('c32-fangxin', 'C32-061', 'narrator', '林黛玉听了这话，如轰雷掣电', '怡红院', 3, 72, 83,
     ['E:daiyu:rest:1.8']),
    ('c32-fangxin', 'C32-062', 'narrator', '两个人怔了半天', '怡红院', 3, 83, 87,
     ['E:daiyu:rest:1.6']),
    ('c32-fangxin', 'C32-063', 'baoyu', '好妹妹，且略站住', '怡红院', 3, 87, 92,
     ['E:baoyu:greet:1.6']),
    ('c32-fangxin', 'C32-064', 'daiyu', '有什么可说的。你的话我早知道了', '怡红院', 3, 92, 99,
     ['M:daiyu:gate_step>gate', 'H:daiyu']),

    # ---------------- c32-cuogua：段 4（错认袭人） ----------------
    ('c32-cuogua', 'C32-065', 'narrator', '宝玉站著，只管发起呆来', '怡红院', 4, 0, 9,
     ['S:xiren:outer_room', 'E:baoyu:rest:1.6']),
    ('c32-cuogua', 'C32-066', 'xiren', '你也不带了扇子去', '怡红院', 4, 9, 13,
     ['M:xiren:outer_room>yard', 'E:xiren:greet:1.4']),
    ('c32-cuogua', 'C32-067', 'baoyu', '好妹妹，我的这心事', '怡红院', 4, 13, 29,
     ['E:baoyu:greet:2.0']),
    ('c32-cuogua', 'C32-068', 'xiren', '袭人听了这话，吓得魄消魂散', '怡红院', 4, 29, 37,
     ['E:xiren:anger:1.8']),
    ('c32-cuogua', 'C32-069', 'narrator', '宝玉一时醒过来', '怡红院', 4, 37, 42,
     ['M:baoyu:gate_step>yard', 'H:baoyu']),

    # ---------------- c32-xiren-si：段 5（袭人自思、宝钗来） ----------------
    ('c32-xiren-si', 'C32-070', 'narrator', '这里袭人见他去了', '怡红院', 5, 0, 10,
     ['E:xiren:rest:1.8']),
    ('c32-xiren-si', 'C32-071', 'baochai', '大毒日头地下，出什么神呢', '怡红院', 5, 10, 14,
     ['S:baochai:gate_step', 'M:baochai:gate_step>yard', 'E:baochai:greet:1.4']),
    ('c32-xiren-si', 'C32-072', 'xiren', '那边两个雀儿打架', '怡红院', 5, 14, 19,
     ['E:xiren:greet:1.4']),
    ('c32-xiren-si', 'C32-073', 'baochai', '宝兄弟这会子穿了衣服', '怡红院', 5, 19, 27,
     ['E:baochai:greet:1.8']),
    ('c32-xiren-si', 'C32-074', 'xiren', '老爷叫他出去', '怡红院', 5, 27, 29,
     ['E:xiren:greet:1.2']),
    ('c32-xiren-si', 'C32-075', 'baochai', '嗳哟！这么黄天暑热的', '怡红院', 5, 29, 36,
     ['E:baochai:greet:1.6']),
    ('c32-xiren-si', 'C32-076', 'xiren', '不是这个，想是有客要会', '怡红院', 5, 36, 39,
     ['E:xiren:greet:1.4']),
    ('c32-xiren-si', 'C32-077', 'baochai', '这个客也没意思', '怡红院', 5, 39, 44,
     ['E:baochai:greet:1.6']),
    ('c32-xiren-si', 'C32-078', 'xiren', '倒是你说说罢', '怡红院', 5, 44, 46,
     ['E:xiren:greet:1.2']),

    # ---------------- c32-baochai-yun：段 6（宝钗说湘云家事） ----------------
    ('c32-baochai-yun', 'C32-079', 'baochai', '云丫头在你们家做什么呢', '怡红院', 6, 0, 2,
     ['E:baochai:greet:1.4']),
    ('c32-baochai-yun', 'C32-080', 'xiren', '才说了一会子闲话', '怡红院', 6, 2, 7,
     ['E:xiren:greet:1.4']),
    ('c32-baochai-yun', 'C32-081', 'baochai', '你这么个明白人', '怡红院', 6, 7, 30,
     ['E:baochai:greet:2.0']),
    ('c32-baochai-yun', 'C32-082', 'xiren', '袭人见说这话，将手一拍', '怡红院', 6, 30, 47,
     ['E:xiren:greet:2.0']),
    ('c32-baochai-yun', 'C32-083', 'baochai', '上次他就告诉我', '怡红院', 6, 47, 52,
     ['E:baochai:greet:1.6']),
    ('c32-baochai-yun', 'C32-084', 'xiren', '偏生我们那个牛心左性的小爷', '怡红院', 6, 52, 57,
     ['E:xiren:greet:1.6']),
    ('c32-baochai-yun', 'C32-085', 'baochai', '你理他呢', '怡红院', 6, 57, 61,
     ['E:baochai:greet:1.4']),
    ('c32-baochai-yun', 'C32-086', 'xiren', '那里哄的信他', '怡红院', 6, 61, 65,
     ['E:xiren:greet:1.4']),
    ('c32-baochai-yun', 'C32-087', 'baochai', '你不必忙，我替你作些如何', '怡红院', 6, 65, 68,
     ['E:baochai:greet:1.4']),
    ('c32-baochai-yun', 'C32-088', 'xiren', '当真的这样，就是我的福了', '怡红院', 6, 68, 72,
     ['E:xiren:greet:1.4']),

    # ---------------- c32-toujing：段 7（金钏儿投井） ----------------
    ('c32-toujing', 'C32-089', 'narrator', '一句话未了，忽见一个老婆子忙忙走来', '怡红院', 7, 0, 5,
     ['S:messenger:gate_step', 'E:messenger:greet:1.6']),
    ('c32-toujing', 'C32-090', 'xiren', '那个金钏儿', '怡红院', 7, 5, 7,
     ['E:xiren:anger:1.4']),
    ('c32-toujing', 'C32-091', 'messenger', '那里还有两个金钏儿呢', '怡红院', 7, 7, 20,
     ['E:messenger:greet:2.0']),
    ('c32-toujing', 'C32-092', 'baochai', '这也奇了', '怡红院', 7, 20, 22,
     ['E:baochai:greet:1.2']),
    ('c32-toujing', 'C32-093', 'narrator', '袭人听说，点头赞叹', '怡红院', 7, 22, 26,
     ['E:xiren:rest:1.6']),
    ('c32-toujing', 'C32-094', 'narrator', '宝钗听见这话，忙向王夫人处来道安慰', '怡红院', 7, 26, 29,
     ['M:baochai:yard>gate_step', 'H:baochai', 'H:messenger']),

    # ---------------- c32-wangfu：段 8 前半（宝钗来至王夫人处） ----------------
    ('c32-wangfu', 'C32-095', 'narrator', '却说宝钗来至王夫人处', '王夫人院', 8, 0, 5,
     ['S:baochai:guest_seat', 'S:wang:wang_host']),
    ('c32-wangfu', 'C32-096', 'baochai', '从园里来', '王夫人院', 8, 5, 9,
     ['E:baochai:greet:1.4']),
    ('c32-wangfu', 'C32-097', 'wang', '你从园里来，可见你宝兄弟', '王夫人院', 8, 9, 12,
     ['E:wang:greet:1.4']),
    ('c32-wangfu', 'C32-098', 'baochai', '才倒看见了', '王夫人院', 8, 12, 16,
     ['E:baochai:greet:1.4']),
    ('c32-wangfu', 'C32-099', 'wang', '你可知道一桩奇事', '王夫人院', 8, 16, 19,
     ['E:wang:rest:1.6']),
    ('c32-wangfu', 'C32-100', 'baochai', '怎么好好的投井', '王夫人院', 8, 19, 23,
     ['E:baochai:greet:1.4']),
    ('c32-wangfu', 'C32-101', 'wang', '原是前儿他把我一件东西弄坏了', '王夫人院', 8, 23, 33,
     ['E:wang:rest:1.8']),

    # ---------------- c32-jieshuo：段 8 后半（解劝、取衣） ----------------
    ('c32-jieshuo', 'C32-102', 'baochai', '姨娘是慈善人', '王夫人院', 8, 33, 48,
     ['E:baochai:greet:2.0']),
    ('c32-jieshuo', 'C32-103', 'wang', '这话虽然如此说，到底我心不安', '王夫人院', 8, 48, 51,
     ['E:wang:rest:1.4']),
    ('c32-jieshuo', 'C32-104', 'baochai', '姨娘也不必念念于兹', '王夫人院', 8, 51, 56,
     ['E:baochai:greet:1.6']),
    ('c32-jieshuo', 'C32-105', 'wang', '刚才我赏了他娘五十两银子', '王夫人院', 8, 56, 74,
     ['E:wang:rest:2.0']),
    ('c32-jieshuo', 'C32-106', 'baochai', '姨娘这会子又何用叫裁缝赶去', '王夫人院', 8, 74, 80,
     ['E:baochai:greet:1.8']),
    ('c32-jieshuo', 'C32-107', 'wang', '虽然这样，难道你不忌讳', '王夫人院', 8, 80, 83,
     ['E:wang:greet:1.4']),
    ('c32-jieshuo', 'C32-108', 'baochai', '姨娘放心，我从来不计较这些', '王夫人院', 8, 83, 89,
     ['M:baochai:guest_seat>court_entry', 'H:baochai']),

    # ---------------- c32-yige：段 9（取衣回来、宝玉垂泪） ----------------
    ('c32-yige', 'C32-109', 'narrator', '一时宝钗取了衣服回来', '王夫人院', 9, 0, 5,
     ['S:baochai:guest_seat', 'S:baoyu:kang_edge']),
    ('c32-yige', 'C32-110', 'narrator', '宝钗见此光景，察言观色', '王夫人院', 9, 5, 11,
     ['E:baochai:greet:1.6']),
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
    seen_paras = set()
    for c in cuts:
        chap, nid, spk, title, place, para, s_from, s_to, acts = c
        sents = SENTENCES[para]
        if para not in seen_paras:
            # 每段第一个节点必须从子句 0 起：否则标题回锚会把段落首个子句
            # （如「袭人道：」「宝钗因而问道：」）挤掉，底本正文就少了一句。
            anchor = 0
            if anchor != s_from:
                report.append((nid, para, s_from, anchor, '段首节点强制从 0 起（不丢首句）'))
        else:
            anchor = _title_anchor(sents, para, title, after)
            if anchor is None:
                anchor = s_from
                if (para, anchor) <= after:
                    anchor = after[1] + 1
                report.append((nid, para, s_from, anchor, '保留原起点（标题不是底本片段）'))
            elif anchor != s_from:
                report.append((nid, para, s_from, anchor, '标题回锚'))
        seen_paras.add(para)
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
    ('C32-D1', 'c32-qilin',
     '前六段（麒麟、暖阁旧话、戒指、做鞋、贾雨村来、仕途经济）都在 `yihong` 怡红院',
     '第 31 回末段 `c31-qilinren` 已用 `yihong` 演「大家进入怡红院来」，'
     '本回开篇正是那一幕的延续；底本段 1–2 通篇在怡红院屋内。',
     '用 `outer_room`/`baoyu_outer`/`baochai_place`/`cui_lv_place` 等外间站位，不新开图。'),
    ('C32-D2', 'c32-qilin',
     '翠缕本段不在场，不 show',
     '底本段 1 湘云说「不信你问问缕儿」，只是提及；'
     '第 31 回翠缕随湘云进怡红院后本回未再出现。',
     '台词照录「问问缕儿」，翠缕不 show。'),
    ('C32-D3', 'c32-yucun',
     '报「兴隆街的大爷来了」的传话人用 `messenger`；贾雨村、贾政不 show',
     'cast 里 `messenger` 的 description 明写「在不同场景代表……传话人，不作为同一原著人物」；'
     '底本只写「有人来回说」；贾雨村与贾政本回始终未露面。',
     '传话人 show 于 `gate_step`，`c32-daiyu-xin` 段首 hide；贾雨村、贾政只留对话文字。'),
    ('C32-D4', 'c32-daiyu-xin',
     '黛玉忖度、诉肺腑、错认袭人、袭人自思、宝钗相劝、老婆子报丧六段排在怡红院**院中**（OUTER 区）',
     '底本段 2「宝玉忙忙的穿了衣裳出来」（已出屋）、段 3「宝玉站著，只管发起呆来」、'
     '段 4「大毒日头地下，出什么神呢」、段 5 老婆子「忙忙走来」——全在室外；'
     '`yihong` 的 OUTER 区即院中。',
     '用 `yard`/`gate_step`/`outer_room` 等 OUTER 锚点。'
     '**底本明写「他穿著衣裳出来」，与第 31 回撕扇同样落在院中**；'
     '`yihong` 院中无「乘凉枕榻」道具（见 C31-D6），本回不涉及该道具。'),
    ('C32-D5', 'c32-daiyu-xin',
     '黛玉的内心独白按**叙述节点**处理，不另开时间层，人物不出现在当下场景',
     '底本段 2「原来林黛玉知道史湘云在这里……因而悄悄走来，见机行事，以察二人之意」'
     '——她此刻人在院外偷听，并未与宝玉、湘云同处。',
     '段落定为叙述 speaker；黛玉本段不 show，到 `c32-fangxin` 宝玉赶上她时才 show。'),
    ('C32-D6', 'c32-toujing',
     '报丧的「老婆子」用 `messenger`，不上新角色',
     '第 10、24、26 回先例：无名老妇（老婆子、婆子、老嬷嬷）一律归旁白或不 show，'
     '只有具名的李嬷嬷 `nurse_li`、王嬷嬷 `nurse_wang` 才入 cast；'
     '本回老婆子无姓名、无外貌描写。',
     '老婆子台词 speaker 用 `messenger`（本回与「有人来回说」同一 id，'
     '按 cast 说明「不作为同一原著人物」处理）；宝钗、袭人的反应照录。'),
    ('C32-D7', 'c32-toujing',
     '金钏儿本回**不 show**',
     '第 30 回末 `C30-077` 已 `hide` 金钏儿（被撵出）；本回她投井身死，底本全回只有对话提及。',
     '只保留对话与叙述文字，不 show。'),
    ('C32-D8', 'c32-jieshuo',
     '凤姐只在王夫人转述里被提到，不 show',
     '底本段 8 王夫人原话「谁知凤丫头说可巧都没什么新做的衣服」；凤姐本回无动作无台词。',
     '台词照录，凤姐不 show。'),
    ('C32-D9', 'c32-yige',
     '宝玉在王夫人旁垂泪一段，宝钗取衣回来',
     '底本段 9「一时宝钗取了衣服回来，只见宝玉在王夫人旁边坐著垂泪」。',
     '宝钗 `guest_seat`、宝玉 `kang_edge`、王夫人 `wang_host`；'
     '三人站位沿用第 30 回 `wang` 场景先例。'),
    ('C32-D10', 'c32-daiyu-xin',
     '底本 `-{云}-` 标记**原样保留**',
     '维基文库用 `-{ }-` 标示显示文字；第 17、22 回底本与 design JSON 同样原样保留，'
     '不是正文内容，不影响逐字核验。',
     '正文与 lead 逐字取自底本，不擅自清理。'),
    ('C32-D11', 'c32-jingji',
     '黛玉本回只在 `c32-daiyu-xin`（叙述）与 `c32-fangxin`（宝玉赶上）两段出现',
     '底本段 2 明写她「悄悄走来……不想刚走来，正听见」，此前人未到。',
     '`c32-qilin`…`c32-jingji` 各段黛玉不 show。'),
    ('C32-D12', 'c32-fangxin',
     '宝玉与黛玉在院中相对而立；黛玉走后宝玉仍在原处；袭人送扇子从屋内赶来',
     '底本段 3「宝玉站著，只管发起呆来」——黛玉已走，宝玉仍在原处；'
     '段 4「原来方才出来慌忙，不曾带得扇子，袭人怕他热，忙拿了扇子赶来送与他」。',
     '黛玉走到 `gate_step` 后 hide；袭人自 `outer_room` 移近宝玉；'
     '**镜头跟 focus 走**，两人同格由引擎 `resolveDestinations` 自动错开到相邻空格。'),
]


def build():
    steps = []
    cuts, report = align_cuts(CUTS)
    if report:
        print(f'区间自愈：{len(report)} 处起点被重算')
        for r in report:
            print(f'  {r[0]} p{r[1]}: {r[2]} -> {r[3]}  {r[4]}')
    for sec_id, node_id, speaker, title, place, para, s_from, s_to, actions in cuts:
        # extend=False：正文严格取 [s_from, s_to)。终点已由 align_cuts 推导为下一节点
        # 起点，若再让 extend 越过它，前一节点就会把下一节点的首个子句吞进来，
        # 造成正文重复（见 check() 的「段落完整性」自校）。
        text, lead = cut_sent(para, s_from, s_to, extend=False)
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
                'chapter': 32,
                'paragraphLead': lead,
                'textKind': 'verbatim',
                'layer': 'present',
            },
            '_pos': (para, s_from),
        })
    return steps


def assign_scenes(steps):
    """定场景与 focus。focus 是锚点名；last_focus 按**场景**记。

    ★ focus 的取值顺序是「**先看移动**、再看出场、最后续前」——不是反过来。
      镜头是跟着 focus 走的：focus 落在哪个锚点，相机就取哪一格；留在远处的
      角色会整个掉出画面。所以一个节点里若既有 show 又有 move，focus 必须取
      **move 的终点**（人物这会儿站在哪儿），而不是 show 的落点（人物刚在哪儿
      出现过）。第 32 回实测：宝钗在 `c32-yige` 段先 show 于 `court_entry`、
      再 move 到 `guest_seat`，focus 若取 `court_entry`，宝钗与宝玉、王夫人
      三个人的屏幕坐标会全部落在画面外（实测 sx=1859/1974/2147 > 画布宽 1414）。
      同理 `c32-fangxin` 宝玉 show 之后移向 `yard`，focus 取 `yard` 才看得到人。
    """
    scene_of = {s[0]: s[2] for s in SECTIONS}
    last_focus = {}
    for step in steps:
        if step['chapter'] not in scene_of:
            raise ValueError(f'{step["id"]} 的段 id {step["chapter"]} 不在 SECTIONS 里')
        step['scene'] = scene_of[step['chapter']]
        focus = ''
        for act in step['actions']:
            if act['type'] == 'move' and act['via']:
                focus = act['via'][-1]
                break
        if not focus:
            for act in step['actions']:
                if act['type'] == 'show':
                    focus = act['at']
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
    # 段落完整性：同一底本段的节点正文拼接，必须**恰好**等于该段全文。
    # 这条断言同时挡住「正文重复」（extend 越界）与「漏句」（起点被回锚推后）。
    by_para = {}
    for step3 in steps:
        by_para.setdefault(step3['_pos'][0], []).append(step3)
    for para, group in by_para.items():
        joined = ''.join(s['text'] for s in group)
        expect = to_display(PARAS[para])
        if joined != expect:
            # 找第一处差异位置，给出可读的报错
            k = 0
            while k < min(len(joined), len(expect)) and joined[k] == expect[k]:
                k += 1
            errors.append(
                f'第 {para} 段正文拼接与底本不符：'
                f'拼接 {len(joined)} 字 / 底本 {len(expect)} 字，'
                f'首个差异在第 {k} 字处 '
                f'（拼接「{joined[max(0,k-10):k+10]}」 vs 底本「{expect[max(0,k-10):k+10]}」）')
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
    probe_path = ROOT / 'artifacts' / 'probe_walkable_tmp_c32.mjs'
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
            'id': step['id'].replace('C32-', 'C32-E'),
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
        'chapter': 32,
        'source': {
            'edition': '维基文库《紅樓夢》第 032 回（繁体原文页）',
            'url': 'https://zh.wikisource.org/w/index.php?title=紅樓夢/第032回&action=raw',
            'retrievedAt': '2026-12-11',
            'localText': 'docs/chapter32-source.txt',
            'processing': 'MediaWiki action=raw 取回 wikitext，去模板与导航行，OpenCC 转简体；'
                         '按维基段落拆行，正文未作增删（含 `-{云}-` 显示标记原样保留）。',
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
        print('第32回校验未通过，未写盘：')
        for e in errors:
            print('  ERROR', e)
        return 1

    if '--check' in sys.argv:
        print(f'第32回校验通过：{len(steps)} 节点 / {len(SECTIONS)} 段')
        return 0

    for step in steps:
        step.pop('_pos', None)
    STORY.write_text(json.dumps(steps, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    sections = []
    for sec_id, title, scene in SECTIONS:
        start = next(st['id'] for st in steps if st['chapter'] == sec_id)
        sections.append({'id': sec_id, 'title': title, 'scene': scene, 'start': start, 'book': 32})
    SECTION_FILE.write_text(json.dumps(sections, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    evidence = build_evidence(steps)
    EVIDENCE.write_text(json.dumps(evidence, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'第32回已写入：{len(steps)} 节点 / {len(sections)} 段 / {len(evidence["evidence"])} 条证据')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
