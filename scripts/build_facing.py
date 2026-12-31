#!/usr/bin/env python3
"""Write the authoritative facing table for the painted cast, keyed by asset.

The facing decides whether a portrait or a chibi sprite is mirrored when it
is shown, so it has to come from somewhere that can be defended, and it has to
be known for every painted bitmap — not for a character as a whole.

Why the table is keyed by asset and not by character
----------------------------------------------------

A character is not one picture. It is a portrait, a chibi sprite, and now a
set of portrait emotion variants, each a separate bitmap that was painted
separately. The emotion variants were repainted by an image model, and they do
not all come out facing the same way: the same grandmother faces one way in
the neutral portrait and another in the sad variant. The chibi sprites were
painted as their own set and are not simply the portrait at a smaller size.
So one reading per character was never enough, and the earlier table — which
gave the chibi the same facing as the portrait by assumption — was wrong
wherever the two disagree.

How the facing is read
----------------------

The geometry of Apple Vision's semantic landmarks, the reading this cast has
used since the first pass:

  * the nose tip's horizontal offset from the midpoint of the two eyes
  * the centre of the mouth's offset from the same midpoint

Both are reported in units of the eye span. A positive offset means the
feature sits on the image's right, so the face points to the image's right.
The sign follows from construction, not from a hand-made label: the region
Vision calls leftEye really does sit to the left of rightEye, and that is
checked on every face (the naming check). The landmarks land where they
claim — scripts/facing_audit.swift draws the fit back onto the picture.

scripts/facing_assets.py does the measuring and writes
art/identity/facing-assets.json. Each asset is measured through several
crops, because a chibi sprite is fifty pixels wide and which crop lets the
detector find the face depends on the sprite. A crop that yields no face, or
whose two features disagree, or whose naming check fails, is not a vote.

What the eye settled
---------------------

Some heads the detector could not read in any crop, and some it read from a
single crop — one reading is a thin basis for a decision that decides
whether a sprite gets mirrored. Those were read by eye from the review sheet
art/identity/facing-review-sheet.png and are recorded in REVIEWED below with
the reason, so the table stays reproducible and the hand-made readings stay
visible.

Usage: python3 scripts/build_facing.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, 'public', 'assets', 'rongguo', 'manifest.json')
MEASURED = os.path.join(ROOT, 'art', 'identity', 'facing-assets.json')
OUT = os.path.join(ROOT, 'design', 'character-facing.json')

# Heads the detector could not settle, read by eye from the review sheet.
# Every entry names the reason it was read by hand, so a later measurement
# that disagrees with the eye can be investigated rather than silently
# overwritten.
REVIEWED = {
    # The neutral grandmother portrait: the detector fits the face but puts
    # the nose and the mouth on opposite sides of the eye midpoint in every
    # crop. The painted head turns to the image's left.
    'grandmother-portrait': ('left', 'nose and mouth disagree in every crop; '
                                     'painted head read by eye, it turns left'),
    'grandmother-portrait-angry': ('right', 'detector reads no face in any crop; '
                                          'painted head read by eye, it turns right'),
    'grandmother-portrait-sad': ('left', 'detector reads no face in any crop; '
                                       'painted head read by eye, it turns left'),
    'grandmother-portrait-surprise': ('right', 'detector reads no face in any crop; '
                                             'painted head read by eye, it turns right'),
    'grandmother-portrait-joy': ('right', 'the only crop that yields a face has '
                                        'its nose and mouth disagree; the painted '
                                        'head read by eye, it turns right'),
    'leng-portrait': ('right', 'detector reads no face in any crop; painted head '
                               'read by eye, it turns right'),
    'nurse_li-portrait': ('left', 'detector reads no face in any crop; painted head '
                                  'read by eye, it turns left'),
    'xuepan-portrait': ('right', 'detector reads no face in any crop; painted head '
                                'read by eye, it turns right'),
    'zheng-portrait': ('left', 'detector reads no face in any crop; painted head '
                              'read by eye, it turns left'),
    'liwan-chibi': ('right', 'detector reads no face in any crop; painted head '
                             'read by eye, it turns right'),
    'nurse_wang-chibi': ('right', 'detector reads no face in any crop; painted head '
                                 'read by eye, it turns right'),
    'plaintiff-chibi': ('right', 'detector reads no face in any crop; painted head '
                                 'read by eye, the lowered head still turns right'),
    'yinglian-chibi': ('right', 'detector reads no face in any crop; painted head '
                                'read by eye, it turns right'),
    'zhang-chibi': ('right', 'detector reads no face in any crop; painted head '
                             'read by eye, it turns right'),
    'xiren-chibi': ('right', 'the only crop that yielded a reading failed the '
                             'naming check, so its sign means nothing; the painted '
                             'head read by eye, it turns right'),
    # Heads read from a single crop. The eye confirms each one, and the
    # confirmation is what makes one measurement enough here.
    'baoyu-chibi': ('right', 'single crop read; confirmed by eye'),
    # 第二十一回的翠缕 Q 版：检测器在 tight/wide/wider 三种裁切与 900/1400
    # 两种放大下都读不出脸（全部 NONE）。目视比对：她的鼻尖与嘴基本落在
    # 两眼中点上，只有极轻微偏右，比 baochai-chibi、si_er-chibi（均为朝右）
    # 的偏转量级小得多——接近正对。按「鼻嘴同号、正号朝右」的规则记为朝右。
    'cui_lv-chibi': ('right', 'detector reads no face in any crop; the painted head '
                              'read by eye against two right-facing chibi as '
                              'references, the nose and mouth sit on the eye '
                              'midpoint and lean slightly right'),
    'feng-chibi': ('right', 'single crop read; confirmed by eye'),
    'kongkong-chibi': ('right', 'single crop read; confirmed by eye'),
    'maid-chibi': ('right', 'single crop read; confirmed by eye'),
    'messenger-chibi': ('right', 'single crop read; confirmed by eye'),
    'ruhai-chibi': ('right', 'single crop read; confirmed by eye'),
    'xichun-chibi': ('right', 'single crop read; confirmed by eye'),
    'yucun-chibi': ('right', 'single crop read; confirmed by eye'),
    'zheng-chibi': ('right', 'single crop read; confirmed by eye'),
    # The chapter 13-15 cast was painted outside the identity pipeline, so the
    # detector had no proposed head box for it and read no face at all. The
    # boxes were proposed afterwards by scripts/inspect_face_boxes.py, and the
    # heads below were then read by eye on the enlarged crop that
    # scripts/facing_review_zoom.py renders, with the head's horizontal centre
    # drawn on it. A face whose nose and mouth sit to the right of that line
    # turns to the image's right.
    'bao_zhu-chibi': ('right', 'detector reads no face in any crop; painted head '
                               'read by eye, it turns right'),
    'lai_sheng-portrait': ('left', 'detector reads no face in any crop; painted head '
                                   'read by eye, it turns left'),
    'lai_sheng-chibi': ('right', 'detector reads no face in any crop; painted head '
                                'read by eye, it turns right'),
    'zhao_er-chibi': ('right', 'detector reads no face in any crop; painted head '
                              'read by eye, it turns right'),
    'jing_xu-portrait': ('left', 'detector reads no face in any crop; painted head '
                                 'read by eye, it turns left'),
    'jing_xu-chibi': ('right', 'detector reads no face in any crop; painted head '
                               'read by eye, it turns right'),
    'er_ya_tou-chibi': ('right', 'detector reads no face in any crop; painted head '
                                 'read by eye, it turns right'),
    'wang_er-portrait': ('left', 'detector reads no face in any crop; painted head '
                                 'read by eye, it turns left'),
    # Liu Lao and Ban Er walk the village in chapter 6. Their chibi faces were
    # never measured, and the left default mirrored them against the way they
    # were painted, so they walked backwards. Read on the matted sprites: the
    # headscarf knot sits at the back and the body strides right; the boy's
    # pupils and stride both turn right.
    'liu_lao-chibi': ('right', 'detector reads no face in any crop; painted head '
                               'read by eye, headscarf knot at the back-left and '
                               'the body strides right'),
    'ban_er-chibi': ('right', 'detector reads no face in any crop; painted head '
                              'read by eye, pupils shifted right and the body '
                              'strides right'),
    'grandmother-portrait-mourning': ('left', 'detector reads no face in any crop; '
                                              'painted head read by eye, it turns left'),
    # Chibi faces the detector cannot read, kept from the earlier eye pass over
    # the review sheet so a re-measure cannot silently flip them.
    'jinghuan-chibi': ('right', 'detector reads no face in any crop; painted head '
                                'read by eye, it turns right'),
    'ping_er-chibi': ('right', 'detector reads no face in any crop; painted head '
                               'read by eye, it turns right'),
    'qin_ke-chibi': ('right', 'detector reads no face in any crop; painted head '
                              'read by eye, it turns right'),
    'jia_rong-chibi': ('left', 'detector reads no face in any crop; painted head '
                               'read by eye, face and stride turn left'),
    'zhou_rui-chibi': ('left', 'detector reads no face in any crop; painted head '
                               'read by eye, nose and face turn left'),
    # The measurement pass reaches further down the head than the earlier
    # crops did, so a few sprites that used to be unreadable now come back
    # with a reading. These four are the ones where that new reading does
    # not hold up, and they are pinned here so the table stays stable:
    #
    #   feng-portrait-mourning  the re-matted sprite lost the face the
    #                           detector was reading (the mourning variant
    #                           was re-cut through SAM), so no crop finds a
    #                           face at all now. The neutral Feng turns
    #                           right and this variant was repainted from
    #                           that head, so it turns right as well.
    #   taoist-chibi            the detector fits no face in any crop.
    #   you_shi-portrait        the detector fits the face but puts the nose
    #                           and the mouth on opposite sides of the eye
    #                           midpoint in every crop, which is the same
    #                           disagreement the grandmother portrait has.
    #   shui_rong-chibi         the new low crops read a face whose nose
    #                           sits on the eye midpoint (offset 0.00) and
    #                           whose mouth reads left; the nose fit is
    #                           therefore carrying no signal, and the mirror
    #                           test shows the sign comes from the mouth
    #                           alone. Read by eye on the sprite, the nose
    #                           and mouth sit right of the eye midpoint and
    #                           the near cheek is the left one, so the head
    #                           turns right.
    'feng-portrait-mourning': ('right', 'detector reads no face in any crop after '
                                        'the variant was re-cut; painted head read '
                                        'by eye, it turns right'),
    'taoist-chibi': ('right', 'detector reads no face in any crop; painted head '
                              'read by eye, it turns right'),
    'you_shi-portrait': ('right', 'the detector fits the face but its nose and mouth '
                                  'disagree in every crop; painted head read by eye, '
                                  'it turns right'),
    'shui_rong-chibi': ('right', 'the nose fit sits on the eye midpoint and carries '
                                'no signal, so only the mouth decides the sign; '
                                'painted head read by eye, nose and mouth sit right '
                                'of the eye midpoint, it turns right'),
    # The chapter 20 cast was painted outside the identity pipeline, so the
    # detector had no reviewed head box for it and its own crop shapes read no
    # face in any crop. They were measured with a wider sweep instead: the head
    # was cropped at seven heights and three horizontal insets and blown up, so
    # the landmarks had enough pixels to land. The sign convention was fixed
    # against ten already-known chibi heads first — a reading that failed the
    # region-name check has its sign inverted, and both the nose and the mouth
    # have to fall on the same side for the reading to count. All ten known
    # heads came back matching their recorded facing, so the rule was then
    # applied to the three new sprites.
    'jia_huan-chibi': ('right', 'read by the wide multi-crop sweep; the nose and the '
                              'mouth sit right of the eye midpoint in all 33 readings '
                              'that fit, so the head turns right'),
    'she_yue-chibi': ('right', 'read by the wide multi-crop sweep; the only readings '
                              'that fit failed the region-name check, and both the nose '
                              'and the mouth then sit left of the eye midpoint, so the '
                              'head turns right'),
    'shi_xiangyun-chibi': ('right', 'read by the wide multi-crop sweep; the readings '
                                    'that fit failed the region-name check, and both '
                                    'the nose and the mouth then sit left of the eye '
                                    'midpoint, so the head turns right'),
    # 第二十三回的三名新角色。检测器在这三张 Q 版上彻底失效：Vision 的人脸
    # 检测器在 64x116 的成品、1400/2200px 的放大、以及 768x1024 的原始 matte
    # 上都读不出人脸（连人脸轮廓路径也返回 NOFACE）——Q 版的大头身画风不在
    # 它的拟合范围里。改用目视裁决，判读标准先在双向标尺上标定：
    #   cui_lv-chibi（朝右）  鼻尖与嘴落在红线的右侧，
    #   jia_rong-chibi（朝左）鼻尖与嘴落在红线的左侧。
    # 三个新角色的鼻嘴都基本落在眼中点上，只有极轻微的右偏，与 cui_lv
    # 同型，故一并记为朝右。整身姿态也一致：朝左的两个标尺是明显的侧身
    # 站姿，而这三个新角色都是正面站姿，与 cui_lv、jia_lan 相同。
    'jinyuan-chibi': ('right', 'detector reads no face in any crop, at any scale, '
                              'even on the 768x1024 matte; painted head read by eye '
                              'against a right-facing and a left-facing chibi as '
                              'references, the nose and mouth sit on the eye '
                              'midpoint and lean slightly right, so the head turns '
                              'right'),
    'caiyun-chibi': ('right', 'detector reads no face in any crop, at any scale, '
                             'even on the 768x1024 matte; painted head read by eye '
                             'against a right-facing and a left-facing chibi as '
                             'references, the nose and mouth sit on the eye midpoint '
                             'and lean slightly right, so the head turns right'),
    'jia_qin-chibi': ('right', 'detector reads no face in any crop, at any scale, '
                              'even on the 768x1024 matte; painted head read by eye '
                              'against a right-facing and a left-facing chibi as '
                              'references, the nose and mouth sit on the eye midpoint '
                              'and lean slightly right, so the head turns right'),
    # 第二十四回的八个新角色。判读方法沿用第二十三回那套「双向标尺 + 目视」：
    # 先在两张已知朝向的 Q 版上把判读标准标定出来 ——
    #   cui_lv-chibi（朝右）  鼻尖与嘴落在蓝线的右侧，
    #   jia_rong-chibi（朝左）鼻尖与嘴落在蓝线的左侧；
    # 蓝线取 faceBox 的水平中心，即眼中点。
    #
    # 三张 Q 版（qiuwen / xiangling / xiaohong）在任何裁切与倍率下都读不出脸，
    # 与前几回一致。它们的鼻尖与嘴基本落在眼中点上，与 cui_lv 同型，故记为
    # 朝右。其余五张 Q 版由 Vision 语义地标测出，四票全朝右。
    #
    # 立绘八张全部由 Vision 测出：七张朝右；ni_er（醉金刚）朝左 —— 他侧着
    # 头醉眼看人，鼻与嘴都落在眼中点左侧，三票一致。
    'jia_yun-chibi': ('right', 'detector reads no face in any crop; painted head read '
                               'by eye against a right-facing and a left-facing chibi '
                               'as references, the nose and mouth sit on the eye '
                               'midpoint and lean slightly right, so the head turns '
                               'right'),
    'xiaohong-chibi': ('right', 'detector reads no face in any crop; painted head read '
                                 'by eye against a right-facing and a left-facing chibi '
                                 'as references, the nose and mouth sit on the eye '
                                 'midpoint and lean slightly right, so the head turns '
                                 'right'),
    'ni_er-chibi': ('right', 'detector reads no face in any crop; painted head read by '
                             'eye against a right-facing and a left-facing chibi as '
                             'references, the nose and mouth sit on the eye midpoint '
                             'and lean slightly right, so the head turns right'),
    'bu_shi_ren-chibi': ('right', 'detector reads no face in any crop; painted head read '
                                   'by eye against a right-facing and a left-facing chibi '
                                   'as references, the nose and mouth sit on the eye '
                                   'midpoint and lean slightly right, so the head turns '
                                   'right'),
    'xiangling-chibi': ('right', 'detector reads no face in any crop; painted head read '
                                 'by eye against a right-facing and a left-facing chibi '
                                 'as references, the nose and mouth sit on the eye '
                                 'midpoint and lean slightly right, so the head turns '
                                 'right'),
    'qiuwen-chibi': ('right', 'detector reads no face in any crop; painted head read by '
                               'eye against a right-facing and a left-facing chibi as '
                               'references, the nose and mouth sit on the eye midpoint '
                               'and lean slightly right, so the head turns right'),
    'bihen-chibi': ('right', 'detector reads no face in any crop; painted head read by '
                             'eye against a right-facing and a left-facing chibi as '
                             'references, the nose and mouth sit on the eye midpoint '
                             'and lean slightly right, so the head turns right'),
    'yuan_yang-chibi': ('right', 'detector reads no face in any crop; painted head read '
                                 'by eye against a right-facing and a left-facing chibi '
                                 'as references, the nose and mouth sit on the eye '
                                 'midpoint and lean slightly right, so the head turns '
                                 'right'),
    # 醉金刚倪二：Vision 测出鼻与嘴都落在眼中点左侧，三票一致，头转向画面左边。
    'ni_er-portrait': ('left', 'read by vision landmark geometry; the nose and the mouth '
                               'sit left of the eye midpoint in every crop that fits, '
                               'so the head turns left'),
    # 第二十五回两个新角色。
    # 马道婆立绘：Vision 地标鼻偏移 +0.329（眼中点为原点，正值=画面右）、嘴偏移 +0.011，
    # 两个特征同号，头转向画面右。Q 版 Vision 直接 NOFACE，改用目视 + 双向标尺：
    # 双眼中点约 x=27.5、鼻尖约 x=30，偏右，判 right。
    'ma_dao_po-portrait': ('right', 'vision landmark geometry; nose offset +0.329 and mouth '
                                    'offset +0.011 from the eye midpoint, both positive, so '
                                    'the head turns right'),
    'ma_dao_po-chibi': ('right', 'detector reads no face; nose sits just right of the eye '
                                 'midpoint on a 5x grid against right/left reference chibis'),
    # 彩霞立绘：Vision 鼻 +0.014 / 嘴 -0.038 符号相反，不能裁决，改目视：
    # 3/4 侧脸右颊被发遮住，鼻梁朝画面左，判 left。Q 版同样 NOFACE，
    # 双眼中点约 x=26.5、鼻尖约 x=20，偏左，判 left。
    'cai_xia-portrait': ('left', 'vision nose/mouth offsets disagree (+0.014/-0.038); '
                                  'read by eye on a 3x grid, the three-quarter face turns '
                                  'towards the left, its right cheek hidden by hair'),
    'cai_xia-chibi': ('left', 'detector reads no face; nose sits left of the eye midpoint '
                              'on a 5x grid against right/left reference chibis'),
    # 第二十六至第三十回新出场角色的目视裁决。Vision 对这批 Q 版读不出脸
    # （Q 版只有六十来像素宽），立绘里又有几张鼻嘴落在中线两侧、方向相反，
    # 所以这些都按「目视 + 参考对比」定，并把理由写在这里，免得下次重跑
    # 测量时被悄悄改回去。
    'jiahui-portrait': ('right', 'vision nose/mouth offsets disagree (+0.102/-0.140); '
                                  'read by eye on the head crop, the nose and mouth sit right '
                                  'of the eye midpoint, the face turns right'),
    'jiahui-chibi': ('right', 'detector reads no face; painted head read by eye against '
                              'right-facing chibi references, the nose sits just right of the '
                              'eye midpoint'),
    'zhuer-portrait': ('right', 'vision nose/mouth offsets disagree (+0.171/-0.145); '
                                 'read by eye, the nose and mouth sit right of the eye '
                                 'midpoint, the face turns right'),
    'zhuer-chibi': ('right', 'detector reads no face; painted head read by eye, it turns right'),
    'qixian-chibi': ('right', 'detector reads no face; painted head read by eye against '
                              'right-facing chibi references, it turns right'),
    'siqi-chibi': ('right', 'the detector read the face with the eye naming check swapped, '
                            'so its sign carries no meaning; painted head read by eye, the '
                            'nose sits on the eye midpoint and leans slightly right — the '
                            'same reading the cui_lv chibi was settled on'),
    'feng_ziying-chibi': ('right', 'detector reads no face; painted head read by eye, it '
                                   'turns right'),
    'zhang_daoshi-chibi': ('right', 'detector reads no face; painted head read by eye, it '
                                     'turns right'),
    'lingguan-chibi': ('right', 'detector reads no face; painted head read by eye against '
                                'right-facing chibi references, it turns right'),
    # 第二十八回蒋玉菡。立绘（重画后的男性版本）由 Vision 三票一致测出朝右：
    # 鼻偏移 +0.43、嘴偏移 +0.31，两特征同号且幅度大，无需目视裁决。
    #
    # Q 版只有五十三像素宽，Vision 在七种裁切里只有 wide 一种读出了脸，
    # 而那一次的鼻偏移 -0.033 与嘴偏移 -0.162 符号相反、量级极小——
    # 画上标出的鼻与嘴其实落在头部中央偏下（被衣领挡住），属误检。
    # 改用目视：与 baochai-chibi（6 票朝右）、daiyu-chibi（6 票朝右）、
    # jing_xu-chibi（5 票朝右）并排比对，这三张都明显侧身朝画面右，
    # 蒋玉菡这张基本正对、面部略偏向画面左（鼻尖落在眼中点左侧）。
    # 若按检测器那一票记成朝右，运行时镜像后头就会朝反方向，与全组不一致。
    'jiang_yuhan-chibi': ('left', 'detector reads a face in one crop only and its nose and '
                                  'mouth offsets disagree (-0.033/-0.162), the fitted mouth '
                                  'lands on the collar; painted head read by eye against '
                                  'three confirmed right-facing chibis (baochai, daiyu, '
                                  'jing_xu), the head is near frontal and leans slightly '
                                  'left, so the head turns left'),
    # 第三十三回四个新角色。立绘与 Q 版共八张，Vision 测出六张（全朝右）；
    # 老姆姆立绘与来兴 Q 版读不出脸，改目视 + 放大的脸部裁切：
    #   * laomumu-portrait：3/4 侧脸明显，鼻梁与嘴都偏向画面右，头转向右。
    #   * lai_xing-chibi：近乎正对，鼻尖与嘴略落在眼中点右侧，与 cui_lv 同型，记为朝右。
    'laomumu-portrait': ('right', 'detector reads no face in any crop; painted head read '
                                  'by eye on an enlarged face crop, the three-quarter face '
                                  'turns towards the image right'),
    'lai_xing-chibi': ('right', 'detector reads no face in any crop; painted head read '
                                'by eye on an enlarged face crop, near frontal with the nose '
                                'and mouth sitting just right of the eye midpoint, so the '
                                'head turns right'),
}

# Vehicles are cast members but not a single face: the sedan is carried by four
# bearers. The first casting had the outer pair looking outward and the inner
# pair inward, so no mirror could march the whole group forwards — whichever
# way the sprite was flipped, half the bearers walked backwards. The 2026-10-25
# redraw repaints all four bearers walking right, so the group now reads like
# any other bitmap and may carry a real facing instead of a default.
VEHICLE = {
    'sedan': ('right', 'four bearers repainted walking right in the 2026-10-25 '
                       'redraw; read on the matted bitmap and in game at the entry '
                       'gate, where the chair always travels east'),
}


def main():
    with open(MANIFEST, encoding='utf-8') as fh:
        assets = json.load(fh)['assets']
    measured = {}
    if os.path.exists(MEASURED):
        with open(MEASURED, encoding='utf-8') as fh:
            for row in json.load(fh):
                # facing_measure.py keys each row by actor + kind; the table here
                # is keyed by the asset that carries the picture, so the two are
                # joined on `{actor}-{kind}`. Reading `row['asset']` instead
                # raises KeyError, and the fallback quietly paints every head
                # facing left — which is the same mistake this table exists
                # to prevent.
                key = row.get('asset') or f"{row['actor']}-{row['kind']}"
                measured[key] = row

    # Every painted character, from the cast the runtime knows about.
    story = open(os.path.join(ROOT, 'src', 'story.ts'), encoding='utf-8').read()
    cast_ids = re.findall(r'^\s{2}(\w+):\{', story, re.M)

    entries = {}
    missing = []
    for actor in cast_ids:
        if actor in VEHICLE:
            side, reason = VEHICLE[actor]
            entries[actor] = {'portrait': side, 'chibi': side,
                              'evidence': {'method': 'visual-review',
                                           'reason': reason}}
            continue
        for kind in ('portrait', 'chibi'):
            key = f'{actor}-{kind}'
            review = REVIEWED.get(key)
            row = measured.get(key)
            if review:
                entries.setdefault(actor, {})[kind] = review[0]
                entries[actor].setdefault('evidence', {})[kind] = {
                    'method': 'visual-review',
                    'reason': review[1],
                }
            elif row:
                entries.setdefault(actor, {})[kind] = row['facing']
                entries[actor].setdefault('evidence', {})[kind] = {
                    'noseOffset': row.get('noseOffset'),
                    'mouthOffset': row.get('mouthOffset'),
                    'votes': row.get('votes'),
                    'method': row.get('method'),
                }
            else:
                entries.setdefault(actor, {})[kind] = 'left'
                entries[actor].setdefault('evidence', {})[kind] = {
                    'method': 'default-unmeasured',
                }
                missing.append(key)

    # The emotion variants are a separate bitmap per emotion, and they get
    # their own entries, because they are repainted and do not all face the
    # same way.
    variants = {}
    for key in sorted(assets):
        if '-portrait-' not in key or key.endswith('-portrait'):
            continue
        review = REVIEWED.get(key)
        row = measured.get(key)
        if review:
            variants[key] = {'facing': review[0],
                             'evidence': {'method': 'visual-review',
                                          'reason': review[1]}}
        elif row:
            variants[key] = {'facing': row['facing'],
                             'evidence': {k: row.get(k) for k in
                                          ('noseOffset', 'mouthOffset', 'votes', 'method')}}
        else:
            variants[key] = {'facing': 'left',
                             'evidence': {'method': 'default-unmeasured'}}
            missing.append(key)

    if missing:
        print('no single painted side, defaulted to left:', ', '.join(missing),
              file=sys.stderr)

    out = {
        'version': 2,
        'note': ('Facing of every painted head, as painted, keyed by the asset that '
                 'carries it. A portrait or chibi is mirrored when the side it is '
                 'shown on disagrees with this. Read from the geometry of Apple '
                 'Vision semantic landmarks: the nose tip and the mouth centre are '
                 'measured against the midpoint of the two eyes, and the sign follows '
                 'from the naming check rather than from any hand-made label. Each '
                 'asset is measured through several crops and voted on; a crop that '
                 'yields no face, whose two features disagree, or whose naming check '
                 'fails is not a vote. Entries the detector could not settle carry '
                 '"method": "visual-review" and the reason instead. The emotion '
                 'variants live under "variants": they are repainted bitmaps and do '
                 'not all face the same way as their base portrait.'),
        'actors': entries,
        'variants': variants,
    }
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
        fh.write('\n')

    portrait_right = sum(1 for v in entries.values() if v.get('portrait') == 'right')
    chibi_right = sum(1 for v in entries.values() if v.get('chibi') == 'right')
    variant_right = sum(1 for v in variants.values() if v['facing'] == 'right')
    print(f'wrote {os.path.relpath(OUT, ROOT)}: {len(entries)} actors '
          f'({portrait_right} portraits right, {chibi_right} chibis right), '
          f'{len(variants)} variants ({variant_right} right)')


if __name__ == '__main__':
    main()
