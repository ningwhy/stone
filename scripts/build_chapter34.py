#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成第 34 回的剧情、段落、证据数据。

第 34 回底本是维基文库原文全文（docs/chapter34-source.txt），写法沿用第 24/25/30/31/32/33 回
确立的**底本切片式生成**：不手写正文，按**子句索引**切片，正文与 source.paragraphLead
都是切出来的；起点用「标题回锚底本」自愈，终点由下一个节点起点推导。

用法：
    python3 scripts/build_chapter34.py            # 生成
    python3 scripts/build_chapter34.py --check    # 只校验已有文件

第 34 回《情中情因情感妹妹　错里错以错劝哥哥》分场（底本段 1–17，para 0 是回目行）：

  怡红院       —— 袭人问伤；宝钗送药；宝钗说哥哥；宝钗辞去
  怡红院       —— 袭人退去栉沐；宝玉梦中惊醒；黛玉探伤；凤姐薛姨妈等来探；王夫人召袭人
  王夫人上房   —— 问伤与香露；袭人进言；托付袭人
  怡红院       —— 宝玉试香露；赠旧帕命晴雯
  潇湘馆       —— 晴雯送旧帕；题帕三绝；照镜
  梨香院       —— 宝钗回母亲处；薛蟠辩白；宝钗含泪别母
  潇湘馆外花阴 —— 黛玉闲话作结

**复用 4 张舞台**：`yihong`（怡红院）、`wang`（王夫人上房）、`xiaoxiang`（潇湘馆）、
`c7_lixiang`（梨香院 · 薛姨妈处）；**本回不新建地图、不新建角色**：
- 彩云用既有 `caiyun`（王夫人房中丫鬟）
- 周瑞媳妇用既有 `zhou_rui`（周瑞家的）
- 王夫人使来的婆子用 `guide`（引路嬷嬷 / 婆子群体）
- 春纤无独立 cast，用一个 `maid` 泛称（design 条目 C34-D9）
- 晴雯用既有 `qingwen`
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'docs' / 'chapter34-source.txt'
STORY = ROOT / 'design' / 'chapter34-story.json'
SECTION_FILE = ROOT / 'design' / 'chapter34-sections.json'
EVIDENCE = ROOT / 'design' / 'chapter34-evidence.json'

QUOTE_MAP = {c: '"' for c in '“”「」『』‘’'}


def normalize(text: str) -> str:
    return ''.join(QUOTE_MAP.get(c, c) for c in text)


def load_base():
    raw = BASE.read_text(encoding='utf-8')
    raw = re.sub(r'<section(?:begin|end)="[^"]*"\s*/>', '', raw)
    raw = re.sub(r'==注释==.*', '', raw, flags=re.S)
    # <poem>…</poem> 是维基排版标记，不是正文；只剥标签不改字（沿用第 26/27/28 回口径）。
    raw = raw.replace('<poem>', '').replace('</poem>', '')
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
    """切出底本第 para 段的第 [s_from, s_to) 个子句。返回 (正文, 起句原文)。"""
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
    ('c34-wenbing', '怡红院 · 袭人问伤', 'yihong'),
    ('c34-songyao', '怡红院 · 宝钗送药', 'yihong'),
    ('c34-quan', '怡红院 · 宝钗论哥哥', 'yihong'),
    ('c34-ci', '怡红院 · 宝钗辞去', 'yihong'),
    ('c34-zhushu', '怡红院 · 袭人退去栉沐', 'yihong'),
    ('c34-mengzhong', '怡红院 · 梦中惊醒', 'yihong'),
    ('c34-daiyu-lai', '怡红院 · 黛玉探伤', 'yihong'),
    ('c34-tanbing', '怡红院 · 众人探病', 'yihong'),
    ('c34-zhao', '怡红院 · 王夫人召袭人', 'yihong'),
    ('c34-shangfang', '王夫人上房 · 问伤与香露', 'wang'),
    ('c34-jinyan', '王夫人上房 · 袭人进言', 'wang'),
    ('c34-tuofu', '王夫人上房 · 托付袭人', 'wang'),
    ('c34-xianglu', '怡红院 · 宝玉试香露', 'yihong'),
    ('c34-jiupai', '怡红院 · 宝玉赠旧帕', 'yihong'),
    ('c34-songpa', '潇湘馆 · 晴雯送旧帕', 'xiaoxiang'),
    ('c34-tipa', '潇湘馆 · 题帕三绝', 'xiaoxiang'),
    ('c34-lixiang', '梨香院 · 宝钗回母亲处', 'c7_lixiang'),
    ('c34-bianbai', '梨香院 · 薛蟠辩白', 'c7_lixiang'),
    ('c34-kouqi', '梨香院 · 宝钗含泪别母', 'c7_lixiang'),
    ('c34-huayin', '花阴之下 · 黛玉闲话', 'xiaoxiang'),
]

# 每个段落在底本里对应的「地点」字样（只作展示与目录搜索）。
PLACE_OF_SCENE = {
    'yihong': '怡红院',
    'wang': '王夫人上房',
    'xiaoxiang': '潇湘馆',
    'c7_lixiang': '梨香院',
}

# ---------------------------------------------------------------- 节点定义
# (段id, 节点id, 说话人, 底本段号, 起始子句号, 动作)
# 标题由起句自动截取（前 12 字，去标点），不再手写，免得标题与起点错位。
# 终点一律由下一个节点起点推导；每段第一个节点必须从子句 0 起。
CUTS = [
    # ================= 段 1：怡红院 · 袭人问伤 =================
    ('c34-wenbing', 'C34-001', 'narrator', 1, 0,
     ['S:baoyu:baoyu_kang', 'S:xiren:xiren_kang']),
    ('c34-wenbing', 'C34-002', 'baoyu', 1, 4, ['E:baoyu:rest:1.6']),
    ('c34-wenbing', 'C34-003', 'narrator', 1, 10, ['E:xiren:rest:1.8']),
    ('c34-wenbing', 'C34-004', 'narrator', 1, 17, ['E:xiren:rest:1.6']),
    ('c34-wenbing', 'C34-005', 'xiren', 1, 20, ['E:xiren:anger:1.8']),

    # ================= 段 1：怡红院 · 宝钗送药 =================
    ('c34-songyao', 'C34-006', 'narrator', 1, 28, ['S:maid:curtain', 'E:maid:greet:1.2']),
    ('c34-songyao', 'C34-007', 'narrator', 1, 31, ['H:maid', 'E:xiren:rest:1.2']),
    ('c34-songyao', 'C34-008', 'narrator', 1, 34,
     ['S:baochai:curtain', 'M:baochai:curtain>inner_room']),
    ('c34-songyao', 'C34-009', 'baochai', 1, 36, ['E:baochai:greet:1.6']),
    ('c34-songyao', 'C34-010', 'baochai', 1, 42, ['E:baochai:greet:1.2']),
    ('c34-songyao', 'C34-011', 'baoyu', 1, 44, ['E:baoyu:rest:1.2']),
    ('c34-songyao', 'C34-012', 'narrator', 1, 46, ['E:baochai:rest:1.4']),
    ('c34-songyao', 'C34-013', 'baochai', 1, 51, ['E:baochai:rest:1.6']),
    ('c34-songyao', 'C34-014', 'narrator', 1, 58, ['E:baochai:rest:1.8']),

    # ================= 段 1：怡红院 · 宝钗论哥哥 =================
    ('c34-quan', 'C34-015', 'narrator', 1, 71, ['E:baoyu:rest:1.8']),
    ('c34-quan', 'C34-016', 'narrator', 1, 84, ['E:baochai:rest:1.2']),
    ('c34-quan', 'C34-017', 'baochai', 1, 86, ['E:baochai:greet:1.4']),
    ('c34-quan', 'C34-018', 'narrator', 1, 88, ['E:xiren:rest:1.4']),
    ('c34-quan', 'C34-019', 'baoyu', 1, 94, ['E:baoyu:greet:1.2']),
    ('c34-quan', 'C34-020', 'narrator', 1, 96, ['E:baochai:rest:1.6']),
    ('c34-quan', 'C34-021', 'narrator', 1, 100, ['E:baochai:rest:2.0']),
    ('c34-quan', 'C34-022', 'baochai', 1, 117, ['E:baochai:greet:1.8']),
    ('c34-quan', 'C34-023', 'narrator', 1, 132, ['E:xiren:rest:1.6']),
    ('c34-quan', 'C34-024', 'narrator', 1, 138, ['E:baochai:rest:1.4']),

    # ================= 段 1：怡红院 · 宝钗辞去 =================
    ('c34-ci', 'C34-025', 'narrator', 1, 142, ['E:baochai:rest:1.2']),
    ('c34-ci', 'C34-026', 'baochai', 1, 144, ['E:baochai:greet:1.6']),
    ('c34-ci', 'C34-027', 'narrator', 1, 148,
     ['M:baochai:inner_room>curtain', 'M:xiren:xiren_kang>inner_room']),
    ('c34-ci', 'C34-028', 'xiren', 1, 150,
     ['M:xiren:inner_room>curtain>baoyu_outer', 'E:xiren:greet:1.2']),
    ('c34-ci', 'C34-029', 'baochai', 1, 154, ['E:baochai:greet:1.2']),
    ('c34-ci', 'C34-030', 'narrator', 1, 164,
     ['M:baochai:curtain>baoyu_outer>yard', 'H:baochai']),

    # ================= 段 2：怡红院 · 袭人退去栉沐 =================
    ('c34-zhushu', 'C34-031', 'narrator', 2, 0,
     ['M:xiren:baoyu_outer>curtain>inner_room', 'E:xiren:rest:1.2']),
    ('c34-zhushu', 'C34-032', 'narrator', 2, 5, ['H:xiren', 'E:baoyu:rest:1.8']),
    ('c34-zhushu', 'C34-033', 'narrator', 2, 11, ['S:maid:curtain', 'E:maid:greet:1.2']),
    ('c34-zhushu', 'C34-034', 'narrator', 2, 18, ['H:maid']),

    # ================= 段 3：怡红院 · 梦中惊醒 =================
    ('c34-mengzhong', 'C34-035', 'narrator', 3, 0, ['E:baoyu:rest:1.8']),
    ('c34-mengzhong', 'C34-036', 'narrator', 3, 4, ['E:baoyu:rest:1.2']),
    ('c34-mengzhong', 'C34-037', 'narrator', 3, 6, ['E:baoyu:rest:1.2']),

    # ================= 段 3：怡红院 · 黛玉探伤 =================
    ('c34-daiyu-lai', 'C34-038', 'narrator', 3, 8, ['S:daiyu:kang']),
    ('c34-daiyu-lai', 'C34-039', 'narrator', 3, 12, ['E:baoyu:rest:1.6']),
    ('c34-daiyu-lai', 'C34-040', 'narrator', 3, 19, ['E:baoyu:rest:1.8']),
    ('c34-daiyu-lai', 'C34-041', 'baoyu', 3, 25, ['E:baoyu:rest:1.2']),
    ('c34-daiyu-lai', 'C34-042', 'narrator', 3, 39, ['E:daiyu:rest:2.0']),
    ('c34-daiyu-lai', 'C34-043', 'narrator', 3, 43, ['E:daiyu:rest:1.6']),
    ('c34-daiyu-lai', 'C34-044', 'daiyu', 3, 47, ['E:daiyu:rest:1.2']),
    ('c34-daiyu-lai', 'C34-045', 'baoyu', 3, 49, ['E:baoyu:greet:1.6']),
    ('c34-daiyu-lai', 'C34-046', 'narrator', 3, 55, ['E:baoyu:rest:1.2']),
    ('c34-daiyu-lai', 'C34-047', 'narrator', 3, 58, ['E:daiyu:rest:1.2']),
    ('c34-daiyu-lai', 'C34-048', 'daiyu', 3, 60, ['E:daiyu:rest:1.2']),
    ('c34-daiyu-lai', 'C34-049', 'baoyu', 3, 62, ['E:baoyu:rest:1.4']),
    ('c34-daiyu-lai', 'C34-050', 'daiyu', 3, 65, ['E:daiyu:rest:1.2']),
    ('c34-daiyu-lai', 'C34-051', 'narrator', 3, 69,
     ['M:daiyu:kang>curtain>outer_room>yard', 'H:daiyu']),

    # ================= 段 3：怡红院 · 众人探病 =================
    ('c34-tanbing', 'C34-052', 'narrator', 3, 72,
     ['S:feng:curtain', 'M:feng:curtain>inner_room', 'E:feng:greet:1.6']),
    ('c34-tanbing', 'C34-053', 'narrator', 3, 77,
     ['S:xueyima:curtain', 'M:xueyima:curtain>kang', 'E:xueyima:greet:1.4']),
    ('c34-tanbing', 'C34-054', 'narrator', 3, 79, ['E:baoyu:rest:1.2']),
    ('c34-tanbing', 'C34-055', 'narrator', 3, 80,
     ['H:feng', 'H:xueyima', 'E:baoyu:rest:2.0']),
    ('c34-tanbing', 'C34-056', 'narrator', 3, 83,
     ['S:zhou_rui:curtain', 'M:zhou_rui:curtain>outer_room', 'E:zhou_rui:greet:1.4']),
    ('c34-tanbing', 'C34-057', 'narrator', 3, 89, ['S:xiren:curtain', 'E:xiren:greet:1.2']),
    ('c34-tanbing', 'C34-058', 'narrator', 3, 93,
     ['M:xiren:curtain>baoyu_outer', 'M:zhou_rui:curtain>outer_room']),
    ('c34-tanbing', 'C34-059', 'narrator', 3, 97, ['E:zhou_rui:greet:1.2']),

    # ================= 段 4：怡红院 · 王夫人召袭人 =================
    ('c34-zhao', 'C34-060', 'narrator', 4, 0,
     ['M:xiren:baoyu_outer>curtain>yard', 'M:zhou_rui:outer_room>curtain>yard', 'H:zhou_rui']),
    ('c34-zhao', 'C34-061', 'narrator', 4, 3, ['S:guide:yard', 'E:guide:greet:1.2']),
    ('c34-zhao', 'C34-062', 'narrator', 4, 6, ['E:xiren:greet:1.4']),
    ('c34-zhao', 'C34-063', 'narrator', 4, 15,
     ['M:xiren:yard>gate_step>gate', 'M:guide:yard>gate_step>gate', 'H:xiren', 'H:guide']),

    # ================= 段 4：王夫人上房 · 问伤与香露 =================
    ('c34-shangfang', 'C34-064', 'narrator', 4, 17, ['S:wang:wang_host', 'S:xiren:kang_edge']),
    ('c34-shangfang', 'C34-065', 'wang', 4, 20, ['E:wang:greet:1.4']),
    ('c34-shangfang', 'C34-066', 'xiren', 4, 23, ['E:xiren:greet:2.0']),
    ('c34-shangfang', 'C34-067', 'wang', 4, 33, ['E:wang:rest:1.2']),
    ('c34-shangfang', 'C34-068', 'xiren', 4, 36, ['E:xiren:rest:1.6']),
    ('c34-shangfang', 'C34-069', 'wang', 4, 43, ['E:wang:greet:1.2']),
    ('c34-shangfang', 'C34-070', 'xiren', 4, 45, ['E:xiren:greet:2.4']),
    ('c34-shangfang', 'C34-071', 'wang', 4, 62, ['E:wang:greet:1.8']),
    ('c34-shangfang', 'C34-072', 'narrator', 4, 73, ['S:caiyun:tea_seat', 'E:caiyun:greet:1.2']),
    ('c34-shangfang', 'C34-073', 'xiren', 4, 75, ['E:xiren:greet:1.4']),
    ('c34-shangfang', 'C34-074', 'narrator', 4, 80, ['E:caiyun:rest:1.6']),
    ('c34-shangfang', 'C34-075', 'narrator', 4, 84, ['E:xiren:rest:1.4']),
    ('c34-shangfang', 'C34-076', 'xiren', 4, 90, ['E:xiren:greet:1.2']),
    ('c34-shangfang', 'C34-077', 'wang', 4, 93, ['E:wang:greet:1.2']),

    # ================= 段 5：王夫人上房 · 袭人进言 =================
    ('c34-jinyan', 'C34-078', 'narrator', 5, 0, ['E:xiren:greet:1.2']),
    ('c34-jinyan', 'C34-079', 'narrator', 5, 6, ['E:wang:rest:1.2']),
    ('c34-jinyan', 'C34-080', 'wang', 5, 8, ['E:wang:rest:1.6']),
    ('c34-jinyan', 'C34-081', 'xiren', 5, 14, ['E:xiren:greet:1.2']),
    ('c34-jinyan', 'C34-082', 'wang', 5, 19, ['E:wang:rest:1.4']),
    ('c34-jinyan', 'C34-083', 'xiren', 5, 22, ['E:xiren:rest:1.4']),
    ('c34-jinyan', 'C34-084', 'wang', 5, 26, ['E:wang:greet:1.2']),
    ('c34-jinyan', 'C34-085', 'xiren', 5, 28, ['E:xiren:greet:1.2']),
    ('c34-jinyan', 'C34-086', 'wang', 5, 31, ['E:wang:greet:1.2']),
    ('c34-jinyan', 'C34-087', 'xiren', 5, 34, ['E:xiren:greet:1.8']),
    ('c34-jinyan', 'C34-088', 'narrator', 5, 39, ['E:wang:greet:1.6']),
    ('c34-jinyan', 'C34-089', 'wang', 5, 42, ['E:wang:rest:2.0']),
    ('c34-jinyan', 'C34-090', 'narrator', 5, 70, ['E:wang:rest:1.8']),

    # ================= 段 6：王夫人上房 · 托付袭人 =================
    ('c34-tuofu', 'C34-091', 'narrator', 6, 0, ['E:xiren:rest:1.6']),
    ('c34-tuofu', 'C34-092', 'xiren', 6, 3, ['E:xiren:greet:2.0']),
    ('c34-tuofu', 'C34-093', 'narrator', 6, 23, ['E:wang:rest:1.2']),
    ('c34-tuofu', 'C34-094', 'wang', 6, 25, ['E:wang:greet:1.8']),
    ('c34-tuofu', 'C34-095', 'xiren', 6, 36, ['E:xiren:greet:1.8']),
    ('c34-tuofu', 'C34-096', 'narrator', 6, 41, ['E:wang:anger:1.6']),
    ('c34-tuofu', 'C34-097', 'wang', 6, 44, ['E:wang:rest:1.4']),
    ('c34-tuofu', 'C34-098', 'xiren', 6, 45, ['E:xiren:greet:2.4']),
    ('c34-tuofu', 'C34-099', 'narrator', 6, 98, ['E:wang:rest:1.8']),
    ('c34-tuofu', 'C34-100', 'wang', 6, 103, ['E:wang:greet:2.0']),

    # ================= 段 6 末：怡红院 · 宝玉试香露 =================
    ('c34-xianglu', 'C34-101', 'narrator', 6, 121,
     ['S:xiren:xiren_kang', 'S:baoyu:baoyu_kang', 'E:xiren:greet:1.2']),
    ('c34-xianglu', 'C34-102', 'narrator', 6, 124, ['E:baoyu:greet:1.6']),
    ('c34-xianglu', 'C34-103', 'narrator', 6, 127, ['E:baoyu:rest:1.6']),

    # ================= 段 7：怡红院 · 宝玉赠旧帕 =================
    ('c34-jiupai', 'C34-104', 'narrator', 7, 0,
     ['H:xiren', 'S:qingwen:inner_room', 'E:qingwen:greet:1.2']),
    ('c34-jiupai', 'C34-105', 'baoyu', 7, 2, ['E:baoyu:greet:1.2']),
    ('c34-jiupai', 'C34-106', 'qingwen', 7, 5, ['E:qingwen:rest:1.4']),
    ('c34-jiupai', 'C34-107', 'baoyu', 7, 10, ['E:baoyu:rest:1.2']),
    ('c34-jiupai', 'C34-108', 'qingwen', 7, 12, ['E:qingwen:greet:1.4']),
    ('c34-jiupai', 'C34-109', 'narrator', 7, 17, ['E:baoyu:rest:1.2']),
    ('c34-jiupai', 'C34-110', 'baoyu', 7, 19, ['E:baoyu:greet:1.2']),
    ('c34-jiupai', 'C34-111', 'qingwen', 7, 22, ['E:qingwen:rest:1.4']),
    ('c34-jiupai', 'C34-112', 'baoyu', 7, 27, ['E:baoyu:greet:1.2']),

    # ================= 段 8：潇湘馆 · 晴雯送旧帕 =================
    ('c34-songpa', 'C34-113', 'narrator', 8, 0, ['S:qingwen:gate', 'S:maid:window_out']),
    ('c34-songpa', 'C34-114', 'maid', 8, 3, ['E:maid:greet:1.2']),
    ('c34-songpa', 'C34-115', 'narrator', 8, 7,
     ['M:qingwen:gate>window_out>door>chair', 'S:daiyu:bed']),
    ('c34-songpa', 'C34-116', 'qingwen', 8, 12, ['E:qingwen:greet:1.2']),
    ('c34-songpa', 'C34-117', 'daiyu', 8, 14, ['E:daiyu:rest:1.2']),
    ('c34-songpa', 'C34-118', 'qingwen', 8, 16, ['E:qingwen:greet:1.2']),
    ('c34-songpa', 'C34-119', 'narrator', 8, 18, ['E:daiyu:rest:1.6']),
    ('c34-songpa', 'C34-120', 'daiyu', 8, 23, ['E:daiyu:rest:1.4']),
    ('c34-songpa', 'C34-121', 'qingwen', 8, 27, ['E:qingwen:greet:1.2']),
    ('c34-songpa', 'C34-122', 'narrator', 8, 30, ['E:daiyu:rest:1.8']),
    ('c34-songpa', 'C34-123', 'daiyu', 8, 36, ['E:daiyu:greet:1.2']),
    ('c34-songpa', 'C34-124', 'narrator', 8, 38,
     ['M:qingwen:chair>door>window_out>gate', 'H:qingwen', 'H:maid']),

    # ================= 段 9–15：潇湘馆 · 题帕三绝 =================
    ('c34-tipa', 'C34-125', 'narrator', 9, 0, ['E:daiyu:rest:1.8']),
    ('c34-tipa', 'C34-126', 'narrator', 9, 2, ['E:daiyu:rest:2.0']),
    ('c34-tipa', 'C34-127', 'narrator', 9, 17, ['E:daiyu:rest:1.6']),
    ('c34-tipa', 'C34-128', 'narrator', 9, 20,
     ['M:daiyu:bed>chair>desk_place', 'E:daiyu:rest:1.6']),
    ('c34-tipa', 'C34-129', 'daiyu', 10, 0, ['E:daiyu:rest:2.0']),
    ('c34-tipa', 'C34-130', 'daiyu', 11, 0, ['E:daiyu:rest:1.4']),
    ('c34-tipa', 'C34-131', 'daiyu', 12, 0, ['E:daiyu:rest:2.0']),
    ('c34-tipa', 'C34-132', 'daiyu', 13, 0, ['E:daiyu:rest:1.4']),
    ('c34-tipa', 'C34-133', 'daiyu', 14, 0, ['E:daiyu:rest:2.0']),
    ('c34-tipa', 'C34-134', 'narrator', 15, 0, ['E:daiyu:rest:1.8']),
    ('c34-tipa', 'C34-135', 'narrator', 15, 4, ['E:daiyu:rest:1.4']),
    ('c34-tipa', 'C34-136', 'narrator', 15, 7,
     ['M:daiyu:desk_place>chair>bed', 'E:daiyu:rest:1.8']),

    # ================= 段 16：梨香院 · 宝钗回母亲处 =================
    ('c34-lixiang', 'C34-137', 'narrator', 16, 0,
     ['S:xueyima:xueyima', 'S:baochai:entry', 'M:baochai:entry>yard>baochai']),
    ('c34-lixiang', 'C34-138', 'narrator', 16, 6, ['E:baochai:rest:2.0']),
    ('c34-lixiang', 'C34-139', 'narrator', 16, 18, ['S:xuepan:room', 'E:xuepan:greet:1.2']),
    ('c34-lixiang', 'C34-140', 'xuepan', 16, 22, ['E:xuepan:greet:1.2']),
    ('c34-lixiang', 'C34-141', 'narrator', 16, 25, ['E:xueyima:anger:1.6']),
    ('c34-lixiang', 'C34-142', 'xueyima', 16, 28, ['E:xueyima:anger:1.8']),
    ('c34-lixiang', 'C34-143', 'narrator', 16, 31, ['E:xuepan:rest:1.2']),
    ('c34-lixiang', 'C34-144', 'xuepan', 16, 34, ['E:xuepan:rest:1.2']),
    ('c34-lixiang', 'C34-145', 'xueyima', 16, 35, ['E:xueyima:anger:1.6']),
    ('c34-lixiang', 'C34-146', 'xuepan', 16, 39, ['E:xuepan:anger:1.4']),
    ('c34-lixiang', 'C34-147', 'xueyima', 16, 42, ['E:xueyima:greet:1.2']),

    # ================= 段 16：梨香院 · 薛蟠辩白 =================
    ('c34-bianbai', 'C34-148', 'baochai', 16, 45, ['E:baochai:greet:1.4']),
    ('c34-bianbai', 'C34-149', 'baochai', 16, 49, ['E:baochai:rest:2.0']),
    ('c34-bianbai', 'C34-150', 'narrator', 16, 65, ['E:xuepan:anger:1.8']),
    ('c34-bianbai', 'C34-151', 'xuepan', 16, 72, ['E:xuepan:anger:2.0']),
    ('c34-bianbai', 'C34-152', 'narrator', 16, 92, ['E:xuepan:anger:2.0']),
    ('c34-bianbai', 'C34-153', 'narrator', 16, 94, ['E:xueyima:anger:1.6']),
    ('c34-bianbai', 'C34-154', 'xueyima', 16, 96, ['E:xueyima:anger:1.8']),
    ('c34-bianbai', 'C34-155', 'narrator', 16, 99, ['E:xuepan:anger:1.6']),
    ('c34-bianbai', 'C34-156', 'xuepan', 16, 101, ['E:xuepan:anger:1.8']),

    # ================= 段 16–17：梨香院 · 宝钗含泪别母 =================
    ('c34-kouqi', 'C34-157', 'narrator', 16, 107, ['E:baochai:greet:1.2']),
    ('c34-kouqi', 'C34-158', 'baochai', 16, 108, ['E:baochai:rest:1.8']),
    ('c34-kouqi', 'C34-159', 'xuepan', 16, 116, ['E:xuepan:anger:1.4']),
    ('c34-kouqi', 'C34-160', 'baochai', 16, 119, ['E:baochai:rest:1.4']),
    ('c34-kouqi', 'C34-161', 'xuepan', 16, 122, ['E:xuepan:anger:2.0']),
    ('c34-kouqi', 'C34-162', 'narrator', 16, 134, ['E:xueyima:anger:1.4']),
    ('c34-kouqi', 'C34-163', 'xuepan', 16, 138, ['E:xuepan:anger:1.8']),
    ('c34-kouqi', 'C34-164', 'baochai', 16, 142, ['E:baochai:rest:1.4']),
    ('c34-kouqi', 'C34-165', 'narrator', 16, 146, ['E:xuepan:rest:2.0']),
    ('c34-kouqi', 'C34-166', 'xuepan', 16, 154, ['E:xuepan:anger:1.8']),
    ('c34-kouqi', 'C34-167', 'narrator', 16, 162, ['E:baochai:rest:1.8']),
    ('c34-kouqi', 'C34-168', 'baochai', 16, 164, ['E:baochai:rest:1.8']),
    ('c34-kouqi', 'C34-169', 'narrator', 16, 167,
     ['M:xuepan:room>yard', 'H:xuepan', 'E:baochai:rest:1.8']),
    ('c34-kouqi', 'C34-170', 'xueyima', 17, 0, ['E:xueyima:rest:1.6']),
    ('c34-kouqi', 'C34-171', 'narrator', 17, 4,
     ['M:baochai:baochai>room>yard>entry', 'H:baochai', 'E:baochai:rest:1.8']),

    # ================= 段 17：花阴之下 · 黛玉闲话 =================
    ('c34-huayin', 'C34-172', 'narrator', 17, 10, ['S:daiyu:gate', 'S:baochai:window_out']),
    ('c34-huayin', 'C34-173', 'narrator', 17, 15, ['M:baochai:window_out>door']),
    ('c34-huayin', 'C34-174', 'narrator', 17, 19, ['E:daiyu:rest:1.4']),
    ('c34-huayin', 'C34-175', 'daiyu', 17, 23, ['E:daiyu:greet:1.4']),
    ('c34-huayin', 'C34-176', 'narrator', 17, 26, ['E:daiyu:rest:1.6']),
]

# 仅这一条为梦境层（para 3 开头的梦中人），其余全是 present。
DREAM_NODES = {'C34-035'}

# 额外地点名：花阴一段虽在潇湘馆场景，地名为「花阴」。
PLACE_OVERRIDE = {'c34-huayin': '花阴'}


def _strip_punct(text: str) -> str:
    return re.sub(r'[\s，。、；：？！」』“”‘’「」『』（）()…—·《》〈〉\-`\'"]', '', text)


def _title_of(para: int, s_from: int) -> str:
    """节点小标题：底本起句去标点后取前 12 字。"""
    t = _strip_punct(SENTENCES[para][s_from])
    return t[:12] if len(t) > 12 else t


def _title_anchor(sents, para, title, after):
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
        sec, nid, spk, para, s_from, acts = c
        sents = SENTENCES[para]
        title = _title_of(para, s_from)
        if para not in seen_paras:
            # 每段第一个节点必须从子句 0 起，不丢首句。
            anchor = 0
            if anchor != s_from:
                report.append((nid, para, s_from, anchor, '段首节点强制从 0 起（不丢首句）'))
        elif _strip_punct(sents[s_from]).startswith(_strip_punct(title)):
            # 标题由本句截出：起点就是它，不再搜索。
            anchor = s_from
            if (para, anchor) <= after:
                raise ValueError(f'{nid}: 起点 {anchor} 未大于上一个节点起点 {after}')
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
        fixed.append([sec, nid, spk, title, para, anchor, None, acts])
        after = (para, anchor)
    for i in range(len(fixed) - 1):
        if fixed[i][4] == fixed[i + 1][4]:
            fixed[i][6] = fixed[i + 1][5]
        else:
            fixed[i][6] = len(SENTENCES[fixed[i][4]])
    fixed[-1][6] = len(SENTENCES[fixed[-1][4]])
    return fixed, report


DESIGN_NOTES = [
    ('C34-D1', 'c34-mengzhong',
     '梦中出现的蒋玉菡与金钏儿不登台，按叙述层 dream 呈现',
     '底本段 3「只见蒋玉菡走了进来，诉说忠顺府拿他之事，又见金钏儿进来哭说为他投井之情。'
     '宝玉半梦半醒，都不在意」——是宝玉半梦半醒的梦；金钏儿已于第 32 回投井死去。',
     'C34-035 的 source.layer 记为 dream；蒋玉菡（既有资产 `jiang_yuhan`，第 28 回已登台）'
     '与金钏儿本回都不 show、不生新图。'),
    ('C34-D2', 'c34-tanbing',
     '周瑞媳妇登台用既有 `zhou_rui`，吴新登媳妇、郑好时媳妇不另造角色',
     '底本段 3「周瑞媳妇，吴新登媳妇，郑好时媳妇这几个有年纪常往来的，听见宝玉挨了打，也都进来」'
     '——三人同来同去，底本只给周瑞家的写过名字与来历（王夫人陪房）。',
     '`zhou_rui` show 于 `yihong` 的 `curtain` 并带入 `outer_room`；另两位归旁白，'
     '不为一句过场新造两张脸。'),
    ('C34-D3', 'c34-tanbing',
     '「贾母又打发了人来」不登台',
     '底本段 3「一时贾母又打发了人来」——一句带过，无台词无动作，打发的是谁也没写。',
     '只作叙述，不 show；不为一句过场拉一个 `messenger` 或 `maid` 上场。'),
    ('C34-D4', 'c34-daiyu-lai',
     '黛玉探伤在怡红院里间床前；黛玉一登台，镜头便跟着她',
     '底本段 3「宝玉从梦中惊醒，睁眼一看，不是别人，却是林黛玉」；「只见两个眼睛肿的桃儿一般」。',
     '`daiyu` show 于 `yihong` 的 `kang`（宝玉床前），`baoyu` 在 `baoyu_kang`；'
     '`MapScene.target()` 在黛玉可见时以黛玉为取景中心，这一段只留宝玉、黛玉二人，'
     '两人相隔一格，镜头跟黛玉时宝玉仍在画面里。'),
    ('C34-D5', 'c34-zhao',
     '王夫人使来的婆子用 `guide`（府中婆子群体），不新造角色',
     '底本段 4「只见王夫人使个婆子来，口称『太太叫一个跟二爷的人呢』」——无名婆子，只传一句话。',
     '`guide` show 于 `yihong` 的 `yard`，随袭人一径出园门（在 `C34-063` 与袭人同 `hide`）。'),
    ('C34-D6', 'c34-shangfang',
     '取香露的彩云用既有 `caiyun`（王夫人房中丫鬟）',
     '底本段 4「说著就唤彩云来，『把前儿的那几瓶香露拿了来』」「彩云听说，去了半日，'
     '果然拿了两瓶来，付与袭人」。',
     '`caiyun` show 于 `wang` 的 `tea_seat`；彩云是王夫人房中丫鬟，第 23 回已随王夫人出场，'
     '不新造角色。'),
    ('C34-D7', 'c34-tuofu',
     '「正触了金钏儿之事」只是王夫人心里触动，金钏儿不复活、不另开回忆层',
     '底本段 6「王夫人听了这话，如雷轰电掣的一般，正触了金钏儿之事，心内越发感爱袭人不尽」。',
     '不 show、不切回忆场景，只用王夫人的 `rest` 效果与 Node 文本交代。'),
    ('C34-D8', 'c34-xianglu',
     '袭人从王夫人上房回到怡红院，宝玉在床上试香露',
     '底本段 6「袭人连连答应著去了。回来正值宝玉睡醒，袭人回明香露之事。宝玉喜不自禁，'
     '即令调来尝试，果然香妙非常」。',
     '场景由 `wang` 切回 `yihong`：`baoyu` 在 `baoyu_kang`、`xiren` 在 `xiren_kang`。'),
    ('C34-D9', 'c34-songpa',
     '春纤没有独立 cast，以一个 `maid` 泛称',
     '底本段 8「只见春纤正在栏杆上晾手帕子，见他进来，忙摆手儿，说：『睡下了』」'
     '——春纤是黛玉房中丫鬟，全回只有这一句。',
     '用既有 `maid`（cast 的「通报丫鬟」，府中侍女群体）show 于 `xiaoxiang` 的 `window_out`；'
     '不为一句台词新造角色与美术，也不冒充紫鹃（`zijun` 另有其人）。'),
    ('C34-D10', 'c34-tipa',
     '题帕三绝按维基诗节各自成节点，「其二」「其三」是起头小标',
     '底本段 10–14「眼空蓄泪泪空垂，暗洒闲抛却为谁？尺幅鲛鮹劳解赠，叫人焉得不伤悲！」'
     '「其二」「抛珠滚玉只偷潸，镇日无心镇日闲，枕上袖边难拂拭，任他点点与斑斑。」'
     '「其三」「彩线难收面上珠，湘江旧迹已模糊，窗前亦有千竿竹，不识香痕渍也无？」',
     '三段诗与两个小标各自成节点（C34-129–C34-133），正文逐字照录底本（问号、句号照底本）；'
     '「其二」「其三」两节点只有两字，是原文的起头小标，不另加字。'),
    ('C34-D11', 'c34-tipa',
     '黛玉令掌灯、向案上研墨题帕，题毕照镜，再上床睡去',
     '底本段 9「令掌灯……便向案上研墨蘸笔，便向那两块旧帕子上走笔写道」；'
     '段 15「走至镜台揭起锦袱一照」「一时方上床睡去，犹拿著那帕子思索」。',
     '`daiyu` 在 `xiaoxiang` 图内由 `bed` 走到 `desk_place` 题写，再回 `bed`；'
     '镜台在图上无独立锚点，归入同一室内，只用叙述与文本交代。'),
    ('C34-D12', 'c34-lixiang',
     '袭人往宝钗处扑空不登台，场景直接设在梨香院薛姨妈处',
     '底本段 16「却说袭人来见宝钗，谁知宝钗不在园内，往他母亲那里去了，袭人便空手回来。'
     '等至二更，宝钗方回来」——袭人不在梨香院，也没与薛家人照面。',
     '`c7_lixiang` 开场只 show `xueyima`（`xueyima`）与 `baochai`（自 `entry` 回来）；'
     '袭人这一段不 show，只作叙述，不把她放到与梨香院同框的错位上。'),
    ('C34-D13', 'c34-lixiang',
     '薛家母女处沿用第 7/8/20 回的 `c7_lixiang`（梨香院 · 薛姨妈处）',
     '底本段 16「往他母亲那里去了」「见过母亲，只见宝钗在这里」；第 7/8/20 回梨香院用同一张图。',
     '场景用 `c7_lixiang`：薛姨妈 `xueyima`、宝钗 `baochai`、薛蟠 `room`，'
     '院落 `yard`、院门 `entry` 供进出。'),
    ('C34-D14', 'c34-lixiang',
     '薛蟠抓门闩就跑动作用 `anger` 效果与文本交代，不动图内位置',
     '底本段 16「一面嚷，一面抓起一根门闩来就跑。慌的薛姨妈一把抓住」——一把就抓住了，'
     '薛蟠没出屋。',
     '`xuepan` 留在 `room`，不给门闩造景物、不让他 move；薛蟠、薛姨妈的怒气用 `anger` 效果；'
     '直到 C34-169「赌气走到自己房里」才 move 出正房并 `hide`。'),
    ('C34-D15', 'c34-kouqi',
     '宝钗「少不得含泪别了母亲，各自回来」沿走廊出院门回房',
     '底本段 17「宝钗满心委屈气忿，待要怎样，又怕他母亲不安，少不得含泪别了母亲，'
     '各自回来，到房里整哭了一夜」。',
     '`baochai` 从 `baochai` 经 `room>yard>entry` 出梨香院并 `hide`；'
     '`FOCUS_OVERRIDE` 把 C34-171 的取景钉在 `room`，免得镜头跟着她走、把留在屋里的薛姨妈甩出画面。'),
    ('C34-D16', 'c34-huayin',
     '次日「花阴之下」设在潇湘馆外，不是梨香院门口',
     '底本段 17「次日早起来，也无心梳洗，胡乱整理整理，便出来瞧母亲。可巧遇见林黛玉独立在'
     '花阴之下，问他那里去」。',
     '底本未明言花阴在何处，按黛玉所居归到 `xiaoxiang`：`daiyu` 在 `gate`（竹影花阴之下），'
     '`baochai` 自 `window_out` 走来问话，说完便走；黛玉开口时宝钗已走在前面一回身。'),
    ('C34-D17', 'c34-tipa',
     '「却不知病由此萌」只作叙述，不另加效果',
     '底本段 15「只见腮上通红，自羡压倒桃花，却不知病由此萌」。',
     '只作叙述，不另加 effect，也不给立绘换病容（项目暂无独立病容差分）。'),
    ('C34-D18', 'c34-bianbai',
     '薛蟠口中的人物——琪官、宝玉、姨爹、珍大哥哥——只被提及，不登台',
     '底本段 16「只拿前儿琪官的事比给你们听」「那一回为他不好，姨爹打了他两下子，'
     '过后老太太不知怎么知道了，说是珍大哥哥治的」。',
     '均不 show：琪官已有 `jiang_yuhan` 资产（第 28 回），本回在梦里出现亦不登台；'
     '贾政、贾珍、贾琏本回都不出场；金钏儿、焙茗（鹅）等只被提及。'),
]


def build():
    steps = []
    cuts, report = align_cuts(CUTS)
    if report:
        print(f'区间自愈：{len(report)} 处起点被重算')
        for r in report:
            print(f'  {r[0]} p{r[1]}: {r[2]} -> {r[3]}  {r[4]}')
    for sec_id, node_id, speaker, title, para, s_from, s_to, actions in cuts:
        text, lead = cut_sent(para, s_from, s_to, extend=False)
        source = {
            'chapter': 34,
            'paragraphLead': lead,
            'textKind': 'verbatim',
            'layer': 'dream' if node_id in DREAM_NODES else 'present',
        }
        steps.append({
            'id': node_id,
            'chapter': sec_id,
            'scene': None,
            'title': title,
            'place': PLACE_OVERRIDE.get(sec_id, ''),
            'focus': '',
            'speaker': speaker,
            'text': to_display(text),
            'actions': parse_actions(actions),
            'source': source,
            '_pos': (para, s_from),
        })
    # place 依段名补全
    for step in steps:
        sec = step['chapter']
        if not step['place']:
            scene = next(s[2] for s in SECTIONS if s[0] == sec)
            step['place'] = PLACE_OF_SCENE[scene]
    return steps


# ---------------------------------------------------------------- 取景覆盖
# focus 的默认推导（move 终点 > show 落点 > 续前）管的是「人都站在哪儿」。
# 下面几处默认推导会把镜头带偏（人走出画或贴边），故指定取景锚点：
FOCUS_OVERRIDE = {
    # 宝钗辞去走到院中（030）：镜头跟着宝钗出院子，宝玉、袭人在屋里会贴画面上沿。
    # 取帘（curtain）同时框住里间、外间与院门。
    'C34-030': 'curtain',
    # 黛玉出后院而去（051）：黛玉 hide 后镜头按 move 终点落在院中，宝玉在里间床上贴边。
    'C34-051': 'curtain',
    # 袭人送周瑞家的、婆子来叫、袭人跟婆子出园门（060–063）：院里院外都有人，
    # 取 curtain 一屏收住（里间宝玉、外间袭人、院中婆子）。
    **{f'C34-{n:03d}': 'curtain' for n in range(60, 64)},
    # 宝钗含泪出梨香院（171）：她 hide 后只剩薛姨妈在正房，若按 move 终点 entry 取景，
    # 薛姨妈会在画面上方出画；取 room 框住正房。
    'C34-171': 'room',
}


def assign_scenes(steps):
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
        focus = FOCUS_OVERRIDE.get(step['id'], focus)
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
    by_para = {}
    for step3 in steps:
        by_para.setdefault(step3['_pos'][0], []).append(step3)
    for para, group in by_para.items():
        joined = ''.join(s['text'] for s in group)
        expect = to_display(PARAS[para])
        if joined != expect:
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

    probe_path = ROOT / 'artifacts' / 'probe_walkable_tmp_c34.mjs'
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
            'id': step['id'],
            'classification': 'explicit',
            'paragraphLead': step['source']['paragraphLead'],
            'excerpt': excerpt,
            'claim': step['title'],
            'narrativeLayer': step['source'].get('layer', 'present'),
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
        'chapter': 34,
        'source': {
            'edition': '维基文库《紅樓夢》第 034 回（繁体原文页）',
            'url': 'https://zh.wikisource.org/w/index.php?title=紅樓夢/第034回&action=raw',
            'retrievedAt': '2026-12-31',
            'localText': 'docs/chapter34-source.txt',
            'processing': 'MediaWiki action=raw 取回 wikitext，去模板与导航行，OpenCC 转简体；'
                          '按维基段落拆行，正文未作增删（<poem> 排版标记于生成器内剥除，不改字）。',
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
        print('第34回校验未通过，未写盘：')
        for e in errors:
            print('  ERROR', e)
        return 1

    if '--check' in sys.argv:
        print(f'第34回校验通过：{len(steps)} 节点 / {len(SECTIONS)} 段')
        return 0

    serial = []
    for step in steps:
        copy = dict(step)
        copy.pop('_pos', None)
        serial.append(copy)
    STORY.write_text(json.dumps(serial, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    sections = []
    for sec_id, title, scene in SECTIONS:
        start = next(st['id'] for st in steps if st['chapter'] == sec_id)
        sections.append({'id': sec_id, 'title': title, 'scene': scene, 'start': start, 'book': 34})
    SECTION_FILE.write_text(json.dumps(sections, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    evidence = build_evidence(steps)
    EVIDENCE.write_text(json.dumps(evidence, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'第34回已写入：{len(steps)} 节点 / {len(sections)} 段 / {len(evidence["evidence"])} 条证据')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
