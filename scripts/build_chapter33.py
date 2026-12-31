#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成第 33 回的剧情、段落、证据数据。

第 33 回底本是维基文库原文全文（docs/chapter33-source.txt），写法沿用第 24/25/30/31/32 回
确立的**底本切片式生成**：不手写正文，按**子句索引**切片，正文与 source.paragraphLead
都是切出来的；起点用「标题回锚底本」自愈，终点由下一个节点起点推导。

用法：
    python3 scripts/build_chapter33.py            # 生成
    python3 scripts/build_chapter33.py --check    # 只校验已有文件

第 33 回《手足耽耽小动唇舌　不肖种种大承笞挞》分场（底本段 1–10，para 0 是回目行）：

  王夫人院 —— 王夫人赏金钏儿娘簪环；宝玉感伤被训；宝钗进来
  贾政外书房 · 厅 —— 宝玉转过屏门撞见贾政；贾政训斥
  贾政外书房 · 书房 —— 忠顺府长史官来求琪官；宝玉受审；长史官问红汗巾
  贾政外书房 · 厅 —— 贾环告密；贾政命拿宝玉
  贾政外书房 · 厅 —— 宝玉求老姆姆送信（老姆姆耳聋）
  贾政外书房 · 书房 —— 宝玉被按在凳上打；贾政夺板盖三四十下
  贾政外书房 · 书房 —— 王夫人抱板子；哭贾珠；凤姐迎春李纨出来
  贾政外书房 · 书房 —— 贾母扶丫头走来；说要回南京；贾政跪下认罪
  贾母院 —— 凤姐骂人抬春凳；抬宝玉送贾母房；贾政退出
  怡红院二门 —— 袭人问焙茗原故；抬宝玉回怡红院床上

**本回新增 4 个角色**：忠顺府长史官、老姆姆、赖大、来兴；
**新建 1 张地图**：`jiazheng_study`（贾政外书房，三进：院—厅—书房）。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'docs' / 'chapter33-source.txt'
STORY = ROOT / 'design' / 'chapter33-story.json'
SECTION_FILE = ROOT / 'design' / 'chapter33-sections.json'
EVIDENCE = ROOT / 'design' / 'chapter33-evidence.json'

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
    ('c33-kuiyin', '王夫人院 · 金钏儿后事与宝玉感伤', 'wang'),
    ('c33-zhuangjian', '贾政外书房 · 转过屏门撞见贾政', 'jiazheng_study'),
    ('c33-qiguan', '贾政外书房 · 长史官求琪官', 'jiazheng_study'),
    ('c33-jiahuan', '贾政外书房 · 贾环告密', 'jiazheng_study'),
    ('c33-liumu', '贾政外书房 · 老姆姆送信', 'jiazheng_study'),
    ('c33-dafu', '贾政外书房 · 板子下面', 'jiazheng_study'),
    ('c33-wangfu-lai', '贾政外书房 · 王夫人抱板子', 'jiazheng_study'),
    ('c33-jiamu-lai', '贾政外书房 · 贾母说回南京', 'jiazheng_study'),
    ('c33-tai-deng', '贾政外书房 · 凤姐骂人抬春凳', 'jiazheng_study'),
    ('c33-jiamu-fang', '贾母院 · 送至贾母房', 'dinner'),
    ('c33-xiiren', '贾母院 · 众人围着疗治', 'dinner'),
    ('c33-xiiren-men', '怡红院二门 · 袭人问焙茗', 'yihong'),
]


# ---------------------------------------------------------------- 节点定义
# (段id, 节点id, 说话人, 小标题(底本原文片段), 地点, 底本段号, 起始子句号, 结束子句号, 动作)
CUTS = [
    # ---------------- c33-kuiyin：段 1 前半（王夫人院 · 金钏儿后事） ----------------
    ('c33-kuiyin', 'C33-001', 'narrator', '却说王夫人唤他母亲上来', '王夫人院', 1, 0, 4,
     ['S:wang:wang_host', 'S:baoyu:guest_seat']),
    ('c33-kuiyin', 'C33-002', 'narrator', '原来宝玉会过雨村回来听见了', '王夫人院', 1, 4, 9,
     ['E:baoyu:rest:1.8']),
    ('c33-kuiyin', 'C33-003', 'narrator', '见宝钗进来', '王夫人院', 1, 9, 16,
     ['S:baochai:tea_seat', 'H:baoyu']),

    # ---------------- c33-zhuangjian：段 1 后半（转过屏门撞见贾政） ----------------
    ('c33-zhuangjian', 'C33-004', 'narrator', '刚转过屏门', '贾政外书房', 1, 16, 19,
     ['S:baoyu:hall_step']),
    ('c33-zhuangjian', 'C33-005', 'narrator', '只听那人喝了一声', '贾政外书房', 1, 19, 26,
     ['S:zheng:hall_center', 'E:zheng:anger:1.8']),
    ('c33-zhuangjian', 'C33-006', 'zheng', '好端端的', '贾政外书房', 1, 26, 40,
     ['E:zheng:anger:2.0']),
    ('c33-zhuangjian', 'C33-007', 'narrator', '宝玉素日虽是口角伶俐', '贾政外书房', 1, 40, 47,
     ['E:baoyu:rest:2.0']),

    # ---------------- c33-qiguan：段 2（长史官来求琪官） ----------------
    ('c33-qiguan', 'C33-008', 'narrator', '贾政见他惶悚', '贾政外书房', 2, 0, 4,
     ['H:baoyu', 'M:zheng:hall_center>study_host']),
    ('c33-qiguan', 'C33-009', 'messenger', '忠顺亲王府里有人来', '贾政外书房', 2, 4, 8,
     ['S:messenger:study_entry', 'E:messenger:greet:1.4']),
    ('c33-qiguan', 'C33-010', 'narrator', '一面想一面令', '贾政外书房', 2, 8, 17,
     ['H:messenger', 'S:changshi:study_guest']),
    ('c33-qiguan', 'C33-011', 'changshi', '下官此来', '贾政外书房', 2, 17, 27,
     ['E:changshi:greet:2.0']),
    ('c33-qiguan', 'C33-012', 'zheng', '大人既奉王命而来', '贾政外书房', 2, 27, 34,
     ['E:zheng:rest:1.6']),
    ('c33-qiguan', 'C33-013', 'changshi', '也不必承办', '贾政外书房', 2, 34, 50,
     ['E:changshi:anger:2.0']),
    ('c33-qiguan', 'C33-014', 'changshi', '故此求老大人转谕令郎', '贾政外书房', 2, 50, 63,
     ['E:changshi:greet:1.8']),

    # ---------------- c33-qiguan：段 3（宝玉受审、长史官问红汗巾） ----------------
    ('c33-qiguan', 'C33-015', 'narrator', '贾政听了这话', '贾政外书房', 3, 0, 3,
     ['S:baoyu:study_center']),
    ('c33-qiguan', 'C33-016', 'zheng', '该死的奴才', '贾政外书房', 3, 3, 13,
     ['E:zheng:anger:2.0']),
    ('c33-qiguan', 'C33-017', 'baoyu', '实在不知此事', '贾政外书房', 3, 13, 19,
     ['E:baoyu:anger:1.8']),
    ('c33-qiguan', 'C33-018', 'changshi', '公子也不必掩饰', '贾政外书房', 3, 19, 27,
     ['E:changshi:anger:1.6']),
    ('c33-qiguan', 'C33-019', 'baoyu', '恐是讹传', '贾政外书房', 3, 27, 30,
     ['E:baoyu:rest:1.4']),
    ('c33-qiguan', 'C33-020', 'changshi', '既云不知此人', '贾政外书房', 3, 30, 37,
     ['E:changshi:anger:2.0']),
    ('c33-qiguan', 'C33-021', 'baoyu', '大人既知他的底细', '贾政外书房', 3, 37, 52,
     ['E:baoyu:rest:2.0']),
    ('c33-qiguan', 'C33-022', 'changshi', '我且去找一回', '贾政外书房', 3, 52, 62,
     ['E:changshi:greet:1.6', 'H:changshi']),

    # ---------------- c33-jiahuan：段 4（贾环告密） ----------------
    ('c33-jiahuan', 'C33-023', 'narrator', '贾政此时气的目“Saya"', '贾政外书房', 4, 0, 5,
     ['M:zheng:study_host>study_entry>hall_center']),
    ('c33-jiahuan', 'C33-024', 'narrator', '才回身', '贾政外书房', 4, 5, 12,
     ['S:jia_huan:hall_step']),
    ('c33-jiahuan', 'C33-025', 'zheng', '你跑什么', '贾政外书房', 4, 12, 18,
     ['E:zheng:anger:2.0']),
    ('c33-jiahuan', 'C33-026', 'jia_huan', '方才原不曾跑', '贾政外书房', 4, 18, 27,
     ['E:jia_huan:rest:2.0']),
    ('c33-jiahuan', 'C33-027', 'zheng', '好端端的', '贾政外书房', 4, 27, 39,
     ['E:zheng:anger:2.0']),
    ('c33-jiahuan', 'C33-028', 'narrator', '喝令快叫贾琏', '贾政外书房', 4, 39, 42,
     ['E:zheng:rest:1.4']),
    ('c33-jiahuan', 'C33-029', 'jia_huan', '父亲不用生气', '贾政外书房', 4, 42, 55,
     ['E:jia_huan:rest:1.8']),
    ('c33-jiahuan', 'C33-030', 'jia_huan', '我母亲告诉我说', '贾政外书房', 4, 55, 61,
     ['E:jia_huan:anger:2.0']),
    ('c33-jiahuan', 'C33-031', 'zheng', '快拿宝玉来', '贾政外书房', 4, 61, 71,
     ['E:zheng:anger:2.0']),
    ('c33-jiahuan', 'C33-032', 'narrator', '众门客仆从见贾政这个形景', '贾政外书房', 4, 71, 75,
     ['E:zheng:rest:2.0']),
    ('c33-jiahuan', 'C33-033', 'zheng', '拿宝玉', '贾政外书房', 4, 75, 83,
     ['E:zheng:anger:2.0']),
    ('c33-jiahuan', 'C33-034', 'narrator', '众小厮们只得齐声答应', '贾政外书房', 4, 83, 85,
     ['H:jia_huan']),

    # ---------------- c33-liumu：段 5（老姆姆送信） ----------------
    ('c33-liumu', 'C33-035', 'narrator', '那宝玉听见贾政吩咐他', '贾政外书房', 5, 0, 7,
     ['H:zheng', 'M:baoyu:study_center>study_entry>hall_center']),
    ('c33-liumu', 'C33-036', 'narrator', '正盼望时', '贾政外书房', 5, 7, 9,
     ['S:laomumu:hall_step']),
    ('c33-liumu', 'C33-037', 'baoyu', '快进去告诉', '贾政外书房', 5, 9, 18,
     ['E:baoyu:anger:1.8']),
    ('c33-liumu', 'C33-038', 'laomumu', '跳井让他跳去', '贾政外书房', 5, 18, 26,
     ['E:laomumu:greet:1.8']),
    ('c33-liumu', 'C33-039', 'baoyu', '你出去叫我的小厮来罢', '贾政外书房', 5, 26, 29,
     ['E:baoyu:anger:1.4']),
    ('c33-liumu', 'C33-040', 'laomumu', '有什么不了的事', '贾政外书房', 5, 29, 35,
     ['E:laomumu:greet:1.6', 'H:laomumu']),

    # ---------------- c33-dafu：段 6（打） ----------------
    ('c33-dafu', 'C33-041', 'narrator', '宝玉急的跺脚', '贾政外书房', 6, 0, 4,
     ['M:baoyu:hall_center>study_entry', 'S:zheng:study_host']),
    ('c33-dafu', 'C33-042', 'zheng', '堵起嘴来', '贾政外书房', 6, 4, 12,
     ['E:zheng:anger:2.0']),
    ('c33-dafu', 'C33-043', 'narrator', '小厮们不敢违拗', '贾政外书房', 6, 12, 15,
     ['M:baoyu:study_entry>bench']),
    ('c33-dafu', 'C33-044', 'narrator', '贾政犹嫌打轻了', '贾政外书房', 6, 15, 19,
     ['E:zheng:anger:2.0']),
    ('c33-dafu', 'C33-045', 'zheng', '你们问问他干的勾当可饶不可饶', '贾政外书房', 6, 19, 28,
     ['E:zheng:anger:2.0']),

    # ---------------- c33-wangfu-lai：段 7 前半（王夫人抱板子） ----------------
    ('c33-wangfu-lai', 'C33-046', 'narrator', '众人听这话不好听', '贾政外书房', 7, 0, 9,
     ['S:wang:court_gate', 'M:wang:court_gate>court_yard>hall_step>study_entry']),
    ('c33-wangfu-lai', 'C33-047', 'narrator', '王夫人一进房来', '贾政外书房', 7, 9, 14,
     ['E:zheng:anger:2.0']),
    ('c33-wangfu-lai', 'C33-048', 'zheng', '罢了', '贾政外书房', 7, 14, 20,
     ['E:zheng:anger:2.0']),
    ('c33-wangfu-lai', 'C33-049', 'wang', '宝玉虽然该打', '贾政外书房', 7, 20, 28,
     ['E:wang:anger:2.0']),
    ('c33-wangfu-lai', 'C33-050', 'zheng', '倒休提这话', '贾政外书房', 7, 28, 36,
     ['E:zheng:anger:2.0']),
    ('c33-wangfu-lai', 'C33-051', 'wang', '老爷虽然应当管教儿子', '贾政外书房', 7, 36, 52,
     ['E:wang:anger:2.0']),
    ('c33-wangfu-lai', 'C33-052', 'narrator', '说毕', '贾政外书房', 7, 52, 56,
     ['E:wang:rest:2.0']),
    ('c33-wangfu-lai', 'C33-053', 'narrator', '贾政听了此话', '贾政外书房', 7, 56, 58,
     ['E:zheng:rest:2.0']),
    ('c33-wangfu-lai', 'C33-054', 'wang', '苦命的儿吓', '贾政外书房', 7, 58, 61,
     ['E:wang:anger:2.0']),
    ('c33-wangfu-lai', 'C33-055', 'narrator', '此时里面的人闻得王夫人出来', '贾政外书房', 7, 61, 64,
     ['S:feng:feng_arrive', 'S:yingchun:yingchun_arrive', 'S:liwan:liwan_arrive']),
    ('c33-wangfu-lai', 'C33-056', 'narrator', '王夫人哭著贾珠的名字', '贾政外书房', 7, 73, 78,
     ['E:liwan:anger:1.8']),
    ('c33-jiamu-lai', 'C33-057', 'maid', '老太太来了', '贾政外书房', 7, 81, 83,
     ['S:maid:hall_step', 'E:maid:greet:1.2']),

    # ---------------- c33-jiamu-lai：段 7 后半（贾母来） ----------------
    ('c33-jiamu-lai', 'C33-058', 'grandmother', '先打死我', '贾政外书房', 7, 83, 88,
     ['H:maid', 'S:grandmother:grandmother_arrive']),
    ('c33-jiamu-lai', 'C33-060', 'narrator', '贾政见他母亲来了', '贾政外书房', 7, 88, 100,
     ['M:grandmother:grandmother_arrive>court_yard>hall_step>study_entry']),
    ('c33-jiamu-lai', 'C33-061', 'grandmother', '你原来是和我说话', '贾政外书房', 7, 100, 104,
     ['E:grandmother:anger:2.0']),
    ('c33-jiamu-lai', 'C33-062', 'zheng', '为儿的教训儿子', '贾政外书房', 7, 104, 110,
     ['E:zheng:rest:2.0']),
    ('c33-jiamu-lai', 'C33-063', 'grandmother', '我说一句话', '贾政外书房', 7, 110, 121,
     ['E:grandmother:anger:2.0']),
    ('c33-jiamu-lai', 'C33-064', 'zheng', '母亲也不必伤感', '贾政外书房', 7, 100, 106,
     ['E:zheng:rest:1.4']),
    ('c33-jiamu-lai', 'C33-065', 'grandmother', '你也不必和我使性子赌气的', '贾政外书房', 7, 106, 116,
     ['E:grandmother:anger:2.0']),
    ('c33-jiamu-lai', 'C33-066', 'grandmother', '我和你太太宝玉立刻回南京去', '贾政外书房', 7, 116, 121,
     ['E:grandmother:anger:2.0']),
    ('c33-jiamu-lai', 'C33-067', 'wang', '你也不必哭了', '贾政外书房', 7, 135, 144,
     ['E:wang:rest:2.0']),
    ('c33-jiamu-lai', 'C33-068', 'zheng', '母亲如此说', '贾政外书房', 7, 144, 148,
     ['E:zheng:anger:2.0']),
    ('c33-jiamu-lai', 'C33-069', 'grandmother', '你分明使我无立足之地', '贾政外书房', 7, 148, 156,
     ['E:grandmother:anger:2.0']),
    ('c33-jiamu-lai', 'C33-070', 'narrator', '贾政苦苦叩求认罪', '贾政外书房', 7, 145, 157,
     ['E:zheng:rest:2.0']),

    # ---------------- c33-tai-deng：段 8 前半（书房里抬春凳） ----------------
    ('c33-tai-deng', 'C33-071', 'narrator', '贾母一面说话', '贾政外书房', 8, 0, 7,
     ['M:grandmother:study_entry>study_center']),
    ('c33-tai-deng', 'C33-072', 'narrator', '王夫人与凤姐等解劝了一会', '贾政外书房', 8, 7, 9,
     ['E:wang:rest:2.0']),
    ('c33-tai-deng', 'C33-073', 'feng', '糊涂东西', '贾政外书房', 8, 9, 17,
     ['E:feng:anger:2.0']),

    # ---------------- c33-jiamu-fang：段 8 末–段 9（贾母院） ----------------
    ('c33-jiamu-fang', 'C33-074', 'narrator', '众人听说连忙进去', '贾母院', 8, 17, 22,
     ['S:messenger:back_door', 'S:grandmother:grandmother_place',
      'S:wang:wang_place', 'S:baoyu:liwan_place']),
    ('c33-jiamu-fang', 'C33-075', 'narrator', '彼时贾政见贾母气未全消', '贾母院', 9, 0, 5,
     ['S:zheng:back_door', 'E:zheng:rest:2.0']),
    ('c33-jiamu-fang', 'C33-076', 'wang', '你替珠儿早死了', '贾母院', 9, 5, 15,
     ['E:wang:anger:2.0']),
    ('c33-jiamu-fang', 'C33-077', 'narrator', '数落一场', '贾母院', 9, 15, 17,
     ['E:wang:anger:1.8']),
    ('c33-jiamu-fang', 'C33-078', 'narrator', '贾政听了', '贾母院', 9, 17, 20,
     ['E:zheng:rest:2.0']),
    ('c33-jiamu-fang', 'C33-079', 'grandmother', '你不出去', '贾母院', 9, 20, 26,
     ['E:grandmother:anger:2.0']),
    ('c33-jiamu-fang', 'C33-080', 'narrator', '贾政听说', '贾母院', 9, 26, 28,
     ['H:zheng']),

    # ---------------- c33-xiiren：段 10 开头（贾母院 · 众人围着） ----------------
    ('c33-xiiren', 'C33-081', 'narrator', '此时薛姨妈同宝钗', '贾母院', 10, 0, 4,
     ['S:xueyima:grandmother_greet', 'S:baochai:baoyu_greet',
      'S:xiangling:daiyu_place', 'S:xiren:tea_place', 'S:shi_xiangyun:yingchun_place']),

    # ---------------- c33-xiiren-men：段 10 后半（怡红院二门 · 问焙茗） ----------------
    ('c33-xiiren-men', 'C33-082', 'narrator', '袭人满心委屈', '怡红院', 10, 4, 12,
     ['S:xiren:gate_step']),
    ('c33-xiiren-men', 'C33-083', 'xiren', '方才好端端的', '怡红院', 10, 12, 15,
     ['S:ming_yan:gate', 'E:xiren:anger:1.8']),
    ('c33-xiiren-men', 'C33-084', 'ming_yan', '偏生我没在跟前', '怡红院', 10, 15, 20,
     ['E:ming_yan:rest:1.8']),
    ('c33-xiiren-men', 'C33-085', 'xiren', '老爷怎么得知道的', '怡红院', 10, 20, 22,
     ['E:xiren:greet:1.4']),
    ('c33-xiiren-men', 'C33-086', 'ming_yan', '那琪官的事', '怡红院', 10, 22, 30,
     ['E:ming_yan:anger:1.8']),
    ('c33-xiiren-men', 'C33-087', 'narrator', '袭人听了这两件事都对景', '怡红院', 10, 30, 32,
     ['H:ming_yan']),
    ('c33-xiiren-men', 'C33-088', 'narrator', '然后回来', '怡红院', 10, 32, 36,
     ['M:xiren:gate_step>outer_room', 'S:baoyu:kang']),
    ('c33-xiiren-men', 'C33-089', 'narrator', '众人答应', '怡红院', 10, 36, 39,
     ['M:baoyu:kang>xiren_kang']),
    ('c33-xiiren-men', 'C33-090', 'narrator', '又乱了半日', '怡红院', 10, 39, 44,
     ['E:xiren:rest:2.0']),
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
    ('C33-D1', 'c33-kuiyin',
     '开篇在王夫人院，金钏儿的母亲与僧人都不登台',
     '底本段 1「却说王夫人唤他母亲上来，拿几件簪环当面赏与，又吩咐请几众僧人念经超度」'
     '——王夫人处置金钏儿后事；「他母亲磕头谢了出去」；「几众僧人」只是吩咐。',
     '王夫人 `wang_host`、宝玉 `guest_seat`；金钏儿母亲、僧人归旁白，不 show。'),
    ('C33-D2', 'c33-kuiyin',
     '宝玉为金钏儿感伤是内心活动，按叙述节点处理，不另开时间层',
     '底本段 1「心中早又五内摧伤……恨不得此时也身亡命殒，跟了金钏儿去」；'
     '「如今见了他父亲说这些话，究竟不曾听见，只是怔呵呵的站著」。',
     '段落 speaker 为叙述；宝玉不另演「寻死」，只在文本里留出这句。'),
    ('C33-D3', 'c33-zhuangjian',
     '宝玉与贾政相撞在贾政外书房的**厅**上，不在书房里',
     '底本段 1「信步来至厅上。刚转过屏门，不想对面来了一人正往里走，可巧儿撞了个满怀」'
     '——宝玉在厅，贾政从里往外走。',
     '新图 `jiazheng_study` 的厅（A2 区）：宝玉 `hall_step`、贾政 `hall_center`；'
     '屏门 `screen_gate` 即「刚转过屏门」那一步。'),
    ('C33-D4', 'c33-qiguan',
     '长史官是王府属官，服饰须与府中仆役明显不同',
     '底本段 2「却是忠顺府长史官」；段 3 屡次「冷笑道」——官身，且言语倨傲。',
     '立绘按官宦设计：青灰或赭石官袍、束发，不着府中布衣；'
     '**新角色 `changshi`，本回首次登场**。'),
    ('C33-D5', 'c33-qiguan',
     '长史官说完就走，不留在场上',
     '底本段 3「说著，便忙忙的走了」。',
     '`C33-022` 里 `H:changshi`；此后段只剩贾政与宝玉。'),
    ('C33-D6', 'c33-jiahuan',
     '贾环从外院跑进厅上，不是从书房里出来',
     '底本段 4「才回身，忽见贾环带著几个小厮一阵乱跑」——贾政刚送走长史官回身，'
     '贾环从别处跑回。',
     '贾环 `show` 于 `hall_step`（厅门内侧），随后被喝令站住。'),
    ('C33-D7', 'c33-jiahuan',
     '贾环「贴膝跪下」「回头四顾」体现他的鬼祟，小厮们随即退开',
     '底本段 4「忙上前拉住贾政的袍襟，贴膝跪下道……说到这里，便回头四顾一看」；'
     '「贾政知意，将眼一看众小厮，小厮们明白，都往两边后面退去」。',
     '贾环在贾政近旁；小厮群用 `messenger` 表示，本段不 show（退开即可）。'),
    ('C33-D8', 'c33-jiahuan',
     '赖大与来兴只被报名字，不登台',
     '底本段 4「喝令快叫贾琏、赖大、来兴」——一句带过，无台词无动作。'
     '**注意底本作「来兴」，与 cast 里的 `lai_sheng`（来升，宁国府总管）是两个人**。',
     '本回不 show（无动作无台词）。**按用户决定**：新角色 `laida` / `lai_xing` 已登记进 '
     '`src/story.ts` 的 cast 并入库立绘+Q 版各一套，供将来回目使用；'
     '`tests/engine.test.ts` 的 `notYetOnStage` 表把二人登记为「资产已入库、尚未登台」。'),
    ('C33-D9', 'c33-liumu',
     '老姆姆从里头出来，在厅上与宝玉相遇',
     '底本段 5「正在厅上干转，怎得个人来往里头去捎信……只见一个老姆姆出来」'
     '——她从内往外走，又回到「厅上」。',
     '老姆姆 `show` 于 `hall_step`；**新角色 `laomumu`**。'
     '她不归 `messenger`：「老姆姆」是底本给的名字，且「耳聋」是情节关键。'),
    ('C33-D10', 'c33-dafu',
     '打宝玉在书房里，贾政未离开这片区域',
     '底本段 6「只见贾政的小厮走来，逼著他出去了。贾政一见，眼都红紫了」——'
     '贾政「回身」送过长史官后仍在原处。',
     '新图书房（A3 区）：贾政 `study_host`、宝玉 `bench`（受刑的凳子）、'
     '掌板小厮 `keeper`、门客 `onlooker`。'),
    ('C33-D11', 'c33-wangfu-lai',
     '王夫人从院外冲进来；凤姐、迎春、李纨在她之后从外圈赶来',
     '底本段 7「王夫人不敢先回贾母，只得忙穿衣出来……忙忙赶往书房中来」；'
     '「此时里面的人闻得王夫人出来，那李宫裁王熙凤与迎春姊妹早已出来了」。',
     '王夫人 `court_gate` → 沿路线冲进 `study_entry`；'
     '凤姐 `feng_arrive`、迎春 `yingchun_arrive`、李纨 `liwan_arrive` 都在**院中空地**'
     '（各占一格，避开院角花石遮挡），不与板子位重叠。'),
    ('C33-D12', 'c33-wangfu-lai',
     '贾珠已死，只被王夫人哭唤，不登台',
     '底本段 7「因哭出『苦命儿』来，忽又想起贾珠来，便叫著『贾珠』哭道」。',
     '只在对话与叙述里出现，不 show、不生图。'),
    ('C33-D13', 'c33-jiamu-lai',
     '贾母由丫头扶着走来，声音先从窗外传来',
     '底本段 7「只听窗外颤巍巍的声气说道……只见贾母扶著丫头，喘吁吁的走来」。',
     '贾母 `grandmother_arrive`（院中 (22,29)，避开迎春的落点）→ 沿路线进 `study_entry`；'
     '报信的丫鬟用 `maid`（cast 里的「通报丫鬟」）。'),
    ('C33-D14', 'c33-jiamu-lai',
     '贾母说要「回南京去」时，轿马只是场面话，本回并未成行',
     '底本段 7「说著便令人去看轿马」「一面只令快打点行李车轿回去」；'
     '但本回结尾宝玉仍躺在怡红院。',
     '只作叙述，不 show 轿子；`sedan` 资产本回不派上用场。'),
    ('C33-D15', 'c33-jiamu-fang',
     '抬宝玉的藤屉子春凳是在贾母房里抬出来的',
     '底本段 8「还不快进去把那藤屉子春凳抬出来呢」——凤姐骂的是要去贾母房拿凳子的人。',
     '书房段先演凤姐骂人（`c33-tai-deng`），再切到贾母院（`c33-jiamu-fang`）；'
     '抬凳的人用 `messenger`。'),
    ('C33-D16', 'c33-xiiren-men',
     '袭人问焙茗是在**怡红院二门**，不是院子里',
     '底本段 10「便越性走出来到二门前，令小厮们找了焙茗来细问」；'
     '「二门」即怡红院的院门。',
     '用 `yihong` 的 `gate` / `gate_step`；问完回 `outer_room` / `kang`。'),
    ('C33-D17', 'c33-xiiren-men',
     '薛姨妈、宝钗、香菱、湘云在贾母房里围着，不进怡红院',
     '底本段 10「此时薛姨妈同宝钗、香菱、袭人、史湘云也都在这里」——'
     '「这里」指贾母房。',
     '五人 `show` 于 `dinner` 的 `grandmother_greet` / `baoyu_greet` / `daiyu_place` / '
     '`tea_place` / `yingchun_place`；袭人随后才出走。'),
    ('C33-D18', 'c33-qiguan',
     '琪官即蒋玉菡，本回只被提及，不登台、不新造角色',
     '底本段 2–3 长史官索要「做小旦的琪官」；'
     '**第二十八回底本写明蒋玉菡自认「就是我的小名儿」**；'
     'cast 里 `jiang_yuhan` 的 relation 已写「唱小旦的伶人 · 艺名琪官」。',
     '琪官、金钏儿、赵姨娘、雨村本回全部只被提及，不 show。'),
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
                'chapter': 33,
                'paragraphLead': lead,
                'textKind': 'verbatim',
                'layer': 'present',
            },
            '_pos': (para, s_from),
        })
    return steps


# ---------------------------------------------------------------- 取景覆盖
# focus 的默认推导（move 终点 > show 落点 > 续前）管的是「人都站在哪儿」，
# 本回 jiazheng_study 是三进大图（书房—屏门—厅—外院），一屏只装得下约
# 1570×900 世界像素：成组场景里书房与厅/外院同时有人时，按推导出的 focus
# 只能框住一进，另一进的在场者会整个掉出画面（tests/chapter33.mjs 的
# 「零出画」断言实测）。这里给成组节点指定一个能把所有人框住的取景锚点。
FOCUS_OVERRIDE = {
    # 贾环在厅上告密（024-034）：贾政已走到厅中，宝玉仍在书房、贾环在厅阶。
    # 取厅中 hall_center 同时框住书房与厅。
    **{f'C33-{n:03d}': 'hall_center' for n in range(24, 35)},
    # 王夫人、凤姐、迎春、李纨、贾母先后从外院赶来（055-073）：书房（贾政/宝玉）、
    # 厅（老姆姆/丫鬟）、外院（凤姐等）三处同时有人，取厅中 hall_center 一屏全收。
    **{f'C33-{n:03d}': 'hall_center' for n in range(55, 59)},
    **{f'C33-{n:03d}': 'hall_center' for n in range(60, 74)},
    # 贾母院（dinner，074-080）：贾母、王夫人、宝玉、贾政/传话人分居房内各处，
    # 取贾母座 grandmother_place 作取景锚点。
    **{f'C33-{n:03d}': 'grandmother_place' for n in range(74, 81)},
    # 怡红院（yihong，088-090）：袭人在外间（outer_room）、宝玉在里间床上（kang→xiren_kang），
    # 取帘（curtain）作取景锚点，一屏同时框住里外两人。
    **{f'C33-{n:03d}': 'curtain' for n in range(88, 91)},
}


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
        print(f'第33回校验通过：{len(steps)} 节点 / {len(SECTIONS)} 段')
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
    print(f'第33回已写入：{len(steps)} 节点 / {len(sections)} 段 / {len(evidence["evidence"])} 条证据')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
