import math
import pygame
from data import adjust_rgb, blend_rgb, hex_to_rgb

CANVAS_W = 420
CANVAS_H = 760


def _draw_aa_poly(surface, color, pts, width=0):
    if len(pts) < 3:
        return
    if width == 0:
        pygame.draw.polygon(surface, color, pts)
        pygame.draw.aalines(surface, color, True, pts)
    else:
        pygame.draw.polygon(surface, color, pts, width)


def _bezier_pts(p0, p1, p2, steps=12):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0]
        y = u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def _draw_gem(surface, cx, cy, shape, color_rgb, size_mult=1.0):
    r = max(2.5, 4.5 * size_mult)
    light = adjust_rgb(color_rgb, 60)
    dark = adjust_rgb(color_rgb, -45)

    if shape == "oval":
        pts = [
            (cx + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 1.25)
            for a in [i * math.pi / 8 for i in range(16)]
        ]
    elif shape == "teardrop":
        pts = [
            (cx, cy - r * 1.35),
            (cx + r * 0.72, cy - r * 0.1),
            (cx + r * 0.85, cy + r * 0.65),
            (cx, cy + r * 1.15),
            (cx - r * 0.85, cy + r * 0.65),
            (cx - r * 0.72, cy - r * 0.1),
        ]
    elif shape == "marquise":
        pts = [
            (cx, cy - r * 1.4),
            (cx + r * 0.75, cy),
            (cx, cy + r * 1.4),
            (cx - r * 0.75, cy),
        ]
    elif shape == "heart":
        pts = [
            (cx, cy + r * 1.1),
            (cx - r * 1.05, cy + r * 0.1),
            (cx - r * 0.65, cy - r * 0.85),
            (cx, cy - r * 0.3),
            (cx + r * 0.65, cy - r * 0.85),
            (cx + r * 1.05, cy + r * 0.1),
        ]
    elif shape == "princess":
        pts = [
            (cx - r * 0.85, cy - r * 0.85),
            (cx + r * 0.85, cy - r * 0.85),
            (cx + r * 0.85, cy + r * 0.85),
            (cx - r * 0.85, cy + r * 0.85),
        ]
    else:  # round
        pts = [
            (cx + math.cos(a) * r, cy + math.sin(a) * r)
            for a in [i * math.pi / 8 for i in range(16)]
        ]

    _draw_aa_poly(surface, color_rgb, pts)
    pygame.draw.aalines(surface, dark, True, pts)
    inner = [(cx + (px - cx) * 0.55, cy + (py - cy) * 0.55) for px, py in pts]
    _draw_aa_poly(surface, light, inner)
    pygame.draw.circle(surface, (255, 255, 255), (int(cx - r * 0.25), int(cy - r * 0.28)), max(1, int(r * 0.24)))


def _draw_decoration_sprite(kind, color_rgb, scale, rotation):
    size = max(36, int(52 * scale))
    spr = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    light = adjust_rgb(color_rgb, 45)
    dark = adjust_rgb(color_rgb, -40)

    if kind == "bow":
        _draw_aa_poly(spr, color_rgb, [(c, c), (c - 15, c - 11), (c - 17, c + 6), (c - 3, c + 4)])
        _draw_aa_poly(spr, color_rgb, [(c, c), (c + 15, c - 11), (c + 17, c + 6), (c + 3, c + 4)])
        _draw_aa_poly(spr, dark, [(c - 3, c + 3), (c - 10, c + 17), (c - 2, c + 14)])
        _draw_aa_poly(spr, dark, [(c + 3, c + 3), (c + 10, c + 17), (c + 2, c + 14)])
        pygame.draw.circle(spr, light, (c, c + 1), 4)
    elif kind == "flower":
        for deg in range(0, 360, 60):
            rad = math.radians(deg)
            px = c + math.cos(rad) * 8
            py = c + math.sin(rad) * 8
            pygame.draw.circle(spr, color_rgb, (int(px), int(py)), 6)
            pygame.draw.circle(spr, dark, (int(px), int(py)), 6, 1)
        pygame.draw.circle(spr, (245, 223, 157), (c, c), 4)
    elif kind == "diamond":
        pts = [(c, c - 12), (c + 9, c), (c, c + 12), (c - 9, c)]
        _draw_aa_poly(spr, color_rgb, pts)
        _draw_aa_poly(spr, light, [(c, c - 7), (c + 5, c), (c, c + 7), (c - 5, c)])
        pygame.draw.circle(spr, (255, 255, 255), (c - 2, c - 3), 2)
    elif kind == "pearl":
        pygame.draw.circle(spr, color_rgb, (c, c), 7)
        pygame.draw.circle(spr, dark, (c, c), 7, 1)
        pygame.draw.circle(spr, (255, 255, 255), (c - 2, c - 2), 2)
    elif kind == "butterfly":
        _draw_aa_poly(spr, color_rgb, [(c, c), (c - 15, c - 12), (c - 16, c + 2), (c - 5, c + 5), (c - 12, c + 12), (c, c + 6)])
        _draw_aa_poly(spr, color_rgb, [(c, c), (c + 15, c - 12), (c + 16, c + 2), (c + 5, c + 5), (c + 12, c + 12), (c, c + 6)])
        pygame.draw.line(spr, (42, 31, 45), (c, c - 6), (c, c + 8), 2)
    elif kind == "ribbon":
        pts = _bezier_pts((c - 20, c), (c - 10, c - 8), (c, c), 8) + _bezier_pts((c, c), (c + 10, c + 8), (c + 20, c), 8)
        pygame.draw.lines(spr, color_rgb, False, pts, 5)
        pygame.draw.lines(spr, light, False, pts, 2)
    elif kind == "embroidery":
        pts1 = _bezier_pts((c - 15, c + 4), (c, c - 10), (c + 15, c + 4), 10)
        pts2 = _bezier_pts((c - 9, c + 8), (c, c - 4), (c + 9, c + 8), 8)
        pygame.draw.lines(spr, color_rgb, False, pts1, 2)
        pygame.draw.lines(spr, light, False, pts2, 2)
        pygame.draw.circle(spr, light, (c, c - 5), 2)
    else:  # star
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            rad = 12 if i % 2 == 0 else 5
            pts.append((c + math.cos(ang) * rad, c + math.sin(ang) * rad))
        _draw_aa_poly(spr, color_rgb, pts)

    if scale != 1.0 or rotation != 0:
        spr = pygame.transform.rotozoom(spr, -rotation, scale)
    return spr


def _draw_hair_acc_sprite(kind, color_rgb, sec_rgb, scale, rotation):
    size = max(54, int(76 * scale))
    spr = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2

    if kind == "flower_crown":
        arc = _bezier_pts((c - 30, c + 6), (c, c - 10), (c + 30, c + 6), 12)
        pygame.draw.lines(spr, (107, 142, 104), False, arc, 3)
        for i, dx in enumerate([-22, -11, 0, 11, 22]):
            fy = c - 1 + int(abs(dx) * 0.2)
            col = color_rgb if i % 2 == 0 else sec_rgb
            for deg in range(0, 360, 72):
                r = math.radians(deg)
                pygame.draw.circle(spr, col, (int(c + dx + math.cos(r) * 4), int(fy + math.sin(r) * 4)), 3)
            pygame.draw.circle(spr, (248, 225, 158), (c + dx, fy), 2)
    elif kind == "butterfly_clip":
        _draw_aa_poly(spr, color_rgb, [(c, c), (c - 12, c - 10), (c - 13, c + 2), (c - 4, c + 4), (c - 9, c + 10), (c, c + 5)])
        _draw_aa_poly(spr, color_rgb, [(c, c), (c + 12, c - 10), (c + 13, c + 2), (c + 4, c + 4), (c + 9, c + 10), (c, c + 5)])
        pygame.draw.circle(spr, sec_rgb, (c, c + 1), 2)
    elif kind == "ribbon_bow":
        _draw_aa_poly(spr, color_rgb, [(c, c), (c - 16, c - 11), (c - 17, c + 6), (c - 3, c + 4)])
        _draw_aa_poly(spr, color_rgb, [(c, c), (c + 16, c - 11), (c + 17, c + 6), (c + 3, c + 4)])
        _draw_aa_poly(spr, sec_rgb, [(c - 2, c + 3), (c - 9, c + 18), (c - 2, c + 15)])
        _draw_aa_poly(spr, sec_rgb, [(c + 2, c + 3), (c + 9, c + 18), (c + 2, c + 15)])
        pygame.draw.circle(spr, sec_rgb, (c, c + 1), 4)
    elif kind == "headband":
        arc = _bezier_pts((c - 32, c + 14), (c, c - 18), (c + 32, c + 14), 14)
        pygame.draw.lines(spr, color_rgb, False, arc, 6)
    elif kind == "mini_tiara":
        pts = [(c - 18, c + 6), (c - 12, c - 4), (c - 6, c + 2), (c, c - 10), (c + 6, c + 2), (c + 12, c - 4), (c + 18, c + 6)]
        _draw_aa_poly(spr, sec_rgb, pts)
        pygame.draw.circle(spr, color_rgb, (c, c - 3), 3)
    elif kind == "pearl_strand":
        for dx in [-22, -14, -7, 0, 7, 14, 22]:
            py = c + int((dx / 12.0) ** 2 * 2)
            pygame.draw.circle(spr, color_rgb, (c + dx, py), 3)
            pygame.draw.circle(spr, sec_rgb, (c + dx, py), 3, 1)
    elif kind == "diamond_pin":
        pygame.draw.line(spr, sec_rgb, (c - 12, c), (c + 12, c), 3)
        _draw_aa_poly(spr, color_rgb, [(c, c - 6), (c + 5, c), (c, c + 6), (c - 5, c)])
        pygame.draw.circle(spr, color_rgb, (c - 7, c), 2)
        pygame.draw.circle(spr, color_rgb, (c + 7, c), 2)
    else:  # hair_clip
        pygame.draw.rect(spr, color_rgb, (c - 12, c - 3, 24, 6), border_radius=3)
        for dx in [-6, 0, 6]:
            pygame.draw.circle(spr, sec_rgb, (c + dx, c), 2)

    if scale != 1.0 or rotation != 0:
        spr = pygame.transform.rotozoom(spr, -rotation, scale)
    return spr


def render_model_surface(look, selected_dec_id=None, selected_ha_id=None):
    surf = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
    model = look["model"]
    fashion = look["fashion"]
    jewel = look["jewellery"]
    makeup = look["makeup"]
    hair = look["hair"]
    cx = 210

    btype = model["bodyType"]
    if btype == "petite":
        s_mult, w_mult, h_mult = 0.9, 0.92, 0.93
    elif btype == "tall":
        s_mult, w_mult, h_mult = 0.98, 0.9, 0.94
    elif btype == "athletic":
        s_mult, w_mult, h_mult = 1.08, 1.05, 0.98
    else:
        s_mult, w_mult, h_mult = 1.0, 0.94, 1.06

    sh_half = 48 * s_mult
    bust_half = 36 * s_mult
    waist_half = 23 * w_mult
    hip_half = 41 * h_mult

    skin = hex_to_rgb(model["skinTone"])
    skin_light = adjust_rgb(skin, 18)
    skin_shadow = adjust_rgb(skin, -24)
    skin_deep = adjust_rgb(skin, -42)

    fab_col = hex_to_rgb(fashion["primaryColor"])
    fab_light = adjust_rgb(fab_col, 32)
    fab_dark = adjust_rgb(fab_col, -32)
    sec_col = hex_to_rgb(fashion["secondaryColor"])
    sec_dark = adjust_rgb(sec_col, -28)

    if jewel["metal"] == "silver":
        metal_col = (213, 218, 226)
        metal_dark = (138, 147, 162)
    elif jewel["metal"] == "rose_gold":
        metal_col = (227, 167, 154)
        metal_dark = (168, 105, 91)
    else:
        metal_col = (217, 177, 102)
        metal_dark = (154, 114, 48)

    gem_col = hex_to_rgb(jewel["gemColor"])
    hair_col = hex_to_rgb(hair["primaryColor"])
    hair_light = adjust_rgb(hair_col, 24)
    hair_hi = hex_to_rgb(hair["highlightColor"])
    ombre_col = hex_to_rgb(hair["ombreColor"])

    # Floor shadow
    sh_surf = pygame.Surface((160, 28), pygame.SRCALPHA)
    pygame.draw.ellipse(sh_surf, (42, 31, 45, 36), (0, 0, 160, 28))
    surf.blit(sh_surf, (cx - 80, 694))

    # 1. BACK HAIR
    h_len = hair["length"]
    h_bottom = 155 if h_len == "short" else (215 if h_len == "shoulder" else (315 if h_len == "long" else 455))
    vol = hair["volume"]
    hw = 54 * vol
    bstyle = hair["baseStyle"]
    back_fill = blend_rgb(hair_col, ombre_col, 0.35) if hair["ombreEnabled"] else hair_col

    if bstyle == "bun":
        pygame.draw.circle(surf, hair_col, (cx, 52), int(24 * vol))
        pygame.draw.ellipse(surf, hair_col, (cx - 38, 68, 76, 88))
    elif bstyle == "ponytail":
        pygame.draw.ellipse(surf, hair_col, (cx - 38, 68, 76, 88))
        pts = _bezier_pts((cx + 8, 78), (cx + 68 * vol, int(h_bottom * 0.65)), (cx + 38 * vol, h_bottom), 14) + [(cx + 12, 122)]
        _draw_aa_poly(surf, back_fill, pts)
    elif bstyle == "braids":
        pygame.draw.ellipse(surf, hair_col, (cx - 38, 68, 76, 88))
        segs = max(4, (max(220, h_bottom) - 135) // 21)
        for bx in (cx - 34, cx + 34):
            for idx in range(segs):
                ox = -2 if idx % 2 == 0 else 2
                rx = max(5, int(11 - idx * 0.3))
                col = blend_rgb(hair_col, ombre_col, idx / max(1, segs)) if hair["ombreEnabled"] else hair_col
                pygame.draw.ellipse(surf, col, (bx + ox - rx, 130 + idx * 21, rx * 2, 24))
                pygame.draw.ellipse(surf, adjust_rgb(col, -25), (bx + ox - rx, 130 + idx * 21, rx * 2, 24), 1)
    elif bstyle == "bob":
        pts = [(cx - 40, 102), (cx - 48 * vol, 165), (cx - 28, 184), (cx + 28, 184), (cx + 48 * vol, 165), (cx + 40, 102), (cx, 66)]
        _draw_aa_poly(surf, back_fill, pts)
    else:
        pts = (
            _bezier_pts((cx - 42, 96), (cx - hw - 12, (96 + h_bottom) // 2), (cx - hw * 0.85, h_bottom), 10)
            + [(cx, h_bottom + 8)]
            + _bezier_pts((cx + hw * 0.85, h_bottom), (cx + hw + 12, (96 + h_bottom) // 2), (cx + 42, 96), 10)
            + [(cx, 62)]
        )
        _draw_aa_poly(surf, back_fill, pts)
        if bstyle == "curly":
            for t in (0.38, 0.56, 0.74, 0.92):
                ly = int(120 + (h_bottom - 120) * t)
                pygame.draw.circle(surf, back_fill, (int(cx - hw + 4), ly), int(14 * vol))
                pygame.draw.circle(surf, back_fill, (int(cx + hw - 4), ly), int(14 * vol))
        if hair["highlightIntensity"] > 0.05:
            hi_col = blend_rgb(hair_col, hair_hi, hair["highlightIntensity"] * 0.65)
            pygame.draw.line(surf, hi_col, (cx - 32, 132), (cx - 38, h_bottom - 15), 3)
            pygame.draw.line(surf, hi_col, (cx + 32, 132), (cx + 38, h_bottom - 15), 3)

    # 2. LEGS & COUTURE HEELS
    _draw_aa_poly(surf, skin, [(cx - 28, 348), (cx - 24, 512), (cx - 19, 656), (cx - 11, 656), (cx - 10, 512), (cx - 4, 348)])
    _draw_aa_poly(surf, skin, [(cx + 4, 348), (cx + 10, 512), (cx + 11, 656), (cx + 19, 656), (cx + 24, 512), (cx + 28, 348)])
    _draw_aa_poly(surf, sec_col, [(cx - 21, 656), (cx - 24, 696), (cx - 16, 701), (cx - 10, 696), (cx - 10, 656)])
    _draw_aa_poly(surf, sec_col, [(cx + 10, 656), (cx + 10, 696), (cx + 16, 701), (cx + 24, 696), (cx + 21, 656)])

    # 3. ARMS
    pose = model["pose"]
    sy = 206
    if pose == "hip":
        l_arm = _bezier_pts((cx - sh_half + 4, sy), (cx - sh_half - 20, 280), (cx - sh_half - 20, 364), 10)
        r_arm = _bezier_pts((cx + sh_half - 4, sy), (cx + sh_half + 32, 270), (cx + waist_half + 16, 312), 10)
    elif pose == "curtsy":
        l_arm = _bezier_pts((cx - sh_half + 4, sy), (cx - sh_half - 26, 282), (cx - 66, 340), 10)
        r_arm = _bezier_pts((cx + sh_half - 4, sy), (cx + sh_half + 26, 282), (cx + 66, 340), 10)
    elif pose == "runway":
        l_arm = _bezier_pts((cx - sh_half + 4, sy), (cx - sh_half - 22, 286), (cx - sh_half - 28, 364), 10)
        r_arm = _bezier_pts((cx + sh_half - 4, sy), (cx + sh_half + 16, 282), (cx + sh_half + 10, 358), 10)
    else:
        l_arm = _bezier_pts((cx - sh_half + 4, sy), (cx - sh_half - 18, 286), (cx - sh_half - 18, 366), 10)
        r_arm = _bezier_pts((cx + sh_half - 4, sy), (cx + sh_half + 18, 286), (cx + sh_half + 18, 366), 10)

    for arm in (l_arm, r_arm):
        for i in range(len(arm) - 1):
            pygame.draw.line(surf, skin, arm[i], arm[i + 1], 11)
        pygame.draw.circle(surf, skin, (int(arm[-1][0]), int(arm[-1][1])), 6)

    l_hand = l_arm[-1]
    r_hand = r_arm[-1]

    # 4. TORSO SKIN
    torso_pts = [
        (cx - 15, 185),
        (cx - sh_half, 204),
        (cx - bust_half - 3, 242),
        (cx - waist_half, 296),
        (cx - hip_half, 336),
        (cx - 28, 365),
        (cx + 28, 365),
        (cx + hip_half, 336),
        (cx + waist_half, 296),
        (cx + bust_half + 3, 242),
        (cx + sh_half, 204),
        (cx + 15, 185),
    ]
    _draw_aa_poly(surf, skin, torso_pts)

    # 5. SLEEVES
    sleeves = fashion["sleeves"]
    if sleeves == "puff":
        pygame.draw.ellipse(surf, fab_col, (cx - sh_half - 20, sy - 4, 34, 38))
        pygame.draw.ellipse(surf, fab_col, (cx + sh_half - 14, sy - 4, 34, 38))
    elif sleeves == "cap":
        _draw_aa_poly(surf, fab_col, [(cx - sh_half + 8, sy - 4), (cx - sh_half - 14, sy + 14), (cx - bust_half, sy + 18)])
        _draw_aa_poly(surf, fab_col, [(cx + sh_half - 8, sy - 4), (cx + sh_half + 14, sy + 14), (cx + bust_half, sy + 18)])
    elif sleeves == "flutter":
        _draw_aa_poly(surf, fab_col, [(cx - sh_half + 6, sy), (cx - sh_half - 28, sy + 24), (cx - sh_half - 12, sy + 56), (cx - bust_half, sy + 18)])
        _draw_aa_poly(surf, fab_col, [(cx + sh_half - 6, sy), (cx + sh_half + 28, sy + 24), (cx + sh_half + 12, sy + 56), (cx + bust_half, sy + 18)])
    elif sleeves == "bell":
        _draw_aa_poly(surf, fab_col, [(cx - sh_half + 4, sy), (cx - sh_half - 32, 356), (cx - sh_half - 2, 352), (cx - sh_half + 2, 285)])
        _draw_aa_poly(surf, fab_col, [(cx + sh_half - 4, sy), (cx + sh_half + 32, 356), (cx + sh_half + 2, 352), (cx + sh_half - 2, 285)])
    elif sleeves == "long_sheer":
        sheer = (*fab_light, 175)
        sl_surf = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
        for arm in (l_arm, r_arm):
            for i in range(len(arm) - 1):
                pygame.draw.line(sl_surf, sheer, arm[i], arm[i + 1], 13)
        surf.blit(sl_surf, (0, 0))

    # 6. SKIRT & BODICE
    slen = fashion["skirtLength"]
    s_bot = 428 if slen == "mini" else (520 if slen == "midi" else (578 if slen == "tea" else (678 if slen == "floor" else 718)))
    sshape = fashion["skirtShape"]
    if sshape == "ballgown":
        flare = 95 if slen == "mini" else 156
    elif sshape == "a_line":
        flare = 72 if slen == "mini" else 112
    elif sshape == "pleated":
        flare = 78 if slen == "mini" else 120
    elif sshape == "fitted":
        flare = 40 if slen == "mini" else 34
    elif sshape == "asymmetric":
        flare = 110
    else:
        flare = 96

    wy = 294
    if fashion["silhouette"] == "casual_outfit":
        bot = 420 if slen == "mini" else 665
        skirt_pts = [
            (cx - waist_half, wy), (cx - hip_half - 8, 375), (cx - 48, bot),
            (cx - 10, bot), (cx, 395), (cx + 10, bot), (cx + 48, bot),
            (cx + hip_half + 8, 375), (cx + waist_half, wy),
        ]
    elif sshape == "mermaid":
        ky = min(505, s_bot - 40)
        mf = max(76, flare)
        skirt_pts = (
            _bezier_pts((cx - waist_half, wy), (cx - hip_half, 390), (cx - 32, ky), 8)
            + _bezier_pts((cx - 32, ky), (cx - mf, ky + 60), (cx - mf, s_bot), 8)
            + _bezier_pts((cx - mf, s_bot), (cx, s_bot + 22), (cx + mf, s_bot), 10)
            + _bezier_pts((cx + mf, s_bot), (cx + mf, ky + 60), (cx + 32, ky), 8)
            + _bezier_pts((cx + 32, ky), (cx + hip_half, 390), (cx + waist_half, wy), 8)
        )
    elif sshape == "asymmetric":
        hy = max(395, s_bot - 125)
        skirt_pts = (
            _bezier_pts((cx - waist_half, wy), (cx - hip_half - 16, 360), (cx - flare * 0.85, hy), 8)
            + _bezier_pts((cx - flare * 0.85, hy), (cx + 10, hy + 55), (cx + flare, s_bot), 10)
            + _bezier_pts((cx + flare, s_bot), (cx + hip_half + 20, 365), (cx + waist_half, wy), 8)
        )
    else:
        skirt_pts = (
            _bezier_pts((cx - waist_half, wy), (cx - hip_half - 24, (wy + s_bot) * 0.45), (cx - flare, s_bot), 12)
            + _bezier_pts((cx - flare, s_bot), (cx, s_bot + 24), (cx + flare, s_bot), 12)
            + _bezier_pts((cx + flare, s_bot), (cx + hip_half + 24, (wy + s_bot) * 0.45), (cx + waist_half, wy), 12)
        )

    skirt_fill = sec_col if fashion["silhouette"] == "skirt_top" else fab_col
    if fashion["fabric"] == "velvet":
        skirt_fill = adjust_rgb(skirt_fill, -14)
    elif fashion["fabric"] == "satin":
        skirt_fill = blend_rgb(skirt_fill, adjust_rgb(skirt_fill, 26), 0.35)

    # Render dress onto clipped dress layer for patterns & glitter
    dress_layer = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
    _draw_aa_poly(dress_layer, (*skirt_fill, 232 if fashion["fabric"] == "organza" else 255), skirt_pts)

    # Bodice polygon
    by = 224
    neck = fashion["neckline"]
    if neck == "sweetheart":
        top_edge = _bezier_pts((cx - bust_half, by + 2), (cx - bust_half * 0.45, by - 14), (cx, by + 10), 6) + _bezier_pts((cx, by + 10), (cx + bust_half * 0.45, by - 14), (cx + bust_half, by + 2), 6)
    elif neck == "v_neck":
        top_edge = [(cx - sh_half * 0.72, by - 18), (cx, by + 28), (cx + sh_half * 0.72, by - 18)]
    elif neck == "off_shoulder":
        top_edge = _bezier_pts((cx - sh_half * 1.02, by + 8), (cx, by + 16), (cx + sh_half * 1.02, by + 8), 8)
    elif neck == "halter":
        top_edge = [(cx - 14, 186), (cx + 14, 186), (cx + bust_half, by + 8), (cx - bust_half, by + 8)]
    elif neck == "boat":
        top_edge = _bezier_pts((cx - sh_half * 0.82, by - 16), (cx, by - 6), (cx + sh_half * 0.82, by - 16), 8)
    else:
        top_edge = [(cx - bust_half, by), (cx, by + 6), (cx + bust_half, by)]

    bodice_pts = top_edge + [(cx + bust_half + 2, 255), (cx + waist_half, 295), (cx - waist_half, 295), (cx - bust_half - 2, 255)]
    _draw_aa_poly(dress_layer, fab_col, bodice_pts)

    # Fabric sheen / lace / glitter mask clipped inside dress
    mask_surf = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
    _draw_aa_poly(mask_surf, (255, 255, 255, 255), skirt_pts)
    _draw_aa_poly(mask_surf, (255, 255, 255, 255), bodice_pts)

    tex = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
    if fashion["fabric"] in ("lace",):
        for gx in range(80, 350, 16):
            for gy in range(210, s_bot + 10, 16):
                pygame.draw.circle(tex, (255, 255, 255, 95), (gx, gy), 6, 1)
    if fashion["fabric"] == "glitter":
        for gx in range(70, 360, 17):
            for gy in range(210, s_bot + 12, 19):
                ox = (gy * 7) % 11
                pygame.draw.circle(tex, (255, 252, 230, 195), (gx + ox, gy), 1)

    pat = fashion["pattern"]
    if pat == "floral_embroidery":
        for gx in range(90, 340, 32):
            for gy in range(230, s_bot, 32):
                pygame.draw.circle(tex, (*sec_col, 165), (gx, gy), 3)
                for dx, dy in [(-4, 0), (4, 0), (0, -4), (0, 4)]:
                    pygame.draw.circle(tex, (255, 255, 255, 110), (gx + dx, gy + dy), 2)
    elif pat == "stars_celestial":
        for gx in range(90, 340, 34):
            for gy in range(230, s_bot, 34):
                pygame.draw.circle(tex, (*sec_col, 180), (gx, gy), 2)
                pygame.draw.line(tex, (*sec_col, 150), (gx - 4, gy), (gx + 4, gy), 1)
                pygame.draw.line(tex, (*sec_col, 150), (gx, gy - 4), (gx, gy + 4), 1)
    elif pat == "damask":
        for gx in range(90, 340, 28):
            for gy in range(230, s_bot, 28):
                pygame.draw.polygon(tex, (*sec_col, 110), [(gx, gy - 8), (gx + 6, gy), (gx, gy + 8), (gx - 6, gy)], 1)
    elif pat == "polka_pearl":
        for gx in range(90, 340, 24):
            for gy in range(230, s_bot, 24):
                pygame.draw.circle(tex, (255, 255, 255, 165), (gx, gy), 3)
    elif pat == "ombre_shimmer":
        for y in range(295, s_bot, 3):
            t = (y - 295) / max(1, s_bot - 295)
            pygame.draw.line(tex, (*sec_col, int(t * 175)), (50, y), (370, y), 3)

    tex.blit(mask_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    dress_layer.blit(tex, (0, 0))

    # Skirt folds & outline
    for fx in (-18, 0, 18):
        pygame.draw.aaline(dress_layer, (*fab_dark, 110), (cx + fx // 2, 302), (cx + fx * 2, s_bot - 10))
    pygame.draw.aalines(dress_layer, fab_dark, True, skirt_pts)
    pygame.draw.aalines(dress_layer, fab_dark, True, bodice_pts)

    # Waist sash
    sash_pts = [(cx - waist_half - 1, 291), (cx + waist_half + 1, 291), (cx + waist_half + 2, 298), (cx - waist_half - 2, 298)]
    _draw_aa_poly(dress_layer, sec_col, sash_pts)
    pygame.draw.aalines(dress_layer, sec_dark, True, sash_pts)

    if fashion["silhouette"] == "runway_couture":
        cape_pts = [(cx - waist_half, 294), (cx - 128, min(725, s_bot + 16)), (cx - 70, s_bot), (cx - waist_half, 340)]
        _draw_aa_poly(dress_layer, (*sec_col, 185), cape_pts)

    surf.blit(dress_layer, (0, 0))

    # Dress Decorations
    for dec in fashion["decorations"]:
        spr = _draw_decoration_sprite(dec["kind"], hex_to_rgb(dec["color"]), dec["scale"], dec["rotation"])
        dx, dy = int(dec["x"]), int(dec["y"])
        if dec["id"] == selected_dec_id:
            pygame.draw.circle(surf, (197, 155, 95), (dx, dy), 20, 2)
        surf.blit(spr, (dx - spr.get_width() // 2, dy - spr.get_height() // 2))

    # 7. NECK, EARS & FACE
    _draw_aa_poly(surf, skin_shadow, [(cx - 13, 150), (cx - 15, 186), (cx, 194), (cx + 15, 186), (cx + 13, 150)])
    pygame.draw.ellipse(surf, skin_shadow, (cx - 39, 110, 10, 19))
    pygame.draw.ellipse(surf, skin_shadow, (cx + 29, 110, 10, 19))

    face_pts = (
        _bezier_pts((cx - 34, 112), (cx - 32, 74), (cx, 72), 10)
        + _bezier_pts((cx, 72), (cx + 32, 74), (cx + 34, 112), 10)
        + _bezier_pts((cx + 34, 112), (cx + 32, 146), (cx, 159), 10)
        + _bezier_pts((cx, 159), (cx - 32, 146), (cx - 34, 112), 10)
    )
    _draw_aa_poly(surf, skin, face_pts)

    # Foundation tint
    if makeup["foundationIntensity"] > 0.03:
        f_surf = pygame.Surface((64, 80), pygame.SRCALPHA)
        pygame.draw.ellipse(f_surf, (*hex_to_rgb(makeup["foundationShade"]), int(makeup["foundationIntensity"] * 75)), (0, 0, 64, 80))
        surf.blit(f_surf, (cx - 32, 78))

    # Blush
    if makeup["blushIntensity"] > 0.03:
        b_col = hex_to_rgb(makeup["blushColor"])
        b_surf = pygame.Surface((26, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(b_surf, (*b_col, int(makeup["blushIntensity"] * 130)), (0, 0, 26, 16))
        surf.blit(b_surf, (cx - 32, 121))
        surf.blit(b_surf, (cx + 6, 121))

    # Highlighter
    if makeup["highlighterIntensity"] > 0.03:
        h_alpha = int(makeup["highlighterIntensity"] * 145)
        h_surf = pygame.Surface((40, 40), pygame.SRCALPHA)
        pygame.draw.ellipse(h_surf, (255, 250, 242, h_alpha), (18, 8, 4, 18))
        surf.blit(h_surf, (cx - 20, 110))

    # Freckles
    if model["freckles"]:
        for fx in (-18, -14, -11, 11, 14, 18):
            pygame.draw.circle(surf, skin_deep, (cx + fx, 126), 1)

    # Nose
    pygame.draw.arc(surf, skin_deep, (cx - 3, 125, 6, 5), math.pi, 2 * math.pi, 1)

    # Eyeshadow
    if makeup["eyeshadowIntensity"] > 0.03:
        es1 = hex_to_rgb(makeup["eyeshadowColor"])
        es2 = hex_to_rgb(makeup["eyeshadowSecondary"])
        es_surf = pygame.Surface((24, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(es_surf, (*es1, int(makeup["eyeshadowIntensity"] * 165)), (0, 0, 24, 14))
        pygame.draw.ellipse(es_surf, (*es2, int(makeup["eyeshadowIntensity"] * 115)), (6, 4, 12, 7))
        surf.blit(es_surf, (cx - 27, 105))
        surf.blit(es_surf, (cx + 3, 105))

    # Eyes & Eyeliner & Mascara
    eye_col = hex_to_rgb(model["eyeColor"])
    h_scale = 1.2 if model["eyeShape"] == "doe" else (0.9 if model["eyeShape"] == "cat" else 1.0)
    for side, ex in enumerate((cx - 15, cx + 15)):
        ey = 114
        sclera = _bezier_pts((ex - 8, ey), (ex, ey - 7 * h_scale), (ex + 8, ey), 8) + _bezier_pts((ex + 8, ey), (ex, ey + 5 * h_scale), (ex - 8, ey), 8)
        _draw_aa_poly(surf, (255, 255, 255), sclera)
        pygame.draw.circle(surf, eye_col, (ex, ey), 4)
        pygame.draw.circle(surf, (25, 19, 28), (ex, ey), 2)
        pygame.draw.circle(surf, (255, 255, 255), (ex - 1, ey - 1), 1)

        if makeup["eyelinerStyle"] != "none" and makeup["eyelinerIntensity"] > 0.03:
            el_col = hex_to_rgb(makeup["eyelinerColor"])
            thick = 3 if makeup["eyelinerStyle"] == "graphic" else 2
            top_line = _bezier_pts((ex - 8, ey), (ex, ey - 7 * h_scale), (ex + 8, ey), 8)
            pygame.draw.lines(surf, el_col, False, top_line, thick)
            if makeup["eyelinerStyle"] in ("winged", "graphic"):
                wing = (ex - 13, ey - 4) if side == 0 else (ex + 13, ey - 4)
                anchor = (ex - 8, ey) if side == 0 else (ex + 8, ey)
                pygame.draw.line(surf, el_col, anchor, wing, 2)

        lash_w = 1 + int(makeup["mascaraIntensity"] * 2)
        top_lash = _bezier_pts((ex - 8, ey), (ex, ey - 7 * h_scale), (ex + 8, ey), 8)
        pygame.draw.lines(surf, (30, 22, 34), False, top_lash, lash_w)

    # Eyebrows
    brow_col = hex_to_rgb(makeup["eyebrowColor"])
    brow_off = -4.5 if model["browArch"] == "sculpted" else (-1 if model["browArch"] == "straight" else -2.8)
    bw = 2 if makeup["eyebrowIntensity"] > 0.4 else 1
    pygame.draw.lines(surf, brow_col, False, _bezier_pts((cx - 23, 105), (cx - 16, 105 + brow_off), (cx - 7, 104), 6), bw)
    pygame.draw.lines(surf, brow_col, False, _bezier_pts((cx + 7, 104), (cx + 16, 105 + brow_off), (cx + 23, 105), 6), bw)

    # Lips
    lw = 11.5 if model["lipShape"] == "plump" else 9.5
    luh = 4.2 if model["lipShape"] == "bow" else 3.2
    llh = 5.6 if model["lipShape"] == "plump" else 4.2
    lip_col = blend_rgb(adjust_rgb(skin_shadow, -8), hex_to_rgb(makeup["lipstickColor"]), makeup["lipstickIntensity"])
    lip_pts = [(cx - lw, 143), (cx - lw * 0.4, 143 - luh), (cx, 141.5), (cx + lw * 0.4, 143 - luh), (cx + lw, 143), (cx, 143 + llh)]
    _draw_aa_poly(surf, lip_col, lip_pts)
    if makeup["lipGloss"] > 0.1:
        pygame.draw.ellipse(surf, (255, 255, 255), (cx - 4, 144, 7, 2))

    # Face Art
    if makeup["faceArt"] != "none" and makeup["faceArtIntensity"] > 0.05:
        fa_col = hex_to_rgb(makeup["faceArtColor"])
        for dx, fy in [(-22, 121), (-18, 125), (22, 121), (18, 125)]:
            pygame.draw.circle(surf, fa_col, (cx + dx, fy), 2 if makeup["faceArt"] == "pearl_drops" else 1)

    # 8. FRONT HAIR
    crown_pts = (
        _bezier_pts((cx - 37, 112), (cx - 35, 68), (cx, 66), 8)
        + _bezier_pts((cx, 66), (cx + 35, 68), (cx + 37, 112), 8)
        + _bezier_pts((cx + 37, 112), (cx + 14, 82), (cx, 84), 6)
        + _bezier_pts((cx, 84), (cx - 14, 82), (cx - 37, 112), 6)
    )
    _draw_aa_poly(surf, hair_col, crown_pts)
    if hair["bangs"] == "curtain":
        _draw_aa_poly(surf, hair_col, [(cx, 74), (cx - 24, 102), (cx - 37, 134), (cx - 34, 92)])
        _draw_aa_poly(surf, hair_col, [(cx, 74), (cx + 24, 102), (cx + 37, 134), (cx + 34, 92)])
    elif hair["bangs"] == "wispy":
        _draw_aa_poly(surf, hair_col, [(cx - 30, 82), (cx - 18, 105), (cx, 94), (cx + 18, 105), (cx + 30, 82), (cx, 70)])
    elif hair["bangs"] == "side_swept":
        _draw_aa_poly(surf, hair_col, [(cx - 36, 98), (cx, 74), (cx + 36, 122), (cx + 10, 96)])

    # 9. JEWELLERY
    g_sz = jewel["gemSize"]
    g_sh = jewel["gemShape"]

    if jewel["crown"] == "tiara":
        _draw_aa_poly(surf, metal_col, [(cx - 26, 78), (cx - 20, 66), (cx - 10, 72), (cx, 56), (cx + 10, 72), (cx + 20, 66), (cx + 26, 78)])
        _draw_gem(surf, cx, 66, g_sh, gem_col, g_sz * 0.9)
    elif jewel["crown"] == "royal_crown":
        _draw_aa_poly(surf, metal_col, [(cx - 30, 79), (cx - 32, 60), (cx - 16, 68), (cx, 50), (cx + 16, 68), (cx + 32, 60), (cx + 30, 79)])
        _draw_gem(surf, cx, 62, g_sh, gem_col, g_sz)
    elif jewel["crown"] == "halo_diadem":
        arc = _bezier_pts((cx - 36, 86), (cx, 52), (cx + 36, 86), 12)
        pygame.draw.lines(surf, metal_col, False, arc, 3)
        for dx in (-20, 0, 20):
            _draw_gem(surf, cx + dx, 68 + abs(dx) // 3, g_sh, gem_col, g_sz * 0.7)

    if jewel["earrings"] != "none":
        for ex in (cx - 35, cx + 35):
            if jewel["earrings"] == "studs":
                _draw_gem(surf, ex, 126, g_sh, gem_col, g_sz * 0.7)
            elif jewel["earrings"] == "hoops":
                pygame.draw.circle(surf, metal_col, (ex, 132), 7, 2)
                _draw_gem(surf, ex, 139, g_sh, gem_col, g_sz * 0.5)
            elif jewel["earrings"] == "chandelier":
                pygame.draw.line(surf, metal_col, (ex, 126), (ex, 144), 2)
                _draw_gem(surf, ex, 131, g_sh, gem_col, g_sz * 0.55)
                _draw_gem(surf, ex, 146, g_sh, gem_col, g_sz * 0.8)
            else:
                pygame.draw.line(surf, metal_col, (ex, 126), (ex, 136), 2)
                _draw_gem(surf, ex, 138, g_sh, gem_col, g_sz * 0.8)

    if jewel["necklace"] != "none":
        if jewel["necklace"] == "choker":
            pygame.draw.lines(surf, metal_col, False, _bezier_pts((cx - 15, 181), (cx, 188), (cx + 15, 181), 8), 3)
            _draw_gem(surf, cx, 186, g_sh, gem_col, g_sz * 0.85)
        elif jewel["necklace"] == "layered":
            pygame.draw.lines(surf, metal_col, False, _bezier_pts((cx - 15, 178), (cx, 194), (cx + 15, 178), 8), 2)
            pygame.draw.lines(surf, metal_col, False, _bezier_pts((cx - 18, 180), (cx, 214), (cx + 18, 180), 8), 2)
            _draw_gem(surf, cx, 189, g_sh, gem_col, g_sz * 0.65)
            _draw_gem(surf, cx, 204, g_sh, gem_col, g_sz * 0.95)
        elif jewel["necklace"] == "collar":
            pygame.draw.lines(surf, metal_col, False, _bezier_pts((cx - 22, 182), (cx, 210), (cx + 22, 182), 10), 4)
            for dx in (-12, 0, 12):
                _draw_gem(surf, cx + dx, 198 - abs(dx) // 2, g_sh, gem_col, g_sz * 0.75)
        else:
            pygame.draw.lines(surf, metal_col, False, _bezier_pts((cx - 17, 178), (cx, 206), (cx + 17, 178), 8), 2)
            _draw_gem(surf, cx, 200, g_sh, gem_col, g_sz * 0.95)

    if jewel["bracelets"] != "none":
        for hx, hy in (l_hand, r_hand):
            bw = 4 if jewel["bracelets"] == "cuff" else 2
            pygame.draw.ellipse(surf, metal_col, (int(hx - 7), int(hy - 15), 14, 6), bw)

    if jewel["ring"] != "none":
        pygame.draw.circle(surf, metal_col, (int(r_hand[0]), int(r_hand[1] + 2)), 3, 1)
        _draw_gem(surf, r_hand[0], r_hand[1] + 1, g_sh, gem_col, g_sz * 0.55)

    if jewel["anklet"] != "none":
        pygame.draw.ellipse(surf, metal_col, (cx - 27, 643, 16, 6), 2)
        if jewel["anklet"] != "delicate_chain":
            _draw_gem(surf, cx - 19, 648, g_sh, gem_col, g_sz * 0.5)

    # 10. HAIR ACCESSORIES
    for acc in look["hairAccessories"]:
        spr = _draw_hair_acc_sprite(
            acc["kind"],
            hex_to_rgb(acc["color"]),
            hex_to_rgb(acc["secondaryColor"]),
            acc["scale"],
            acc["rotation"],
        )
        ax, ay = int(acc["x"]), int(acc["y"])
        if acc["id"] == selected_ha_id:
            pygame.draw.circle(surf, (197, 155, 95), (ax, ay), 22, 2)
        surf.blit(spr, (ax - spr.get_width() // 2, ay - spr.get_height() // 2))

    return surf


def blit_model_fitted(target_surf, rect, look, zoom_face=False, selected_dec_id=None, selected_ha_id=None):
    raw = render_model_surface(look, selected_dec_id, selected_ha_id)
    if zoom_face:
        crop = pygame.Rect(115, 44, 190, 205)
        cropped = raw.subsurface(crop).copy()
        src = cropped
        src_w, src_h = 190, 205
        offset_x, offset_y = 115, 44
    else:
        src = raw
        src_w, src_h = CANVAS_W, CANVAS_H
        offset_x, offset_y = 0, 0

    scale = min(rect.width / src_w, rect.height / src_h)
    dw = max(1, int(src_w * scale))
    dh = max(1, int(src_h * scale))
    scaled = pygame.transform.smoothscale(src, (dw, dh))
    dx = rect.x + (rect.width - dw) // 2
    dy = rect.y + (rect.height - dh) // 2
    target_surf.blit(scaled, (dx, dy))

    # Return coordinate mapper from screen -> SVG 420x760 coordinates
    return (dx, dy, scale, offset_x, offset_y)


def draw_gradient_rect(surface, rect, top_col, bottom_col):
    if rect.height <= 0 or rect.width <= 0:
        return
    grad = pygame.Surface((1, rect.height))
    for y in range(rect.height):
        t = y / max(1, rect.height - 1)
        grad.set_at((0, y), blend_rgb(top_col, bottom_col, t))
    scaled = pygame.transform.scale(grad, (rect.width, rect.height))
    surface.blit(scaled, rect.topleft)
