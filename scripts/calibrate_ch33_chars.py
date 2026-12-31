#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校准第 33 回四个新角色（changshi / laomumu / laida / lai_xing）的立绘与 Q 版。

校准口径与 scripts/calibrate_ch28_jiangyuhan.py 一致：
  * feet anchor = 最底不透明行（alpha >= 110，与 build_art_assets.py 同阈值）的中点 x；
  * 按 **height** 缩放（立绘 600、Q 版 116），使人物与全组等高；
  * Q 版给 bodyCompress（split = 0.42 × 脚底行，factor 0.64），与旧 Q 版中位契约一致。

只增改这 8 条，不动其它条目。

用法：
  python3 scripts/calibrate_ch33_chars.py
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MAT = ROOT / 'art/matted'
CAL = ROOT / 'art/calibration.json'

CHARS = {
    'changshi': 10233110,
    'laomumu': 10233120,
    'laida': 10233130,
    'lai_xing': 10233140,
}
PORTRAIT_H = 600
CHIBI_H = 116
CHIBI_SPLIT_RATIO = 0.42
CHIBI_FACTOR = 0.64

# 本机 CLI --transparent 的抠图在左右两端各留了一列 1px 的杂点（alpha>=110，
# 会顶到脚底锚点把 anchor 拽到 x=0）。人物内容最宽只到 x 201..598，
# 所以统一清掉两侧 8px 的边条；clearRectangles 是 build_art_assets.py 已有的机制。
CLEAR_RECTS = {'portrait': [[0, 0, 8, 1152], [760, 0, 768, 1152]],
               'chibi': [[0, 0, 8, 1024], [760, 0, 768, 1024]]}


def feet_anchor(stem: str, kind: str):
    """Bottom-most opaque row, x = centre of that row (after clearRectangles)."""
    p = MAT / f'{stem}-sam.png'
    if not p.exists():
        raise FileNotFoundError(p)
    a = np.asarray(Image.open(p).convert('RGBA'))[..., 3]
    a = np.where(a >= 110, 255, 0).astype(np.uint8)
    for x0, y0, x1, y1 in CLEAR_RECTS[kind]:
        a[y0:y1, x0:x1] = 0
    rows = np.where(a.max(axis=1) > 0)[0]
    if len(rows) == 0:
        raise ValueError(f'{stem}: no opaque pixels (blank matte?)')
    feet_y = int(rows.max())
    xs = np.where(a[feet_y] > 0)[0]
    cx = int((xs.min() + xs.max()) / 2)
    return [cx, feet_y], (int(rows.min()), feet_y)


def main() -> int:
    cal = json.loads(CAL.read_text(encoding='utf-8'))
    by_id = {a['id']: a for a in cal['assets']}

    for cid, seed_base in CHARS.items():
        for kind, height in (('portrait', PORTRAIT_H), ('chibi', CHIBI_H)):
            sid = f'{cid}-{kind}'
            seed = seed_base + (1 if kind == 'chibi' else 0)
            anchor, (top, bottom) = feet_anchor(f'{sid}_s{seed}', kind)
            item = by_id.get(sid)
            if item is None:
                item = {'id': sid, 'seed': seed, 'height': height, 'anchor': anchor}
                cal['assets'].append(item)
            item.pop('width', None)
            item['seed'] = seed
            item['height'] = height
            item['anchor'] = anchor
            item['clearRectangles'] = CLEAR_RECTS[kind]
            if kind == 'chibi':
                item['bodyCompress'] = {'split': round(bottom * CHIBI_SPLIT_RATIO),
                                        'factor': CHIBI_FACTOR}
            print(f'{sid}: anchor={anchor} height={height}'
                  + (f' compress={item["bodyCompress"]}' if kind == 'chibi' else '')
                  + f'  (content rows {top}-{bottom})')

    shutil.copy2(CAL, Path('/tmp/calibration-backup-before-ch33.json'))
    CAL.write_text(json.dumps(cal, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'calibration rewritten ({len(cal["assets"])} entries)')

    by_id = {a['id']: a for a in cal['assets']}
    for cid, seed_base in CHARS.items():
        for kind, height in (('portrait', PORTRAIT_H), ('chibi', CHIBI_H)):
            sid = f'{cid}-{kind}'
            seed = seed_base + (1 if kind == 'chibi' else 0)
            src = MAT / f'{sid}_s{seed}-sam.png'
            im = Image.open(src)
            ratio = height / im.height
            w = round(im.width * ratio)
            item = by_id[sid]
            ax, ay = item['anchor']
            ax_scaled, ay_scaled = ax * ratio, ay * ratio
            ok = 0 <= ax_scaled <= w and 0 <= ay_scaled <= height + 1
            print(f'  {sid}: scaled {w}x{height} anchor=({ax_scaled:.0f},{ay_scaled:.0f})'
                  + ('' if ok else '  <== ANCHOR OUT OF BITMAP'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
