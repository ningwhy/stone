#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 33 回四个新角色（changshi / laomumu / laida / lai_xing）的成品 PNG + manifest 注册。

流程（与 scripts/reregister_jiangyuhan_manifest.py 同一套几何，避免整体重写 manifest）：
  1. 从 art/calibration.json 读 8 条新资产，复刻 build_art_assets.py 的单资产流水线：
     alpha>=110 二值化 → clearRectangles → bodyCompress → 裁透明边 → 按 height 缩放 →
     alphaFloor/solidAlphaThreshold 收边 → 存 public/assets/rongguo/{key}.png
  2. 跑 scripts/build_webp.mjs 生成 webp（已有一致 hash 不会被重写）
  3. 读 art/identity/auto-face-boxes.json（人工目视重标后的最终 PNG 坐标）里的 faceBox，
     把 8 条资产块定点插进 manifest（不动其它字节），identity.features 取自设计表。
  4. 把 8 条 alpha 报告追加进 art/alpha-report.json（art.test.ts 的 solid/faint 断言会读它）。

用法：
  python3 scripts/register_ch33_chars.py --detect   # 只做脸部提案 + 预览裁切（不写 manifest）
  python3 scripts/register_ch33_chars.py            # 构建 PNG + webp + 写 manifest + alpha-report
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CAL = ROOT / 'art/calibration.json'
DESIGNS = ROOT / 'art/identity/character-designs.json'
MANIFEST = ROOT / 'public/assets/rongguo/manifest.json'
ASSET_DIR = ROOT / 'public/assets/rongguo'
BOXES = ROOT / 'art/identity/auto-face-boxes.json'
ALPHA_REPORT = ROOT / 'art/alpha-report.json'

CHARS = ['changshi', 'laomumu', 'laida', 'lai_xing']
TARGETS = [f'{c}-{k}' for c in CHARS for k in ('portrait', 'chibi')]


def geometry(item):
    """复刻 build_art_assets.py 的几何（返回最终 PNG 与报告）。"""
    key = item['id']
    stem = f"{item.get('sourceId', key)}_s{item['seed']}"
    src = ROOT / f"art/matted/{stem}-{item.get('matteKind', 'sam')}.png"
    im = Image.open(src).convert('RGBA')
    a = np.asarray(im.getchannel('A')).copy()
    a = np.where(a >= 110, 255, 0).astype('uint8')
    im.putalpha(Image.fromarray(a))

    draw = ImageDraw.Draw(im)
    for rect in item.get('clearRectangles', []):
        draw.rectangle(rect, fill=(0, 0, 0, 0))
    for polygon in item.get('clearPolygons', []):
        draw.polygon([tuple(p) for p in polygon], fill=(0, 0, 0, 0))

    ax, ay = item['anchor']
    if 'bodyCompress' in item:
        split = item['bodyCompress']['split']
        f = item['bodyCompress']['factor']
        lower = im.crop((0, split, im.width, im.height)).resize(
            (im.width, round((im.height - split) * f)), Image.Resampling.LANCZOS)
        joined = Image.new('RGBA', (im.width, split + lower.height))
        joined.paste(im.crop((0, 0, im.width, split)), (0, 0))
        joined.paste(lower, (0, split))
        im = joined
        ay = split + (ay - split) * f if ay > split else ay

    bbox = im.getbbox()
    im = im.crop(bbox)
    ax -= bbox[0]
    ay -= bbox[1]

    factor = item['height'] / im.height
    size = (round(im.width * factor), round(im.height * factor))
    im = im.resize(size, Image.Resampling.LANCZOS)
    ax *= size[0] / (bbox[2] - bbox[0])
    ay *= size[1] / (bbox[3] - bbox[1])

    a = np.asarray(im.getchannel('A')).copy()
    a[a < item.get('alphaFloor', 16)] = 0
    a[a > item.get('solidAlphaThreshold', 210)] = 255
    im.putalpha(Image.fromarray(a))

    visible = a > 0
    solid = float((a[visible] >= 250).mean()) if visible.any() else 0.0
    faint = float((a[visible] < 90).mean()) if visible.any() else 0.0

    entry = {
        'image': f'/assets/rongguo/{key}.png',
        'width': im.width,
        'height': im.height,
        'anchor': [round(ax, 3), round(ay, 3)],
        'source': f'art/source/{stem}-01.png',
        'matte': f'art/matted/{stem}-sam.png',
        'crop': list(bbox),
        'shear': 0,
        'mirror': False,
        'bodyCompress': item.get('bodyCompress'),
    }
    report = {'asset': key, 'visiblePixels': int(visible.sum()),
              'solidAlpha250Ratio': round(solid, 5),
              'faintAlphaRatio': round(faint, 5),
              'width': im.width, 'height': im.height}
    return im, entry, report


def matte_to_final(item, box):
    """把抠图坐标的框映射到最终 PNG 坐标（与 map_facebox_to_final.py 同式）。"""
    key = item['id']
    stem = f"{item.get('sourceId', key)}_s{item['seed']}"
    im = Image.open(ROOT / f'art/matted/{stem}-sam.png').convert('RGBA')
    mx0, my0, mx1, my1 = box
    if 'bodyCompress' in item:
        split = item['bodyCompress']['split']
        f = item['bodyCompress']['factor']
        if my1 > split:
            my1 = split + (my1 - split) * f
        if my0 > split:
            my0 = split + (my0 - split) * f
        lower = im.crop((0, split, im.width, im.height)).resize(
            (im.width, round((im.height - split) * f)), Image.Resampling.LANCZOS)
        joined = Image.new('RGBA', (im.width, split + lower.height))
        joined.paste(im.crop((0, 0, im.width, split)), (0, 0))
        joined.paste(lower, (0, split))
        im = joined
    a = np.asarray(im.getchannel('A'))
    solid = np.where(a >= 110, 255, 0).astype('uint8')
    for x0, y0, x1, y1 in item.get('clearRectangles', []):
        solid[y0:y1, x0:x1] = 0
    rows = np.where(solid.max(axis=1) > 0)[0]
    cols = np.where(solid.max(axis=0) > 0)[0]
    bbox = (int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1)
    cw, ch = bbox[2] - bbox[0], bbox[3] - bbox[1]
    factor = item['height'] / ch
    fw, fh = round(cw * factor), round(ch * factor)
    sx, sy = fw / cw, fh / ch
    return [round((mx0 - bbox[0]) * sx), round((my0 - bbox[1]) * sy),
            round((mx1 - bbox[0]) * sx), round((my1 - bbox[1]) * sy)]


def detect_box(matte_path):
    """与 scripts/detect_face_box_one.py 同一检测：肤色掩码 + 上半区 + 最大连通域。"""
    im = Image.open(matte_path).convert('RGBA')
    a = np.asarray(im)
    r, g, b, al = [a[:, :, j].astype(int) for j in range(4)]
    skin = (r > 130) & (r - g > 7) & (g - b > 6) & (r - g < 68) & (al > 220)
    skin[int(im.height * .52):] = False
    scale = 1 if im.height < 200 else 3
    m = np.asarray(Image.fromarray(skin.astype('uint8') * 255)
                   .resize((im.width // scale, im.height // scale))) > 100
    seen = np.zeros_like(m)
    groups = []
    for y, x in zip(*np.where(m)):
        if seen[y, x]:
            continue
        q = [(int(x), int(y))]
        seen[y, x] = True
        pts = []
        while q:
            x0, y0 = q.pop()
            pts.append((x0, y0))
            for xx, yy in ((x0 - 1, y0), (x0 + 1, y0), (x0, y0 - 1), (x0, y0 + 1)):
                if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and m[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    q.append((xx, yy))
        if (len(pts) > max(6, im.width * im.height / scale ** 2 * .0009)
                and min(p[1] for p in pts) * scale < im.height * (.34 if scale == 1 else .20)):
            groups.append(pts)
    if not groups:
        raise ValueError(f'{matte_path.name}: no face candidate found')
    group = max(groups, key=len)
    xs = [p[0] * scale for p in group]
    ys = [p[1] * scale for p in group]
    return [min(xs), min(ys), max(xs) + scale, max(ys) + scale]


def detect(stage_dir=ROOT / 'art/tmp_gen33/facebox'):
    stage_dir.mkdir(parents=True, exist_ok=True)
    cal = {a['id']: a for a in json.loads(CAL.read_text(encoding='utf-8'))['assets']}
    boxes = json.loads(BOXES.read_text(encoding='utf-8'))
    for key in TARGETS:
        item = cal[key]
        stem = f"{item.get('sourceId', key)}_s{item['seed']}"
        matte = ROOT / f'art/matted/{stem}-sam.png'
        mbox = detect_box(matte)
        fbox = matte_to_final(item, mbox)
        boxes[key] = fbox
        print(f'{key}: matte box {mbox} -> final faceBox {fbox}')
        # 预览：把最终 PNG 按 faceBox 裁一块（带框）供目视复核
        im, entry, _ = geometry(item)
        x0, y0, x1, y1 = fbox
        pad = 40
        crop = im.crop((max(0, x0 - pad), max(0, y0 - pad),
                        min(im.width, x1 + pad), min(im.height, y1 + pad)))
        crop = crop.resize((crop.width * 3, crop.height * 3), Image.Resampling.NEAREST)
        bg = Image.new('RGB', crop.size, (240, 240, 240))
        bg.paste(crop, (0, 0), crop)
        d = ImageDraw.Draw(bg)
        d.rectangle([(x0 - max(0, x0 - pad)) * 3, (y0 - max(0, y0 - pad)) * 3,
                     (x1 - max(0, x0 - pad)) * 3, (y1 - max(0, y0 - pad)) * 3],
                    outline=(220, 0, 0), width=3)
        bg.save(stage_dir / f'{key}-facebox.png')
    BOXES.write_text(json.dumps(boxes, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'wrote {len(TARGETS)} faceBox proposals to {BOXES.relative_to(ROOT)}')
    print(f'preview crops in {stage_dir.relative_to(ROOT)}')


def compact_facebox(body):
    """House style: `"faceBox": [43,` 首元素与 `[` 同行（与既有条目一致）。"""
    lines = body.split('\n')
    out, i = [], 0
    while i < len(lines):
        m = re.match(r'^(\s*)"faceBox": \[$', lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        ind = m.group(1)
        vals, j = [], i + 1
        while j < len(lines) and not re.match(r'^\s*\]', lines[j]):
            vals.append(lines[j].strip())
            j += 1
        joined = '[' + vals[0] + '\n' + '\n'.join(ind + ' ' + v for v in vals[1:]) + '\n' + ind + ']'
        out.append(f'{ind}"faceBox": {joined}')
        i = j + 1
    return '\n'.join(out)


def render_entry(key, entry):
    body = json.dumps(entry, ensure_ascii=False, indent=1)
    return f'  {json.dumps(key)}: ' + compact_facebox(body)


def main() -> int:
    if '--detect' in sys.argv:
        detect()
        return 0

    cal = {a['id']: a for a in json.loads(CAL.read_text(encoding='utf-8'))['assets']}
    designs = {c['id']: c for c in
               json.loads(DESIGNS.read_text(encoding='utf-8'))['characters']}
    boxes = json.loads(BOXES.read_text(encoding='utf-8'))

    missing = [k for k in TARGETS if k not in boxes]
    if missing:
        print(f'ERROR: faceBox 缺失：{missing}；先跑 --detect 并目视复核', file=sys.stderr)
        return 2

    pending = {}
    reports = []
    for key in TARGETS:
        item = cal[key]
        im, entry, report = geometry(item)
        im.save(ASSET_DIR / f'{key}.png')
        cid = key.rsplit('-', 1)[0]
        pending[key] = (entry, cid, item, report)
        reports.append(report)
        print(f'{key}: {im.width}x{im.height} anchor={entry["anchor"]} crop={entry["crop"]}')

    # 生成 webp（先有 webp 才有 hash；已有一致 hash 不会被 build_webp 重写 manifest）
    r = subprocess.run(['node', 'scripts/build_webp.mjs'], cwd=ROOT)
    r.check_returncode()

    text = MANIFEST.read_text(encoding='utf-8')
    for key in TARGETS:
        entry, cid, item, report = pending[key]
        webp = ASSET_DIR / f'{key}.webp'
        digest = hashlib.md5(webp.read_bytes()).hexdigest()[:12]
        full = dict(entry)
        full['identity'] = {
            'character': cid,
            'features': designs[cid]['features'],
            'seed': item['seed'],
            'faceBox': boxes[key],
        }
        full['hash'] = digest
        block = render_entry(key, full)
        pattern = re.compile(r'  "%s": \{.*?\n  \}(?:,\n)?' % re.escape(key), re.S)
        if pattern.search(text):
            text = pattern.sub(block + ',\n', text, count=1)
        else:
            marker = '\n }\n}'
            index = text.rindex(marker)
            text = text[:index] + ',\n' + block + text[index:]

    back = json.loads(text)
    for key in TARGETS:
        ident = back['assets'][key]['identity']
        assert ident['character'] == key.rsplit('-', 1)[0], key
        assert ident['features'] == designs[ident['character']]['features'], key
        assert ident['faceBox'] == boxes[key], key
        assert back['assets'][key]['hash'] == hashlib.md5(
            (ASSET_DIR / f'{key}.webp').read_bytes()).hexdigest()[:12], key
    MANIFEST.write_text(text, encoding='utf-8')
    print(f'manifest: registered {len(TARGETS)} assets, {len(back["assets"])} total')

    alpha = json.loads(ALPHA_REPORT.read_text(encoding='utf-8'))
    alpha = [r for r in alpha if r['asset'] not in TARGETS] + reports
    ALPHA_REPORT.write_text(json.dumps(alpha, indent=2) + '\n', encoding='utf-8')
    print(f'alpha-report: {len(alpha)} entries')
    return 0


if __name__ == '__main__':
    sys.exit(main())
