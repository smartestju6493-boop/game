"""
pet_window.py - 바탕화면을 돌아다니는 몬스터 창

- 투명 배경, 테두리 없음, 항상 위, 작업표시줄에 안 뜨는 창 하나가 몬스터다.
  (투명한 부분은 클릭이 그대로 뒤로 통과한다)
- 작업표시줄 위를 걷고, 휴지통에 파일이 들어오면 하늘에서 먹이가 떨어지고, 달려가서 먹는다.
- 클릭: 쓰다듬기 / 드래그: 집어 들기, 놓으면 떨어짐(던지기 가능) / 더블클릭: 상태 카드 / 우클릭: 메뉴
"""
import math
import os
import queue
import random
import time

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import (QAction, QColor, QCursor, QFont, QFontMetrics, QIcon, QPainter, QPainterPath,
                           QPen, QPixmap, QPolygonF, QGuiApplication, QRadialGradient)
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon, QWidget

import sprites
from creature import ELEMENT_INFO, ELEMENTS
from sensors import CATEGORY_LABEL

SCALE = 3
SPR = sprites.S * SCALE  # 96px
WIN_W, WIN_H = 240, 200
FONT_FAMILY = "Malgun Gothic"

SPEED = {"egg": 0, "baby": 26, "child": 36, "adult": 46, "perfect": 54, "ultimate": 60}

LINES = {
    "hungry": ["배고파… 버릴 파일 없어?", "휴지통 냄새가 안 나…", "꼬르륵…"],
    "hot": ["컴퓨터가 뜨끈뜨끈해!", "열기가 몰려온다…!", "으아, 뜨거워! 힘이 난다!"],
    "ram": ["머리가 무거워…", "메모리가 꽉 찼어…"],
    "near": ["몸이 근질근질해…", "뭔가… 변할 것 같아"],
    "idle": ["♪", "오늘은 뭐 지울 거야?", "…", "여기 좋다", "심심해"],
    "flame": ["불 좀 지펴줘", "CPU 더 써도 돼!"],
    "machine": ["삐-빅.", "코드 냄새가 좋아"],
    "beast": ["크르릉…", "영상 하나 지워봐"],
    "bloom": ["사진 지우면 꽃이 펴", "향기로운 픽셀…"],
    "sage": ["문서는 맛있어", "지식이 쌓인다…"],
    "shadow": ["쓰레기… 더 줘…", "킥킥…"],
}


def fmt_size(b):
    for unit in ("B", "KB", "MB", "GB"):
        if b < 1024 or unit == "GB":
            return f"{b:.0f}{unit}" if unit in ("B", "KB") else f"{b:.1f}{unit}"
        b /= 1024.0


def elide(text, n=16):
    return text if len(text) <= n else text[: n - 1] + "…"


def log(msg):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "monster_log.txt")
    try:
        if os.path.exists(path) and os.path.getsize(path) > 200_000:
            os.replace(path, path + ".old")
        with open(path, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except OSError:
        pass


def to_pix(img, scale=SCALE):
    return QPixmap.fromImage(img.scaled(img.width() * scale, img.height() * scale,
                                        Qt.AspectRatioMode.IgnoreAspectRatio,
                                        Qt.TransformationMode.FastTransformation))


def top_row(img):
    for y in range(img.height()):
        for x in range(img.width()):
            if img.pixelColor(x, y).alpha() > 0:
                return y
    return img.height()


class Frames:
    def __init__(self, sset):
        self.idle = [to_pix(i) for i in sset["idle"]]
        self.blink = to_pix(sset["blink"])
        self.walk = [to_pix(i) for i in sset["walk"]]
        self.white = to_pix(sprites.silhouette(sset["idle"][0]))
        self.small = sset["idle"][0]
        self.top = top_row(sset["idle"][0]) * SCALE
        self.plan = sset.get("plan", "egg")


class Particle:
    __slots__ = ("kind", "x", "y", "vx", "vy", "life", "max_life", "color", "text")

    def __init__(self, kind, x, y, vx=0.0, vy=0.0, life=1.0, color=None, text=""):
        self.kind, self.x, self.y, self.vx, self.vy = kind, x, y, vx, vy
        self.life = self.max_life = life
        self.color = color or QColor(255, 255, 255)
        self.text = text


# ---------------------------------------------------------------------------
class FoodDrop(QWidget):
    SIZE = 30

    def __init__(self, category, items, x, y):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint |
                         Qt.WindowType.Tool | Qt.WindowType.NoDropShadowWindowHint |
                         Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.category, self.items = category, items
        self.pix = to_pix(sprites.food_image(category), 3)
        self.resize(self.SIZE, self.SIZE)
        self.fx, self.fy = float(x), float(y)
        self.vy = 0.0
        self.landed = False
        self.spin = random.uniform(-1, 1)
        self.age = 0.0
        self.move(int(self.fx - self.SIZE / 2), int(self.fy))

    @property
    def cx(self):
        return self.fx

    def step(self, dt, floor_y):
        self.age += dt
        if not self.landed:
            self.vy += 1600 * dt
            self.fy += self.vy * dt
            if self.fy >= floor_y - self.SIZE:
                self.fy = floor_y - self.SIZE
                if self.vy > 300:
                    self.vy = -self.vy * 0.25
                else:
                    self.landed, self.vy = True, 0.0
        self.move(int(self.fx - self.SIZE / 2), int(self.fy))
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        bob = 0 if not self.landed else int(math.sin(self.age * 5) * 1.5)
        p.drawPixmap(0, bob, self.pix)


# ---------------------------------------------------------------------------
class StatusCard(QWidget):
    W, H = 400, 520

    def __init__(self, creature, frames):
        super().__init__(None, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.c = creature
        self.pix = frames.idle[0]
        self.lineage = []
        for h in creature.history[-5:]:
            g = {"seed": h["seed"], "stage": h["stage"], "element": h["element"], "secondary": h.get("secondary")}
            try:
                self.lineage.append((to_pix(sprites.still_image(g), 2), h["name"]))
            except Exception:
                pass
        self.lineage.append((to_pix(frames.small, 2), creature.name))
        self.resize(self.W, self.H)

    def paintEvent(self, _e):
        c = self.c
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        el_color = QColor(ELEMENT_INFO[c.element]["color"]) if c.stage > 0 else QColor("#cccccc")
        p.setPen(QPen(el_color, 2))
        p.setBrush(QColor(20, 20, 30, 242))
        p.drawRoundedRect(QRectF(1, 1, self.W - 2, self.H - 2), 14, 14)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        p.drawPixmap(12, 10, self.pix)
        white, dim = QColor(240, 240, 248), QColor(160, 160, 178)
        p.setPen(white)
        p.setFont(QFont(FONT_FAMILY, 15, QFont.Weight.Bold))
        p.drawText(120, 40, c.name)
        p.setFont(QFont(FONT_FAMILY, 9))
        p.setPen(dim)
        if c.stage == 0:
            sub = "알 · 무엇이 태어날지는 먹이에 달렸다"
        else:
            sub = f"{c.stage_ko} · {ELEMENT_INFO[c.element]['ko']} 속성 · {c.attribute}"
        p.drawText(120, 62, sub)
        age = time.time() - c.born_at
        p.drawText(120, 80, f"태어난 지 {int(age // 86400)}일 {int(age % 86400 // 3600)}시간")

        y = 132
        need = c.exp_needed()
        label = "최종 단계" if need is None else f"다음 진화까지  {int(c.exp)} / {need} EXP"
        y = self._bar(p, y, label, c.progress(), QColor("#ffd34d"))
        y = self._bar(p, y, f"포만감  {int(c.fullness)}", c.fullness / 100, QColor("#7bd88f"))
        y = self._bar(p, y, f"기분  {int(c.mood)}", c.mood / 100, QColor("#ff8fb1"))

        y += 6
        p.setPen(white)
        p.setFont(QFont(FONT_FAMILY, 10, QFont.Weight.Bold))
        p.drawText(16, y, "다음 진화 성향")
        y += 8
        weights = c.affinity_now()
        for e in sorted(ELEMENTS, key=lambda k: -weights[k]):
            info = ELEMENT_INFO[e]
            p.setFont(QFont(FONT_FAMILY, 9))
            p.setPen(white)
            p.drawText(16, y + 13, info["ko"])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(55, 55, 70))
            p.drawRect(70, y + 4, 150, 10)
            p.setBrush(QColor(info["color"]))
            p.drawRect(70, y + 4, int(150 * weights[e]), 10)
            p.setPen(dim)
            p.setFont(QFont(FONT_FAMILY, 8))
            p.drawText(228, y + 13, f"{int(weights[e] * 100)}%  {info['source']}")
            y += 18

        y += 26
        p.setPen(white)
        p.setFont(QFont(FONT_FAMILY, 10, QFont.Weight.Bold))
        p.drawText(16, y, "먹은 것")
        p.setFont(QFont(FONT_FAMILY, 9))
        p.setPen(dim)
        bc = c.eaten.get("by_category", {})
        top = sorted(bc.items(), key=lambda kv: -kv[1])[:4]
        cats = ", ".join(f"{CATEGORY_LABEL.get(k, k)} {v}" for k, v in top) or "아직 없음"
        p.drawText(16, y + 18, f"파일 {c.eaten['files']}개 ({fmt_size(c.eaten['bytes'])})  ·  {cats}")
        p.drawText(16, y + 36, f"CPU 열기를 먹은 시간  {c.cpu_fed_seconds / 3600:.1f}시간"
                               + ("   ·   빠른 성장 모드 ON" if c.fast_mode else ""))

        y += 58
        p.setPen(white)
        p.setFont(QFont(FONT_FAMILY, 10, QFont.Weight.Bold))
        p.drawText(16, y, "진화 계보")
        y += 6
        x = 12
        p.setFont(QFont(FONT_FAMILY, 7))
        for i, (pix, name) in enumerate(self.lineage):
            p.drawPixmap(x, y, pix)
            p.setPen(dim)
            p.drawText(QRect(x - 4, y + 62, 72, 14), Qt.AlignmentFlag.AlignHCenter, elide(name, 8))
            if i < len(self.lineage) - 1:
                p.setPen(QColor(110, 110, 130))
                p.drawText(x + 60, y + 36, "›")
            x += 64

    def mousePressEvent(self, _e):
        self.close()

    def _bar(self, p, y, label, ratio, color):
        p.setFont(QFont(FONT_FAMILY, 9))
        p.setPen(QColor(220, 220, 232))
        p.drawText(16, y, label)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(55, 55, 70))
        p.drawRect(16, y + 5, self.W - 32, 8)
        p.setBrush(color)
        p.drawRect(16, y + 5, int((self.W - 32) * max(0.0, min(1.0, ratio))), 8)
        return y + 30


# ---------------------------------------------------------------------------
class PetWindow(QWidget):
    def __init__(self, creature, sensor_queue, on_quit=None):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint |
                         Qt.WindowType.Tool | Qt.WindowType.NoDropShadowWindowHint |
                         Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.resize(WIN_W, WIN_H)
        self.c = creature
        self.q = sensor_queue
        self.on_quit = on_quit
        self.rng = random.Random()

        self.cpu = self.ram = 0.0
        self.idle_secs = 0.0
        self.mode = "idle"
        self.mode_t = 0.0
        self.mode_len = 2.0
        self.dir = 1
        self.t = 0.0
        self.vx = self.vy = 0.0
        self.foods = []
        self.particles = []
        self.bubble = ""
        self.bubble_until = 0.0
        self.next_chat = time.time() + 40
        self.blink_at = 3.0
        self.meal = None
        self.evo = None
        self.press = None
        self.card = None
        self._last = time.monotonic()
        self._mouse_hist = []
        self._fx_t = 0.0

        self.frames = None
        self.tray = None
        self.rebuild_frames()

        geo = self.avail()
        self.px = geo.center().x() + self.rng.uniform(-200, 200)
        self.py = self.floor_y()
        self.move(int(self.px - WIN_W / 2), int(self.py))

        self.setup_tray()

        self.tick = QTimer(self)
        self.tick.timeout.connect(self.step)
        self.tick.start(33)
        self.drain_timer = QTimer(self)
        self.drain_timer.timeout.connect(self.drain)
        self.drain_timer.start(250)
        self.save_timer = QTimer(self)
        self.save_timer.timeout.connect(self.c.save)
        self.save_timer.start(30_000)

        if self.c.stage == 0 and self.c.total_exp == 0:
            self.say("…(알이 꿈틀거린다)", 5)
            QTimer.singleShot(6000, lambda: self.say("휴지통에 뭔가 버리면 먹을지도?", 6))
        else:
            self.say(f"{self.c.name} 등장!", 3)

    # ------------------------------------------------------------ 화면
    def screen_obj(self):
        s = QGuiApplication.screenAt(QPoint(int(getattr(self, "px", 0)), int(getattr(self, "py", 0)) + WIN_H - 4))
        return s or self.screen() or QGuiApplication.primaryScreen()

    def avail(self):
        return self.screen_obj().availableGeometry()

    def floor_y(self):
        return self.avail().bottom() + 1 - WIN_H

    def bounds(self):
        g = self.avail()
        return g.left() + 40, g.right() - 40

    # ------------------------------------------------------------ 스프라이트
    def rebuild_frames(self):
        c = self.c
        if c.stage == 0:
            dominant = max(c.life_aff, key=c.life_aff.get) if any(c.life_aff.values()) else c.element
            sset = sprites.egg_set(dominant, c.seed, c.progress())
        else:
            sset = sprites.sprite_set(c.genome())
        self.frames = Frames(sset)
        if self.tray:
            self.tray.setIcon(QIcon(self.frames.idle[0]))
            self.tray.setToolTip(f"{c.name} ({c.stage_ko})")

    def current_pixmap(self):
        f = self.frames
        if self.evo:
            return None
        if self.mode in ("walk", "chase"):
            return f.walk[int(self.t / 0.18) % 2]
        if self.mode == "sleep" or (self.c.stage > 0 and (self.t % self.blink_at) < 0.14):
            return f.blink
        if self.c.stage == 0 and self.c.progress() > 0.6 and int(self.t * 3) % 7 == 0:
            return f.walk[int(self.t * 12) % 2]  # 알 흔들림
        return f.idle[int(self.t / 0.32) % 2]

    # ------------------------------------------------------------ 말풍선/파티클
    def say(self, text, secs=4.0):
        self.bubble = text
        self.bubble_until = time.time() + secs

    def emit(self, kind, n=1, **kw):
        cx, cy = WIN_W / 2, WIN_H - SPR / 2
        for _ in range(n):
            if kind == "heart":
                self.particles.append(Particle("heart", cx + self.rng.uniform(-20, 20), WIN_H - SPR + self.frames.top,
                                               self.rng.uniform(-15, 15), -50, 1.2, QColor(255, 90, 130)))
            elif kind == "crumb":
                self.particles.append(Particle("crumb", cx + self.rng.uniform(-10, 10), cy,
                                               self.rng.uniform(-80, 80), self.rng.uniform(-160, -60), 0.7,
                                               kw.get("color")))
            elif kind == "spark":
                a = self.rng.uniform(0, math.tau)
                sp = self.rng.uniform(40, 140)
                self.particles.append(Particle("spark", cx, cy, math.cos(a) * sp, math.sin(a) * sp, 0.9,
                                               kw.get("color", QColor(255, 255, 200))))
            elif kind == "zzz":
                self.particles.append(Particle("text", cx + 22, WIN_H - SPR + self.frames.top, 12, -22, 2.2,
                                               QColor(220, 230, 255), "z"))
            elif kind == "steam":
                self.particles.append(Particle("steam", cx + self.rng.uniform(-25, 25), WIN_H - SPR + self.frames.top + 10,
                                               self.rng.uniform(-8, 8), -35, 1.4, kw.get("color", QColor(255, 255, 255, 140))))
            elif kind == "float":
                self.particles.append(Particle("text", cx, WIN_H - SPR + self.frames.top - 4, 0, -30, 1.6,
                                               kw.get("color"), kw.get("text", "")))

    # ------------------------------------------------------------ 센서
    def drain(self):
        batch = []
        while True:
            try:
                kind, payload = self.q.get_nowait()
            except queue.Empty:
                break
            if kind == "stats":
                self.cpu, self.ram, self.idle_secs = payload["cpu"], payload["ram"], payload["idle"]
                self.set_hidden_for_fullscreen(payload.get("fullscreen", False))
                was_egg_progress = self.c.progress()
                self.c.absorb_stats(self.cpu, self.ram, self.idle_secs, payload["dt"])
                if self.c.stage == 0 and (was_egg_progress <= 0.45 < self.c.progress()):
                    self.rebuild_frames()
            elif kind == "baseline":
                self.handle_baseline(payload)
            elif kind == "food":
                batch.extend(payload)
            elif kind == "emptied":
                if self.c.stage > 0:
                    self.say(self.rng.choice(["휴지통 비웠어?! 아까워…", "아… 내 간식…"]), 3)
            elif kind == "error":
                log(payload)
        if batch:
            self.spawn_food(batch)

    def handle_baseline(self, items):
        known = set(self.c.known_bin or [])
        ids = [i.get("id") for i in items if i.get("id")]
        if not self.c.baseline_done:
            self.c.absorb_baseline(items)
            if items:
                self.say(f"휴지통에 {len(items)}개가 있네… 냄새 기억해둘게", 5)
        else:
            missed = [i for i in items if i.get("id") and i["id"] not in known]
            if missed:
                self.spawn_food(missed)
                self.say(f"내가 없는 동안 {len(missed)}개나 버렸어?!", 4)
        self.c.known_bin = ids

    def spawn_food(self, items):
        groups = {}
        for it in items:
            groups.setdefault(it["category"], []).append(it)
            if it.get("id") and it["id"] not in self.c.known_bin:
                self.c.known_bin.append(it["id"])
        groups = sorted(groups.items(), key=lambda kv: -len(kv[1]))
        if len(groups) > 6:  # 너무 많으면 나머지는 마지막 접시에 합친다
            rest = [i for _, its in groups[5:] for i in its]
            groups = groups[:5] + [("other", rest)]
        g = self.avail()
        lo, hi = self.bounds()
        for k, (cat, its) in enumerate(groups):
            if self.c.stage == 0:
                x = self.px + self.rng.uniform(-6, 6)
            else:
                x = max(lo, min(hi, self.px + self.rng.uniform(-280, 280)))
            f = FoodDrop(cat, its, x, g.top() - FoodDrop.SIZE - k * 60)
            f.show()
            self.foods.append(f)
        if self.mode == "sleep":
            self.set_mode("idle", 0.5)
            self.say("…킁킁? 먹이 냄새!", 2.5)
        elif self.c.stage > 0:
            self.say("!", 1.2)

    def set_hidden_for_fullscreen(self, fs):
        if fs and self.isVisible() and self.mode != "held":
            self.hide()
            for f in self.foods:
                f.hide()
        elif not fs and not self.isVisible():
            self.show()
            for f in self.foods:
                f.show()

    # ------------------------------------------------------------ 상태 머신
    def set_mode(self, mode, length=2.0):
        self.mode, self.mode_t, self.mode_len = mode, 0.0, length

    def step(self):
        now = time.monotonic()
        dt = min(0.1, now - self._last)
        self._last = now
        self.t += dt
        self.mode_t += dt
        floor = self.floor_y()
        lo, hi = self.bounds()
        speed = SPEED[self.c.stage_key] * (0.6 if self.c.mood < 30 else 1.0) * (1.3 if self.cpu > 0.7 else 1.0)

        for f in list(self.foods):
            f.step(dt, self.avail().bottom() + 1)
            if f.age > 120 and not self.evo and self.mode not in ("held", "fall", "eat"):
                self.eat(f)  # 너무 오래 안 먹으면 그냥 흡수
                if self.c.stage == 0:
                    self.finish_meal()

        if self.evo:
            self.evo["t"] += dt
            if self.evo["t"] >= self.evo["len"]:
                self.finish_evolve()
        elif self.mode == "held":
            pass
        elif self.mode == "fall":
            self.vy += 2200 * dt
            self.py += self.vy * dt
            self.px += self.vx * dt
            if self.px < lo or self.px > hi:
                self.vx = -self.vx * 0.5
                self.px = max(lo, min(hi, self.px))
            ceiling = self.avail().top() - WIN_H + SPR
            if self.py < ceiling:  # 화면 위로 던져도 천장에 튕긴다
                self.py, self.vy = ceiling, abs(self.vy) * 0.3
            if self.py >= floor:
                self.py = floor
                if self.vy > 600:
                    self.vy, self.vx = -self.vy * 0.3, self.vx * 0.5
                    self.emit("crumb", 4, color=QColor(200, 200, 200))
                else:
                    self.vy = self.vx = 0.0
                    self.set_mode("idle", 1.5)
                    if self.c.stage > 0:
                        self.say(self.rng.choice(["어지러워…", "휴~", "다시 해줘!"]), 2)
        elif self.mode == "eat":
            if self.mode_t >= 1.1:
                self.finish_meal()
        elif self.c.stage == 0:
            self.py = floor
            for f in list(self.foods):
                if f.landed and abs(f.cx - self.px) < 40:
                    self.eat(f)
                    self.finish_meal()
            if self.c.ready_to_evolve():
                self.start_evolve()
        else:
            self.py = floor
            self.behave(dt, speed, lo, hi)

        self.px = max(lo - 40, min(hi + 40, self.px))
        self.move(int(self.px - WIN_W / 2), int(self.py))

        # 효과
        self._fx_t += dt
        if self._fx_t > 0.5:
            self._fx_t = 0.0
            if self.mode == "sleep" and self.rng.random() < 0.5:
                self.emit("zzz")
            if self.cpu > 0.7 and self.c.stage > 0 and not self.evo:
                col = QColor(255, 140, 40, 200) if self.c.element == "flame" else QColor(255, 255, 255, 120)
                self.emit("steam", color=col)
        for pt in list(self.particles):
            pt.life -= dt
            if pt.life <= 0:
                self.particles.remove(pt)
                continue
            pt.x += pt.vx * dt
            pt.y += pt.vy * dt
            if pt.kind in ("crumb", "spark"):
                pt.vy += 400 * dt
        if self.bubble and time.time() > self.bubble_until:
            self.bubble = ""
        self.update()

    def behave(self, dt, speed, lo, hi):
        c = self.c
        if self.mode in ("idle", "walk", "sleep") and c.ready_to_evolve():
            self.start_evolve()
            return
        # 먹이 쫓기
        if self.foods and self.mode != "sleep":
            target = min(self.foods, key=lambda f: abs(f.cx - self.px))
            dx = target.cx - self.px
            if abs(dx) < 14 and target.landed:
                self.eat(target)
                return
            self.dir = 1 if dx > 0 else -1
            if self.mode != "chase":
                self.set_mode("chase", 99)
            self.px += self.dir * min(abs(dx), speed * 1.8 * dt)
            return
        if self.mode == "chase":
            self.set_mode("idle", 1.0)
        # 잠
        if self.mode != "sleep" and self.idle_secs > 300:
            self.set_mode("sleep", 1e9)
            self.say("Zzz…", 2)
            return
        if self.mode == "sleep":
            if self.idle_secs < 3:
                self.set_mode("idle", 1.5)
                self.say(self.rng.choice(["하암… 왔어?", "잘 잤다!"]), 2.5)
            return
        # 배회
        if self.mode == "walk":
            self.px += self.dir * speed * dt
            if self.px <= lo or self.px >= hi:
                self.dir = -self.dir
        if self.mode_t >= self.mode_len:
            r = self.rng.random()
            if r < 0.5:
                self.dir = self.rng.choice([-1, 1])
                self.set_mode("walk", self.rng.uniform(2, 6))
            else:
                self.set_mode("idle", self.rng.uniform(2, 6))
            self.blink_at = self.rng.uniform(2.5, 5.0)
        # 혼잣말
        if time.time() > self.next_chat and not self.bubble:
            self.next_chat = time.time() + self.rng.uniform(70, 200)
            self.say(self.pick_line(), 3.5)

    def pick_line(self):
        c = self.c
        pools = []
        if c.fullness < 25:
            pools += LINES["hungry"] * 3
        if self.cpu > 0.7:
            pools += LINES["hot"] * 2
        if self.ram > 0.88:
            pools += LINES["ram"]
        if c.progress() > 0.85:
            pools += LINES["near"] * 2
        pools += LINES["idle"] + LINES[c.element]
        return self.rng.choice(pools)

    # ------------------------------------------------------------ 먹기
    def eat(self, food):
        if food in self.foods:
            self.foods.remove(food)
        food.close()
        food.deleteLater()
        self.meal = (food.category, food.items)
        if self.c.stage > 0:
            self.set_mode("eat", 1.1)
        color = QColor(ELEMENT_INFO[sprites_cat_element(food.category)]["color"])
        self.emit("crumb", 6, color=color)

    def finish_meal(self):
        if not self.meal:
            return
        cat, items = self.meal
        self.meal = None
        pts, el = self.c.feed(cat, items)
        n = sum(i.get("count", 1) for i in items)
        size = sum(i.get("size", 0) for i in items)
        if len(items) == 1 and n == 1:
            msg = f"냠! {elide(items[0]['name'])} ({fmt_size(size)})"
        elif len(items) == 1:
            msg = f"냠! 폴더째로 {n}개 ({fmt_size(size)})"
        else:
            msg = f"냠냠! {CATEGORY_LABEL.get(cat, cat)} {n}개 ({fmt_size(size)})"
        self.say(msg, 3.5)
        self.emit("float", color=QColor(ELEMENT_INFO[el]["color"]), text=f"+{int(pts)}")
        if self.c.stage == 0:
            self.rebuild_frames()
        if self.mode == "eat":
            self.set_mode("idle", 1.5)
        self.c.save()

    # ------------------------------------------------------------ 진화
    def start_evolve(self):
        old_frames = self.frames
        old_name = self.c.name
        _old, _new, _w = self.c.evolve(self.rng)
        self.rebuild_frames()
        self.evo = {"t": 0.0, "len": 4.2, "old": old_frames, "new": self.frames, "old_name": old_name}
        self.set_mode("idle", 2)
        self.say("……!?" if self.c.stage > 1 else "알이…!", 3)

    def finish_evolve(self):
        hatch = self.c.stage == 1
        self.evo = None
        self.emit("spark", 24, color=QColor(ELEMENT_INFO[self.c.element]["color"]))
        if hatch:
            self.say(f"태어났다! {self.c.name}!", 5)
        else:
            self.say(f"{self.c.name}(으)로 진화!  [{self.c.stage_ko}]", 5)
        self.c.save()

    # ------------------------------------------------------------ 그리기
    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        sx = int(WIN_W / 2 - SPR / 2)
        sy = WIN_H - SPR
        on_floor = abs(self.py - self.floor_y()) < 2 and self.mode not in ("held",)

        # 그림자
        if on_floor and self.c.stage > 0:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 55))
            p.drawEllipse(QRectF(WIN_W / 2 - 26, WIN_H - 7, 52, 7))

        # 몸 흔들림
        bob = 0
        if self.mode in ("walk", "chase"):
            bob = -SCALE if int(self.t / 0.18) % 2 else 0
        elif self.mode == "eat":
            bob = -int(abs(math.sin(self.mode_t * 14)) * 9)
        elif self.mode == "sleep":
            bob = SCALE if int(self.t / 1.2) % 2 else 0
        if self.frames.plan == "floater" and self.mode != "held":
            bob += int(math.sin(self.t * 2.2) * SCALE * 1.5) - SCALE * 2

        if self.evo:
            self.paint_evolve(p, sx, sy)
        else:
            pix = self.current_pixmap()
            p.save()
            if self.dir < 0:
                p.translate(sx + SPR, sy + bob)
                p.scale(-1, 1)
                p.drawPixmap(0, 0, pix)
            else:
                p.drawPixmap(sx, sy + bob, pix)
            p.restore()
            if self.mode == "held":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(140, 200, 255, 220))
                p.drawRect(sx + SPR - 22, sy + self.frames.top + 6, 4, 6)
                p.drawRect(sx + SPR - 23, sy + self.frames.top + 9, 6, 4)

        # 파티클
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for pt in self.particles:
            a = max(0.0, min(1.0, pt.life / pt.max_life))
            col = QColor(pt.color)
            col.setAlphaF(col.alphaF() * a)
            if pt.kind == "heart":
                self.pixel_heart(p, int(pt.x), int(pt.y), col)
            elif pt.kind in ("crumb", "spark"):
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(col)
                p.drawRect(int(pt.x), int(pt.y), 3 if pt.kind == "crumb" else 4, 3 if pt.kind == "crumb" else 4)
            elif pt.kind == "steam":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(col)
                r = 3 + (1 - a) * 5
                p.drawEllipse(QRectF(pt.x - r, pt.y - r, r * 2, r * 2))
            elif pt.kind == "text":
                p.setPen(col)
                p.setFont(QFont(FONT_FAMILY, 10 if pt.text == "z" else 11, QFont.Weight.Bold))
                p.drawText(QPointF(pt.x, pt.y), pt.text)

        if self.bubble:
            self.paint_bubble(p, sy + self.frames.top + min(0, bob))

    def paint_evolve(self, p, sx, sy):
        e = self.evo
        t, L = e["t"], e["len"]
        new, old = e["new"], e["old"]
        cx, cy = WIN_W / 2, sy + SPR / 2
        # 빛줄기
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        col = QColor(ELEMENT_INFO[self.c.element]["color"])
        fade = min(1.0, t / 1.0) * (1.0 if t < L - 0.5 else max(0.0, (L - t) / 0.5))
        R = 100
        grad = QRadialGradient(QPointF(cx, cy), R)
        c0, c1 = QColor(col), QColor(col)
        c0.setAlpha(int(170 * fade))
        c1.setAlpha(0)
        grad.setColorAt(0.15, c0)
        grad.setColorAt(1.0, c1)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        for k in range(12):
            a = k * math.tau / 12 + t * 1.6
            poly = QPolygonF([QPointF(cx, cy),
                              QPointF(cx + math.cos(a - 0.1) * R, cy + math.sin(a - 0.1) * R),
                              QPointF(cx + math.cos(a + 0.1) * R, cy + math.sin(a + 0.1) * R)])
            p.drawPolygon(poly)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        if t < 0.7:
            pix = old.white if int(t * 10) % 2 else old.idle[0]
        elif t < 3.1:
            k = (t - 0.7) / 2.4
            period = 0.32 - 0.27 * k
            pix = new.white if int((t - 0.7) / period) % 2 else old.white
        elif t < 3.5:
            pix = new.white
        else:
            pix = new.idle[0]
        p.drawPixmap(sx, sy, pix)

    def paint_bubble(self, p, sprite_top):
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        font = QFont(FONT_FAMILY, 9, QFont.Weight.Bold)
        p.setFont(font)
        fm = QFontMetrics(font)
        maxw = WIN_W - 24
        br = fm.boundingRect(QRect(0, 0, maxw, 200), Qt.TextFlag.TextWordWrap, self.bubble)
        w, h = br.width() + 18, br.height() + 10
        x = (WIN_W - w) / 2
        y = max(2, sprite_top - h - 10)
        path = QPainterPath()
        path.addRoundedRect(QRectF(x, y, w, h), 8, 8)
        tail = QPolygonF([QPointF(WIN_W / 2 - 6, y + h - 1), QPointF(WIN_W / 2 + 6, y + h - 1),
                          QPointF(WIN_W / 2, y + h + 7)])
        path.addPolygon(tail)
        path = path.simplified()
        p.setPen(QPen(QColor(40, 34, 50), 2))
        p.setBrush(QColor(255, 255, 250, 245))
        p.drawPath(path)
        p.setPen(QColor(30, 26, 40))
        p.drawText(QRectF(x + 9, y + 5, br.width() + 2, br.height()), Qt.TextFlag.TextWordWrap, self.bubble)

    @staticmethod
    def pixel_heart(p, x, y, col):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(col)
        s = 2
        for dx, dy in [(1, 0), (2, 0), (4, 0), (5, 0), (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1),
                       (0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (5, 2), (6, 2), (1, 3), (2, 3), (3, 3), (4, 3),
                       (5, 3), (2, 4), (3, 4), (4, 4), (3, 5)]:
            p.drawRect(x + dx * s, y + dy * s, s, s)

    # ------------------------------------------------------------ 마우스
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            gp = e.globalPosition().toPoint()
            self.press = {"pos": gp, "off": gp - QPoint(int(self.px), int(self.py)), "moved": False}
            self._mouse_hist = [(time.monotonic(), gp)]
        elif e.button() == Qt.MouseButton.RightButton:
            self.show_menu(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        if not self.press or self.evo:
            return
        gp = e.globalPosition().toPoint()
        if not self.press["moved"] and (gp - self.press["pos"]).manhattanLength() > 6:
            self.press["moved"] = True
            if self.c.stage > 0:
                self.say(self.rng.choice(["으앗!", "내려줘~", "우와 높다!"]), 2)
            self.set_mode("held", 1e9)
        if self.press["moved"]:
            self.px = gp.x() - self.press["off"].x()
            self.py = gp.y() - self.press["off"].y()
            self._mouse_hist.append((time.monotonic(), gp))
            self._mouse_hist = self._mouse_hist[-6:]

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton or not self.press:
            return
        if self.press["moved"]:
            (t0, p0), (t1, p1) = self._mouse_hist[0], self._mouse_hist[-1]
            dt = max(0.016, t1 - t0)
            self.vx = max(-1500, min(1500, (p1.x() - p0.x()) / dt))
            self.vy = max(-1500, min(1500, (p1.y() - p0.y()) / dt))
            self.set_mode("fall", 1e9)
        else:
            self.c.pet()
            self.emit("heart", 2)
            if self.mode == "sleep":
                self.set_mode("idle", 2)
                self.say("음냐…?", 2)
        self.press = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.show_card()

    # ------------------------------------------------------------ 메뉴/트레이
    def show_card(self):
        if self.card:
            try:
                self.card.close()
            except RuntimeError:
                pass
        self.card = StatusCard(self.c, self.frames)
        g = self.avail()
        x = int(max(g.left() + 8, min(g.right() - StatusCard.W - 8, self.px - StatusCard.W / 2)))
        y = int(max(g.top() + 8, self.py + WIN_H - SPR - StatusCard.H - 10))
        self.card.move(x, y)
        self.card.show()

    def build_menu(self, menu):
        menu.addAction("상태 보기", self.show_card)
        test = menu.addMenu("테스트 먹이 떨어뜨리기")
        for cat in ("image", "video", "audio", "code", "doc", "junk"):
            test.addAction(CATEGORY_LABEL[cat], lambda c=cat: self.test_food(c))
        fast = QAction("빠른 성장 모드 (×30)", menu)
        fast.setCheckable(True)
        fast.setChecked(bool(self.c.fast_mode))
        fast.toggled.connect(self.set_fast)
        menu.addAction(fast)
        menu.addAction("이리 와 (화면 가운데로)", self.summon)
        if os.name == "nt":
            auto = QAction("윈도우 시작할 때 같이 켜기", menu)
            auto.setCheckable(True)
            auto.setChecked(os.path.exists(startup_script_path()))
            auto.toggled.connect(set_autostart)
            menu.addAction(auto)
        menu.addSeparator()
        menu.addAction("새 알부터 다시 시작…", self.confirm_reset)
        menu.addAction("종료", self.quit)

    def show_menu(self, pos):
        menu = QMenu()
        self.build_menu(menu)
        menu.exec(pos)

    def setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(QIcon(self.frames.idle[0]))
        self.tray_menu = QMenu()
        self.build_menu(self.tray_menu)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(
            lambda r: self.show_card() if r == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.setToolTip(f"{self.c.name} ({self.c.stage_ko})")
        self.tray.show()

    def set_fast(self, on):
        self.c.fast_mode = bool(on)
        self.say("몸이 빨리 자라는 느낌!" if on else "천천히 자랄게", 2.5)
        self.c.save()

    def summon(self):
        g = (QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()).availableGeometry()
        self.px, self.py = g.center().x(), g.top() + 40
        self.vx = self.vy = 0.0
        self.set_mode("fall", 1e9)

    def test_food(self, cat):
        ext = {"image": "png", "video": "mp4", "audio": "mp3", "code": "py", "doc": "pdf", "junk": "zip"}[cat]
        item = {"name": f"테스트파일.{ext}", "size": int(self.rng.uniform(0.2, 40) * 1024 * 1024),
                "count": 1, "category": cat}
        self.spawn_food([item])

    def confirm_reset(self):
        r = QMessageBox.question(None, "새 알", f"{self.c.name}와(과) 작별하고 새 알부터 시작할까요?")
        if r == QMessageBox.StandardButton.Yes:
            self.c.reset()
            self.c.baseline_done = True
            self.c.save()
            self.evo = None
            self.rebuild_frames()
            self.say("…(새 알이다)", 4)

    def quit(self):
        for f in self.foods:
            f.close()
        self.c.save()
        if self.tray:
            self.tray.hide()
        if self.on_quit:
            self.on_quit()
        QApplication.instance().quit()


def startup_script_path():
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup", "DesktopMonster.vbs")


def set_autostart(on):
    """시작프로그램 폴더에 실행용 .vbs를 하나 만들거나 지운다 (이 프로그램이 만든 파일만)."""
    path = startup_script_path()
    here = os.path.dirname(os.path.abspath(__file__))
    launcher = os.path.join(here, "Run_DesktopMonster.vbs")
    try:
        if on:
            with open(path, "w", encoding="utf-16") as f:
                f.write('CreateObject("WScript.Shell").Run Chr(34) & "' + launcher + '" & Chr(34), 0, False\n')
        elif os.path.exists(path):
            os.remove(path)
    except OSError as e:
        log(f"autostart: {e}")


def sprites_cat_element(category):
    from sensors import CATEGORY_ELEMENT
    return CATEGORY_ELEMENT.get(category, "shadow")
