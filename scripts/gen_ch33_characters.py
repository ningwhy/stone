#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成第 33 回四个新角色的立绘与 Q 版（changshi / laomumu / laida / lai_xing）。

角色依据（第三十三回底本）：
  * 长史官  —— 忠顺亲王府长史官，「只见忠顺府长史官来拜」（本回 c33-zhuangjian）
  * 老姆姆  —— 荣国府内院的老婆子，宝玉拉他求他送信（本回 c33-qiqiu）
  * 赖大    —— 贾政喝令「快叫贾琏、赖大、来兴」
  * 来兴    —— 同上；与宁国府总管来升是两个人

生成后端
--------
本机 MLX（ComfyUI 192.168.4.66:8188 离线时自动降级）：
  qwen-image-2.1-turbo 走 `image_studio.py qwen21 --backend local`；
  背景去除用同一 CLI 的 `--variant bg-removal`（内部直调 CLI 的 --transparent 出真 RGBA）。

Pipeline per character/kind:
  qwen21 t2i        -> art/source/{id}-{kind}_s{seed}-01.png   (white-bg ink figure)
  qwen21 bg-removal -> art/matted/{id}-{kind}_s{seed}-sam.png  (transparent)
Serial, resumable (skips files already present). 提交前等待本机网关空闲。
"""
import json
import subprocess
import sys
import shutil
import glob
import time
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CLI = Path.home() / '.workbuddy/skills/local-image-studio/scripts/image_studio.py'
SRC = ROOT / 'art/source'
MAT = ROOT / 'art/matted'
TMP = ROOT / 'art/tmp_gen33'
SRC.mkdir(parents=True, exist_ok=True)
MAT.mkdir(parents=True, exist_ok=True)
PY = sys.executable
GATEWAY = 'http://127.0.0.1:8766'
PLAN = json.loads((ROOT / 'art/identity/character-designs.json').read_text(encoding='utf-8'))
byid = {c['id']: c for c in PLAN['characters']}

CHARS = ['changshi', 'laomumu', 'laida', 'lai_xing']

PORTRAIT_STYLE = (
    "Chinese ink-and-wash hand-painted illustration, delicate brush lines, soft natural skin tones, "
    "a FULL-BODY standing figure from head to feet, traditional Qing-dynasty Han clothing with "
    "flowing long sleeves and a long skirt or robe, standing pose with feet visible at the bottom, "
    "slightly turned toward the viewer, gentle studio lighting. Pure white background, "
    "no text, no signature, no watermark. Game dialogue portrait.")
CHIBI_STYLE = (
    "Chinese ink-and-wash hand-painted cute chibi character, big-head small-body proportion, "
    "simplified brushwork, traditional Qing-dynasty clothing, full tiny body. Pure white background, "
    "no text, no signature, no watermark. Game map icon.")


def run(cmd):
    print('$', ' '.join(str(c) for c in cmd), flush=True)
    r = subprocess.run([PY, str(CLI)] + cmd, cwd=ROOT)
    return r.returncode == 0


def wait_for_idle(attempts=180, gap=5):
    """本机网关是单 worker：提交前等队列空闲（不取消任何人的任务）。"""
    for i in range(attempts):
        try:
            with urllib.request.urlopen(GATEWAY + '/v1/health', timeout=8) as r:
                st = json.loads(r.read().decode())
            depth = int(st.get('queued_or_running', 0))
        except Exception:
            depth = -1
        if depth <= 0:
            print(f'gateway idle after {i} check(s)', flush=True)
            return True
        print(f'gateway busy (queued_or_running={depth}), waiting {gap}s ...', flush=True)
        time.sleep(gap)
    print('gateway still busy; submitting anyway (single-worker queue, no cancel)', flush=True)
    return False


def latest(out_dir, prefix):
    cands = sorted(glob.glob(str(out_dir / f'{prefix}*')), key=lambda p: Path(p).stat().st_mtime)
    cands = [p for p in cands if p.lower().endswith('.png')]
    return Path(cands[-1]) if cands else None


def gen_one(cid, kind):
    c = byid[cid]
    seed = c['seed'] + (1 if kind == 'chibi' else 0)
    stem = f'{cid}-{kind}_s{seed}'
    src = SRC / f'{stem}-01.png'
    mat = MAT / f'{stem}-sam.png'
    face = c['prompt']
    if kind == 'portrait':
        prompt = f"{face}. {PORTRAIT_STYLE}"
        w, h = 768, 1152
    else:
        prompt = f"{face}. {CHIBI_STYLE}"
        w, h = 768, 1024
    if not src.exists():
        tmp = TMP / cid
        tmp.mkdir(parents=True, exist_ok=True)
        wait_for_idle()
        if not run(['qwen21', '--variant', 't2i', '--backend', 'local',
                    '--prompt', prompt, '--seed', str(seed),
                    '--width', str(w), '--height', str(h),
                    '--name', f'{cid}-{kind}', '--out', str(tmp),
                    '--local-timeout', '1800']):
            print('T2I FAILED', cid, kind)
            return False
        got = latest(tmp, f'{cid}-{kind}')
        if not got:
            print('NO OUTPUT', cid, kind)
            return False
        shutil.copy2(got, src)
        print('saved source', src.name, flush=True)
    if not mat.exists():
        tmp2 = TMP / f'{cid}-{kind}-matte'
        tmp2.mkdir(parents=True, exist_ok=True)
        wait_for_idle()
        # ★ 本机 CLI 的 --transparent 默认按 1024x1024 出图，不传 --width/--height 会把
        #   768x1152 的原图压成正方形（实测：matte 1024x1024，人物横向拉宽）。
        #   抠图尺寸必须等于源图尺寸，校准/裁剪才对得上。
        sw, sh = Image.open(src).size
        if not run(['qwen21', '--variant', 'bg-removal', '--backend', 'local',
                    '--image', str(src), '--width', str(sw), '--height', str(sh),
                    '--name', f'{cid}-{kind}', '--out', str(tmp2),
                    '--local-timeout', '1800']):
            print('BG-REMOVAL FAILED', cid, kind)
            return False
        got = latest(tmp2, f'{cid}-{kind}')
        if not got:
            print('NO MATTE', cid, kind)
            return False
        if Image.open(got).size != (sw, sh):
            print('MATTE SIZE MISMATCH', cid, kind, Image.open(got).size, '!=', (sw, sh))
            return False
        shutil.copy2(got, mat)
        print('saved matte', mat.name, flush=True)
    print('OK', cid, kind, flush=True)
    return True


if __name__ == '__main__':
    only = sys.argv[1:] or None
    failed = []
    for cid in CHARS:
        if only and cid not in only:
            continue
        for kind in ('portrait', 'chibi'):
            if not gen_one(cid, kind):
                failed.append(f'{cid}-{kind}')
    if failed:
        print('ALL DONE WITH FAILURES:', failed)
        sys.exit(1)
    print('ALL DONE')
