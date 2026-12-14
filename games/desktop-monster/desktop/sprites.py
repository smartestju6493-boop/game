"""
sprites.py - 절차적 픽셀 몬스터 생성기

genome = {"seed", "stage", "element", "secondary"} 하나로 32x32 픽셀 스프라이트를 만든다.
1) 체형(blob / 이족 / 사족 / 부유형)을 몸통·머리·다리 도형으로 깐다 (좌우 대칭)
2) 테두리에 대칭 노이즈를 줘서 매번 다른 실루엣을 만든다
3) 속성별 파츠를 붙인다: 화염 볏, 안테나, 귀와 꼬리, 꽃잎 왕관, 뿔과 후광, 가시와 박쥐날개
4) 이전 형태의 속성은 작은 흔적 파츠로 남는다 (진화 계보가 몸에 보이게)
5) 외곽선, 명암, 눈, 입을 칠한다

프레임: idle(불꽃 흔들림 2장), blink, walk(왼발/오른발).
그리드는 '역할' 문자열로 채우고, 렌더할 때 팔레트로 색을 입힌다.
"""
import colorsys
import random

S = 32  # 캔버스 크기 (논리 픽셀)

STAGE_BODY = {  # (몸 폭, 몸 높이)
    "baby": (10, 9),
    "child": (13, 13),
    "adult": (16, 17),
    "perfect": (18, 20),
    "ultimate": (21, 23),
}
PLAN_WEIGHTS = {
    "baby": {"blob": 8, "floater": 2},
    "child": {"blob": 3, "biped": 4, "quad": 2, "floater": 1},
    "adult": {"blob": 1, "biped": 5, "quad": 3, "floater": 2},
    "perfect": {"biped": 5, "quad": 3, "floater": 2},
    "ultimate": {"biped": 6, "quad": 2, "floater": 2},
}
WING_CHANCE = {"flame": 0.5, "machine": 0.4, "beast": 0.25, "bloom": 0.5, "sage": 0.7, "shadow": 0.75}


def _hsv(h, s, v, a=255):
    r, g, b = colorsys.hsv_to_rgb((h % 360) / 360.0, max(0, min(1, s)), max(0, min(1, v)))
    return (int(r * 255), int(g * 255), int(b * 255), a)


def make_palette(rng, element):
    if element == "flame":
        h, s, v = rng.uniform(-5, 28), rng.uniform(0.7, 0.9), rng.uniform(0.85, 1.0)
        acc = _hsv(rng.uniform(40, 55), 0.8, 1.0)
        glow = _hsv(50, 0.6, 1.0)
    elif element == "machine":
        h, s, v = rng.uniform(190, 230), rng.uniform(0.15, 0.45), rng.uniform(0.7, 0.88)
        acc = _hsv(rng.choice([0, 45, 200, 280]), 0.75, 0.95)
        glow = _hsv(rng.choice([180, 150, 320]), 0.8, 1.0)
    elif element == "beast":
        h = rng.choice([rng.uniform(18, 42), rng.uniform(85, 130), rng.uniform(200, 220)])
        s, v = rng.uniform(0.45, 0.75), rng.uniform(0.62, 0.86)
        acc = _hsv(rng.uniform(30, 50), 0.25, 0.97)
        glow = _hsv(h + 180, 0.6, 0.9)
    elif element == "bloom":
        h = rng.choice([rng.uniform(300, 350), rng.uniform(40, 60), rng.uniform(170, 200)])
        s, v = rng.uniform(0.3, 0.55), rng.uniform(0.92, 1.0)
        acc = _hsv(h + rng.choice([-40, 40, 180]), 0.55, 1.0)
        glow = _hsv(50, 0.75, 1.0)
    elif element == "sage":
        h = rng.choice([rng.uniform(245, 290), rng.uniform(35, 50), rng.uniform(160, 185)])
        s, v = rng.uniform(0.3, 0.6), rng.uniform(0.75, 0.95)
        acc = _hsv(rng.uniform(40, 52), 0.7, 1.0)
        glow = _hsv(rng.choice([170, 130, 300]), 0.7, 1.0)
    else:  # shadow
        h, s, v = rng.uniform(255, 310), rng.uniform(0.35, 0.6), rng.uniform(0.3, 0.48)
        acc = _hsv(h + rng.uniform(-20, 20), 0.6, 0.65)
        glow = _hsv(rng.choice([350, 120, 280]), 0.9, 1.0)

    return {
        "B": _hsv(h, s, v),
        "H": _hsv(h - 5, s * 0.65, min(1.0, v * 1.15 + 0.05)),
        "S": _hsv(h + 8, min(1.0, s * 1.15 + 0.05), v * 0.7),
        "L": _hsv(h + 10, s * 0.3, min(1.0, v * 1.05 + 0.12)),
        "O": _hsv(h + 10, min(1.0, s * 0.8 + 0.2), max(0.12, v * 0.28)),
        "A": acc,
        "A2": _hsv(110, 0.6, 0.75),
        "E": (255, 255, 255, 255),
        "P": (24, 22, 34, 255),
        "R": (255, 50, 70, 255),
        "M": (70, 24, 36, 255),
        "T": (250, 248, 238, 255),
        "F1": (255, 120, 30, 255),
        "F2": (255, 225, 70, 255),
        "G": glow,
        "X": _hsv(45, 0.18, 0.95) if element in ("sage", "beast", "bloom") else _hsv(h + 20, s, v * 0.42),
        "W": _hsv(h + 15, s * 0.8, v * 0.8, 230),
    }


class Grid:
    def __init__(self):
        self.c = [[None] * S for _ in range(S)]

    def get(self, x, y):
        if 0 <= x < S and 0 <= y < S:
            return self.c[y][x]
        return None

    def set(self, x, y, role, only_empty=False):
        x, y = int(x), int(y)
        if 0 <= x < S and 0 <= y < S:
            if only_empty and self.c[y][x] is not None:
                return
            self.c[y][x] = role

    def set_sym(self, x, y, role, only_empty=False):
        self.set(x, y, role, only_empty)
        self.set(S - 1 - int(x), y, role, only_empty)

    def ellipse(self, cx, cy, rx, ry, role, p=2.0, only_empty=False):
        for y in range(S):
            for x in range(S):
                dx = abs((x + 0.5) - cx) / max(rx, 0.5)
                dy = abs((y + 0.5) - cy) / max(ry, 0.5)
                if dx ** p + dy ** p <= 1.0:
                    self.set(x, y, role, only_empty)

    def rect(self, x0, y0, x1, y1, role, only_empty=False):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.set(x, y, role, only_empty)

    def polygon(self, pts, role, only_empty=False):
        n = len(pts)
        for y in range(S):
            for x in range(S):
                px, py = x + 0.5, y + 0.5
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-9) + xi:
                        inside = not inside
                    j = i
                if inside:
                    self.set(x, y, role, only_empty)

    def filled(self, x, y):
        return self.get(x, y) is not None


BODY = {"B", "H", "S", "L", "A"}
CX = S / 2.0  # 대칭축


def _choose(rng, weights):
    keys = list(weights)
    return rng.choices(keys, weights=[weights[k] for k in keys])[0]


def design(genome):
    """genome에서 변하지 않는 설계값을 뽑는다 (프레임마다 동일)."""
    rng = random.Random(genome["seed"])
    stage, el = genome["stage"], genome["element"]
    bw, bh = STAGE_BODY[stage]
    bw += rng.choice([-1, 0, 0, 1])
    bh += rng.choice([-1, 0, 0, 1])
    d = {
        "stage": stage, "el": el, "sec": genome.get("secondary"),
        "bw": bw, "bh": bh,
        "plan": _choose(rng, PLAN_WEIGHTS[stage]),
        "p": rng.uniform(3.0, 4.5) if el == "machine" else rng.uniform(1.8, 2.6),
        "noise_seed": rng.randrange(1 << 30),
        "noise": 0.32 if el == "shadow" else rng.uniform(0.08, 0.2),
        "pattern": rng.choice(["none", "none", "stripes", "spots", "belly"]) if stage != "baby" else "belly",
        "eye": rng.choice(["dot", "big", "big", "angry"]) if stage != "baby" else rng.choice(["dot", "big"]),
        "visor": el == "machine" and rng.random() < 0.4 and stage != "baby",
        "mouth": rng.choice(["line", "smile", "fang", "none"]),
        "wings": stage in ("perfect", "ultimate") and rng.random() < WING_CHANCE[el],
        "wing_span": rng.uniform(0.9, 1.3),
        "feat_seed": rng.randrange(1 << 30),
        "palette": make_palette(rng, el),
        "head_w": rng.uniform(0.40, 0.52),
        "head_h": rng.uniform(0.25, 0.32),
        "tail_side": rng.choice([-1, 1]),
    }
    if d["stage"] == "baby":
        d["mouth"] = rng.choice(["none", "line", "smile"])
    return d


def build(genome, blink=False, step=0, flick=0):
    d = design(genome)
    g = Grid()
    bw, bh, plan = d["bw"], d["bh"], d["plan"]
    ground = S - 2  # 맨 아래 줄은 외곽선 자리
    frng = random.Random(d["feat_seed"])
    stage, el = d["stage"], d["el"]

    # ---------------- 체형 ----------------
    parts = {}
    if plan == "blob":
        cy = ground + 1 - bh / 2.0
        parts["head"] = (CX, cy - bh * 0.05, bw / 2.0, bh / 2.0)
        parts["torso"] = (CX, cy, bw / 2.0, bh / 2.0)
        g.ellipse(CX, cy, bw / 2.0, bh / 2.0, "B", d["p"])
        legs = [(CX - bw * 0.22, 2), (CX + bw * 0.22, 2)] if stage != "baby" else []
        leg_h = 1
        leg_top = ground
    elif plan == "floater":
        cy = ground + 1 - bh * 0.62
        rx, ry = bw * 0.46, bh * 0.36
        parts["head"] = (CX, cy - ry * 0.1, rx, ry)
        parts["torso"] = (CX, cy, rx, ry)
        g.ellipse(CX, cy, rx, ry, "B", d["p"])
        # 아래로 가늘어지는 꼬리 자락 (공중에 떠 있는 느낌)
        n_tail = frng.choice([1, 2, 3])
        for k in range(n_tail):
            off = 0 if n_tail % 2 == 1 and k == 0 else (k + 1) // 2 * rx * 0.45 * (1 if k % 2 else -1)
            top = cy + ry * 0.6
            length = ground - top - 1
            for i in range(int(length)):
                w = max(0.6, rx * 0.35 * (1 - i / max(1, length)))
                sway = (1 if (i // 2 + flick) % 2 else 0) if i > length * 0.5 else 0
                for x in range(S):
                    if abs(x + 0.5 - (CX + off + sway)) <= w:
                        g.set(x, int(top + i), "B")
        legs, leg_h, leg_top = [], 0, ground
    else:
        quad = plan == "quad"
        leg_h = max(2, round(bh * (0.18 if quad else 0.24)))
        if quad:
            trx, tr_y = bw * 0.5, bh * 0.24
        else:
            trx, tr_y = bw * frng.uniform(0.3, 0.38), bh * 0.22
        t_cy = ground + 1 - leg_h - tr_y
        parts["torso"] = (CX, t_cy, trx, tr_y)
        hrx, hry = bw * d["head_w"], bh * d["head_h"]
        if quad:
            hrx *= 0.85
        h_cy = t_cy - tr_y - hry * 0.45
        parts["head"] = (CX, h_cy, hrx, hry)
        # 팔
        if not quad and stage != "baby":
            ax = trx * 0.95
            for sgn in (-1, 1):
                g.ellipse(CX + sgn * ax, t_cy - tr_y * 0.1, max(1.0, bw * 0.09), tr_y * 0.75, "B", 2.0)
        g.ellipse(CX, t_cy, trx, tr_y, "B", d["p"])
        g.ellipse(CX, h_cy, hrx, hry, "B", d["p"])
        leg_w = max(2, round(bw * (0.13 if quad else 0.16)))
        if quad:
            legs = [(CX - trx * 0.72, leg_w), (CX - trx * 0.25, leg_w), (CX + trx * 0.25, leg_w), (CX + trx * 0.72, leg_w)]
        else:
            legs = [(CX - trx * 0.5, leg_w), (CX + trx * 0.5, leg_w)]
        leg_top = int(t_cy + tr_y * 0.5)

    if "head" not in parts:
        parts["head"] = parts["torso"]

    # ---------------- 날개 (몸 뒤) ----------------
    if d["wings"]:
        tcx, tcy, trx, tr_y = parts["torso"]
        span = min(12.0, bw * 0.55 * d["wing_span"])
        sx, sy = trx * 0.6, tcy - tr_y * 0.6
        role = "W"
        for sgn in (-1, 1):
            flap = (1.5 if flick else 0)
            pts = [
                (CX + sgn * sx, sy),
                (CX + sgn * (sx + span), sy - span * 0.85 - flap),
                (CX + sgn * (sx + span * 1.15), sy - span * 0.2 - flap),
                (CX + sgn * (sx + span * 0.55), sy + span * 0.35),
                (CX + sgn * sx, sy + tr_y * 0.8),
            ]
            g.polygon(pts, role)
            # 날개뼈
            for i in range(int(span)):
                t = i / max(1.0, span)
                g.set(CX + sgn * (sx + span * t) - (1 if sgn > 0 else 0),
                      sy - span * 0.85 * t - flap * t, "X")

    # ---------------- 꼬리 (야수, 비대칭) ----------------
    if el == "beast" and plan != "floater":
        tcx, tcy, trx, tr_y = parts["torso"]
        side = d["tail_side"]
        x, y = CX + side * (trx + 0.5), tcy + tr_y * 0.3
        length = 3 + {"baby": 0, "child": 1, "adult": 2, "perfect": 3, "ultimate": 4}[stage]
        for i in range(length):
            g.set(x, y, "B", only_empty=True)
            g.set(x, y - 1, "B", only_empty=True)
            x += side
            if i % 2 == 1 or i > length * 0.6:
                y -= 1
        g.set(x, y, "A", only_empty=True)
        g.set(x, y - 1, "A", only_empty=True)

    # ---------------- 다리 ----------------
    for idx, (lx, lw) in enumerate(legs):
        lifted = (step == 1 and lx < CX) or (step == 2 and lx > CX)
        bottom = ground - (1 if lifted else 0)
        x0 = round(lx - lw / 2.0)
        for y in range(leg_top, bottom + 1):
            for x in range(x0, x0 + lw):
                g.set(x, y, "B")
        if el == "beast" or (el == "shadow" and stage not in ("baby",)):
            g.set(x0, bottom, "T")
            g.set(x0 + lw - 1, bottom, "T")

    # ---------------- 대칭 노이즈 ----------------
    nrng = random.Random(d["noise_seed"])
    flips = []
    for y in range(S):
        for x in range(S // 2):
            cur = g.filled(x, y)
            nb = sum(g.filled(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            edge = (cur and nb < 4) or (not cur and nb >= 2)
            r = nrng.random()
            if edge and y < ground - 1 and r < d["noise"]:
                flips.append((x, y, not cur))
    for x, y, on in flips:
        if on:
            g.set_sym(x, y, "B", only_empty=True)
        elif g.get(x, y) == "B":
            g.set_sym(x, y, None)
            g.set(x, y, None)
            g.set(S - 1 - x, y, None)

    # ---------------- 무늬 ----------------
    tcx, tcy, trx, tr_y = parts["torso"]
    if d["pattern"] == "belly" or plan in ("biped", "quad"):
        g_tmp = []
        for y in range(S):
            for x in range(S):
                dx = abs(x + 0.5 - CX) / max(1.0, trx * 0.55)
                dy = abs(y + 0.5 - (tcy + tr_y * 0.15)) / max(1.0, tr_y * 0.7)
                if dx * dx + dy * dy <= 1 and g.get(x, y) == "B":
                    g_tmp.append((x, y))
        for x, y in g_tmp:
            g.set(x, y, "L")
    if d["pattern"] == "stripes":
        for y in range(S):
            if y % 3 == 0:
                for x in range(S):
                    if g.get(x, y) == "B" and abs(x + 0.5 - CX) > trx * 0.4:
                        g.set(x, y, "A")
    elif d["pattern"] == "spots":
        prng = random.Random(d["feat_seed"] + 7)
        for _ in range(4 + bw // 3):
            x, y = prng.randrange(S // 2), prng.randrange(S)
            if g.get(x, y) == "B":
                g.set_sym(x, y, "A")

    # ---------------- 속성 파츠 ----------------
    hcx, hcy, hrx, hry = parts["head"]
    _features(g, el, d, frng, parts, flick, major=True)
    sec = d["sec"]
    if sec and sec != el and stage in ("adult", "perfect", "ultimate"):
        _features(g, sec, d, random.Random(d["feat_seed"] + 99), parts, flick, major=False)

    # ---------------- 명암 ----------------
    for y in range(S):
        for x in range(S):
            r = g.get(x, y)
            if r == "B":
                if not g.filled(x, y - 1) or not g.filled(x - 1, y):
                    g.c[y][x] = "H"
                elif not g.filled(x, y + 1) or not g.filled(x + 1, y) or not g.filled(x + 1, y + 1):
                    g.c[y][x] = "S"

    # ---------------- 눈 / 입 ----------------
    big = stage != "baby"
    eye_dx = max(1.5, hrx * (0.42 if plan != "blob" else 0.38))
    ey = int(hcy - hry * 0.15) if plan != "blob" else int(hcy - hry * 0.25)
    pupil = "R" if el == "shadow" else "P"
    if d["visor"]:
        for x in range(int(CX - eye_dx - 1.5), int(CX + eye_dx + 1.5)):
            if g.filled(x, ey):
                g.set(x, ey, "G" if not blink else "S")
                g.set(x, ey - 1, "O")
                g.set(x, ey + 1, "O")
    else:
        for sgn in (-1, 1):
            ex = int(CX + sgn * eye_dx - (1 if sgn > 0 and big else 0) - (0.5 if not big else 0))
            ex = int(CX + sgn * eye_dx) if not big else ex
            if blink:
                w = 2 if big else 1
                for i in range(w):
                    g.set(ex + i, ey + (1 if big else 0), "O")
                continue
            if not big or d["eye"] == "dot":
                g.set(ex, ey, pupil)
                if big:
                    g.set(ex, ey + 1, pupil)
            else:
                g.set(ex, ey, pupil)
                g.set(ex + 1, ey, pupil)
                g.set(ex, ey + 1, pupil)
                g.set(ex + 1, ey + 1, pupil)
                inner = ex + 1 if sgn < 0 else ex
                outer = ex if sgn < 0 else ex + 1
                if d["eye"] == "angry":
                    g.set(inner, ey - 1, "O")
                    g.set(outer, ey - 1, g.get(outer, ey - 1) or "B")
                g.set(outer, ey, "E")
    my = ey + (3 if big else 2)
    if d["mouth"] != "none" and g.filled(15, my) and g.filled(16, my):
        if d["mouth"] == "smile":
            g.set(14, my - 1, "M"); g.set(17, my - 1, "M")
            g.set(15, my, "M"); g.set(16, my, "M")
        else:
            g.set(15, my, "M"); g.set(16, my, "M")
            if d["mouth"] == "fang" or el in ("beast", "shadow"):
                g.set(14, my, "M"); g.set(17, my, "M")
                g.set(14, my + 1, "T"); g.set(17, my + 1, "T")

    # ---------------- 외곽선 ----------------
    out = []
    for y in range(S):
        for x in range(S):
            if g.c[y][x] is None:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nb = g.get(x + dx, y + dy)
                    if nb is not None and nb != "O":
                        out.append((x, y))
                        break
    for x, y in out:
        g.c[y][x] = "O"
    return g, d


def _features(g, el, d, rng, parts, flick, major):
    stage = d["stage"]
    hcx, hcy, hrx, hry = parts["head"]
    tcx, tcy, trx, tr_y = parts["torso"]
    top = hcy - hry
    scale = {"baby": 0.6, "child": 0.8, "adult": 1.0, "perfect": 1.2, "ultimate": 1.4}[stage]
    if not major:
        scale *= 0.6

    def top_y_at(x):
        for y in range(S):
            if g.filled(x, y):
                return y
        return int(top)

    if el == "flame":
        half = max(1, int(hrx * (0.6 if major else 0.35)))
        for i in range(-half, half):
            x = int(CX + i)
            base = top_y_at(x)
            center = 1 - abs(i + 0.5) / (half + 0.5)
            hgt = int((1.5 + 4.5 * center) * scale + rng.random() * 1.5)
            hgt += (1 if (i + flick) % 2 == 0 else -1) if hgt > 2 else 0
            for k in range(1, max(1, hgt) + 1):
                g.set(x, base - k, "F2" if k > hgt * 0.55 else "F1")
        if major and stage in ("perfect", "ultimate"):
            for sgn in (-1, 1):  # 어깨 불꽃
                x = int(CX + sgn * trx * 0.85)
                b = int(tcy - tr_y)
                for k in range(1, 3 + flick):
                    g.set(x, b - k, "F2" if k > 1 else "F1")

    elif el == "machine":
        n = 1 if (not major or stage in ("baby", "child")) else 2
        for j in range(n):
            off = 0 if n == 1 else (hrx * 0.5) * (1 if j else -1)
            x = int(CX + off - (0 if off > 0 else 1)) if n == 2 else int(CX - 1)
            base = top_y_at(x)
            length = int(2 + 3 * scale)
            lean = 0 if n == 1 else (1 if off > 0 else -1)
            for k in range(1, length + 1):
                xx = x + (lean if k > length // 2 else 0)
                g.set(xx, base - k, "X")
            tip_x = x + (lean if length > 1 else 0)
            g.set(tip_x, base - length - 1, "G")
            if n == 1 and major:
                g.set(tip_x + 1, base - length - 1, "G")
        if major and stage != "baby":
            for dy in (0, 1):
                for dx in (-1, 0):
                    g.set(int(CX) + dx, int(tcy) + dy, "G")

    elif el == "beast":
        ex = hrx * (0.62 if major else 0.5)
        hgt = int(2 + 2.5 * scale)
        for sgn in (-1, 1):
            cx_ = CX + sgn * ex
            base = top_y_at(int(cx_))
            for k in range(hgt):
                w = max(0.5, (hgt - k) * 0.45)
                for x in range(S):
                    if abs(x + 0.5 - cx_) <= w:
                        g.set(x, base - k + 1, "A" if (abs(x + 0.5 - cx_) < w - 1 and k < hgt - 1) else "B")

    elif el == "bloom":
        n = 5 if (major and stage in ("perfect", "ultimate")) else 3 if major else 1
        spread = hrx * 0.75
        for i in range(n):
            t = 0.5 if n == 1 else i / (n - 1)
            x = CX + (t - 0.5) * 2 * spread if n > 1 else CX + hrx * 0.6
            base = top_y_at(int(x))
            r = max(1.0, 1.2 * scale)
            cy_ = base - r * 0.6 - (1 if i == n // 2 and n > 1 else 0)
            g.ellipse(x, cy_, r + 0.3, r, "A")
            g.set(int(x), int(cy_), "F2")
        if major and stage not in ("baby",):
            for sgn in (-1, 1):  # 잎사귀
                lx = CX + sgn * (trx + 1)
                g.ellipse(lx, tcy - tr_y * 0.2, 1.4 * scale + 0.4, 0.9, "A2", only_empty=True)

    elif el == "sage":
        if major and stage in ("perfect", "ultimate"):  # 후광
            hy = top - 3 * scale
            for x in range(S):
                dx = (x + 0.5 - CX) / (hrx * 0.8)
                if 0.55 <= abs(dx) <= 1.0:
                    g.set(x, int(hy), "F2")
                elif abs(dx) < 0.55:
                    g.set(x, int(hy - 1), "F2")
        hgt = int(1 + 3 * scale)
        for sgn in (-1, 1):  # 휘어진 뿔
            x = CX + sgn * hrx * 0.55
            base = top_y_at(int(x)) + 1
            for k in range(hgt):
                g.set(x + sgn * (k // 2), base - k - 1, "X")
                if k < hgt // 2:
                    g.set(x + sgn * (k // 2) - sgn, base - k - 1, "X")
        g.set(15, int(hcy - hry * 0.6), "G")
        g.set(16, int(hcy - hry * 0.6), "G")

    elif el == "shadow":
        n = 3 if major else 2
        for i in range(n):  # 머리/등의 가시
            t = 0.5 if n == 1 else i / (n - 1)
            x = CX + (t - 0.5) * hrx * 1.2
            base = top_y_at(int(x))
            hgt = int(2 + 2 * scale) - (1 if i in (0, n - 1) else 0)
            for k in range(hgt):
                g.set(x, base - k - 1, "X")
                if k == 0:
                    g.set(x - 1, base - 1, "X")
        if major and stage != "baby":
            for sgn in (-1, 1):  # 어깨 가시
                x = CX + sgn * (trx + 0.5)
                y = tcy - tr_y
                for k in range(int(1 + 2 * scale)):
                    g.set(x + sgn * k, y - k, "X")


# ---------------------------------------------------------------------------
# 알
# ---------------------------------------------------------------------------
def build_egg(element, seed, progress=0.0, wobble=0):
    rng = random.Random(seed)
    pal = make_palette(rng, element)
    pal["B"] = (250, 244, 226, 255)
    pal["H"] = (255, 255, 250, 255)
    pal["S"] = (214, 204, 184, 255)
    pal["O"] = (70, 60, 60, 255)
    g = Grid()
    ground = S - 2
    rx, ry = 6.0, 7.5
    cy = ground + 1 - ry
    for y in range(S):
        for x in range(S):
            dy = (y + 0.5 - cy) / ry
            rxx = rx * (0.82 if dy < 0 else 1.0) * (1 - 0.15 * max(0, -dy))
            dx = (x + 0.5 - CX - wobble * (1 if y < cy else 0)) / rxx
            if dx * dx + dy * dy <= 1:
                g.set(x, y, "B")
    style = rng.choice(["zigzag", "spots", "band"])
    if style == "zigzag":
        for x in range(S):
            y = int(cy + (1 if (x // 2) % 2 else -1))
            if g.filled(x, y):
                g.set(x, y, "A")
                g.set(x, y + 1, "A")
    elif style == "band":
        for x in range(S):
            for y in (int(cy) - 1, int(cy)):
                if g.filled(x, y):
                    g.set(x, y, "A")
    else:
        for _ in range(7):
            x, y = rng.randrange(S), rng.randrange(S)
            if g.get(x, y) == "B" and g.get(x + 1, y) == "B" and g.get(x, y + 1) == "B":
                g.set(x, y, "A"); g.set(x + 1, y, "A"); g.set(x, y + 1, "A"); g.set(x + 1, y + 1, "A")
    for y in range(S):
        for x in range(S):
            if g.get(x, y) == "B":
                if not g.filled(x - 1, y) or not g.filled(x, y - 1):
                    g.c[y][x] = "H"
                elif not g.filled(x + 1, y) or not g.filled(x, y + 1):
                    g.c[y][x] = "S"
    # 부화가 가까워지면 금이 간다
    if progress > 0.45:
        x, y = int(CX) - 2, int(cy) - 3
        for k in range(int(3 + progress * 6)):
            g.set(x, y, "O")
            x += 1
            y += 1 if k % 2 == 0 else -1
    out = []
    for y in range(S):
        for x in range(S):
            if g.c[y][x] is None and any(
                    g.get(x + dx, y + dy) not in (None, "O") for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.append((x, y))
    for x, y in out:
        g.c[y][x] = "O"
    return g, pal


# ---------------------------------------------------------------------------
# 먹이 아이콘 (10x10)
# ---------------------------------------------------------------------------
FOOD_ICONS = {
    "image": [
        "OOOOOOOOOO",
        "OkkkkkkyyO",
        "OkkkkkkyyO",
        "OkkkkkkkkO",
        "OkkkgkkkkO",
        "OkkgggkkkO",
        "OkgggggkgO",
        "OggggggggO",
        "OggggggggO",
        "OOOOOOOOOO",
    ],
    "video": [
        "OOOOOOOOOO",
        "OrrrrrrrrO",
        "OrrwrrrrrO",
        "OrrwwrrrrO",
        "OrrwwwrrrO",
        "OrrwwwwrrO",
        "OrrwwwrrrO",
        "OrrwwrrrrO",
        "OrrwrrrrrO",
        "OOOOOOOOOO",
    ],
    "audio": [
        "....OOOOOO",
        "....OppppO",
        "....OOOOpO",
        "....O..OpO",
        "....O..OpO",
        "....O..OpO",
        ".OOOO.OOpO",
        "OpppOOpppO",
        "OpppOOpppO",
        ".OOOO.OOOO",
    ],
    "code": [
        "OOOOOOOOOO",
        "OddddddddO",
        "OddcddcddO",
        "OdcddddcdO",
        "OcddddddcO",
        "OdcddddcdO",
        "OddcddcddO",
        "OddddddddO",
        "OddddddddO",
        "OOOOOOOOOO",
    ],
    "doc": [
        ".OOOOOO...",
        ".OwwwwOO..",
        ".OwwwwOwO.",
        ".OwwwwOOO.",
        ".OwllllwO.",
        ".OwwwwwwO.",
        ".OwllllwO.",
        ".OwwwwwwO.",
        ".OwlllwwO.",
        ".OOOOOOOO.",
    ],
    "junk": [
        "..........",
        ".OOOOOOOO.",
        "ObbbttbbbO",
        "ObbbttbbbO",
        "OOOOOOOOOO",
        "ObbbbbbbbO",
        "ObbbBBbbbO",
        "ObbbbbbbbO",
        "ObbbbbbbbO",
        "OOOOOOOOOO",
    ],
    "other": [
        "..OOOOOO..",
        ".OqqqqqqO.",
        "OqqOOOOqqO",
        "OqqqqqOqqO",
        "OqqqqOqqqO",
        "OqqqOqqqqO",
        "OqqqqqqqqO",
        "OqqqOqqqqO",
        ".OqqqqqqO.",
        "..OOOOOO..",
    ],
}
FOOD_COLORS = {
    "O": (40, 34, 50, 255), "k": (140, 200, 255, 255), "y": (255, 220, 70, 255), "g": (90, 190, 90, 255),
    "r": (230, 70, 70, 255), "w": (255, 255, 255, 255), "p": (170, 110, 240, 255), "d": (45, 50, 62, 255),
    "c": (110, 240, 150, 255), "l": (170, 175, 190, 255), "b": (200, 150, 90, 255), "t": (240, 220, 160, 255),
    "B": (120, 80, 40, 255), "q": (200, 200, 210, 255),
}


# ---------------------------------------------------------------------------
# Qt 렌더링
# ---------------------------------------------------------------------------
def grid_to_image(grid, palette):
    from PySide6.QtGui import QImage, QColor
    img = QImage(S, S, QImage.Format.Format_ARGB32)
    img.fill(0)
    for y in range(S):
        for x in range(S):
            r = grid.c[y][x]
            if r is not None:
                img.setPixelColor(x, y, QColor(*palette.get(r, (255, 0, 255, 255))))
    return img


def food_image(category):
    from PySide6.QtGui import QImage, QColor
    rows = FOOD_ICONS.get(category, FOOD_ICONS["other"])
    img = QImage(10, 10, QImage.Format.Format_ARGB32)
    img.fill(0)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row[:10]):
            if ch in FOOD_COLORS:
                img.setPixelColor(x, y, QColor(*FOOD_COLORS[ch]))
    return img


def silhouette(img, rgba=(255, 255, 255, 255)):
    from PySide6.QtGui import QColor
    out = img.copy()
    c = QColor(*rgba)
    for y in range(out.height()):
        for x in range(out.width()):
            if out.pixelColor(x, y).alpha() > 0:
                out.setPixelColor(x, y, c)
    return out


def sprite_set(genome):
    """genome -> {"idle": [img, img], "blink": img, "walk": [img, img], "palette": ...}"""
    _, d = build(genome)
    pal = d["palette"]
    mk = lambda **kw: grid_to_image(build(genome, **kw)[0], pal)
    return {
        "idle": [mk(flick=0), mk(flick=1)],
        "blink": mk(blink=True),
        "walk": [mk(step=1, flick=0), mk(step=2, flick=1)],
        "palette": pal,
        "plan": d["plan"],
    }


def still_image(genome):
    grid, d = build(genome)
    return grid_to_image(grid, d["palette"])


def egg_set(element, seed, progress):
    imgs = []
    for wob in (0, -1, 1):
        g, pal = build_egg(element, seed, progress, wob)
        imgs.append(grid_to_image(g, pal))
    return {"idle": [imgs[0], imgs[0]], "blink": imgs[0], "walk": [imgs[1], imgs[2]], "palette": pal}
