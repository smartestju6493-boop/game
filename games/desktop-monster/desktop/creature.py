"""
creature.py - 몬스터의 상태, 성장, 랜덤 진화

핵심 아이디어 (디지몬식 분기 진화)
- 6가지 속성 친화도가 있다. 무엇을 먹었는지에 따라 쌓인다.
    화염(flame)   <- CPU를 많이 쓸 때 나오는 열기
    기계(machine) <- 코드·데이터 파일, 메모리 압박
    야수(beast)   <- 영상·음악
    꽃(bloom)     <- 이미지
    현자(sage)    <- 문서
    그림자(shadow)<- 압축·설치·임시 파일 같은 잡동사니, 굶주림
- 경험치가 차면 진화한다. 다음 형태의 속성은 '이번 단계에서 먹은 것' 70% + '평생 먹은 것' 30%로
  가중치를 만든 뒤 제곱해서 뽑는다. 많이 먹은 쪽이 대체로 이기지만 가끔 의외의 결과가 나온다.
- 모양은 매번 새 랜덤 시드로 생성되고, 이전 형태의 속성이 보조 속성(흔적 파츠)으로 남는다.
- 죽지 않는다. 굶으면 성장이 느려지고 그림자 쪽으로 기울 뿐이다.
"""
import json
import os
import random
import time

from sensors import CATEGORY_ELEMENT, group_points

ELEMENTS = ["flame", "machine", "beast", "bloom", "sage", "shadow"]
ELEMENT_INFO = {
    "flame":   {"ko": "화염",  "color": "#ff7a2f", "source": "CPU 열기"},
    "machine": {"ko": "기계",  "color": "#4fb3ff", "source": "코드·데이터 파일, 메모리"},
    "beast":   {"ko": "야수",  "color": "#c9893f", "source": "영상·음악 파일"},
    "bloom":   {"ko": "꽃",    "color": "#ff7fbf", "source": "이미지 파일"},
    "sage":    {"ko": "현자",  "color": "#b58cff", "source": "문서 파일"},
    "shadow":  {"ko": "그림자", "color": "#8a5a9e", "source": "잡동사니 파일, 굶주림"},
}
STAGES = ["egg", "baby", "child", "adult", "perfect", "ultimate"]
STAGE_KO = {"egg": "알", "baby": "유년기", "child": "성장기", "adult": "성숙기",
            "perfect": "완전체", "ultimate": "궁극체"}
# 다음 단계까지 필요한 경험치 (알->유년기, 유년기->성장기, ...)
EXP_TO_NEXT = [20, 200, 1000, 4000, 12000]

SYLLABLES = {
    "flame":   "파 블 레 이 화 볼 히 카 엔 버".split(),
    "machine": "메 카 기 가 봇 트 론 디 셀 넷".split(),
    "beast":   "가 루 우 타 쿠 바 르 몽 고 렉".split(),
    "bloom":   "로 즈 피 나 플 라 릴 리 체 아".split(),
    "sage":    "세 이 오 라 미 엘 소 룬 시 테".split(),
    "shadow":  "데 빌 쿠 스 네 크 바 즈 녹 아".split(),
}
PREFIX = {"perfect": ["", "", "그레이트", "하이"], "ultimate": ["메가", "네오", "아크", "그랜드", ""]}


def _norm(d):
    total = sum(max(0.0, v) for v in d.values())
    if total <= 0:
        return {e: 1.0 / len(ELEMENTS) for e in ELEMENTS}
    return {e: max(0.0, d.get(e, 0.0)) / total for e in ELEMENTS}


def make_name(rng, element, stage):
    syl = SYLLABLES[element]
    n = 1 if stage == "baby" else rng.choice([1, 2, 2]) if stage == "child" else rng.choice([2, 2, 3])
    prefix = rng.choice(PREFIX.get(stage, [""]))
    if prefix:
        n = min(n, 2)
    core = "".join(rng.choice(syl) for _ in range(n))
    return f"{prefix}{core}몬"


def pick_attribute(rng, element):
    if element == "shadow":
        return "바이러스"
    if element == "machine":
        return rng.choice(["데이터", "데이터", "프리"])
    if element in ("bloom", "sage"):
        return rng.choice(["백신", "백신", "데이터"])
    return rng.choice(["백신", "데이터", "프리"])


class Creature:
    def __init__(self, save_path):
        self.save_path = save_path
        self.reset()
        self.load()

    # ------------------------------------------------------------------ 상태
    def reset(self):
        rng = random.Random()
        self.seed = rng.randrange(1 << 30)
        self.stage = 0
        self.element = rng.choice(ELEMENTS)  # 알 색깔용 (부화 때 다시 정해짐)
        self.prev_element = None
        self.attribute = "?"
        self.name = "알"
        self.exp = 0.0
        self.total_exp = 0.0
        self.fullness = 70.0
        self.mood = 70.0
        self.stage_aff = {e: 0.0 for e in ELEMENTS}
        self.life_aff = {e: 0.0 for e in ELEMENTS}
        self.starve_seconds = 0.0
        self.stage_seconds = 0.0
        self.history = []
        self.eaten = {"files": 0, "bytes": 0, "by_category": {}}
        self.cpu_fed_seconds = 0.0
        self.born_at = time.time()
        self.fast_mode = False
        self.baseline_done = False
        self.known_bin = []

    def to_dict(self):
        keys = ["seed", "stage", "element", "prev_element", "attribute", "name", "exp", "total_exp",
                "fullness", "mood", "stage_aff", "life_aff", "starve_seconds", "stage_seconds",
                "history", "eaten", "cpu_fed_seconds", "born_at", "fast_mode", "baseline_done", "known_bin"]
        return {k: getattr(self, k) for k in keys}

    def save(self):
        tmp = self.save_path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.save_path)
        except OSError:
            pass

    def load(self):
        if not os.path.exists(self.save_path):
            return
        try:
            with open(self.save_path, encoding="utf-8") as f:
                data = json.load(f)
            for k, v in data.items():
                if hasattr(self, k):
                    setattr(self, k, v)
            for d in (self.stage_aff, self.life_aff):
                for e in ELEMENTS:
                    d.setdefault(e, 0.0)
        except (OSError, ValueError):
            self.reset()

    # ------------------------------------------------------------- 조회용
    @property
    def stage_key(self):
        return STAGES[self.stage]

    @property
    def stage_ko(self):
        return STAGE_KO[self.stage_key]

    def exp_needed(self):
        return EXP_TO_NEXT[self.stage] if self.stage < len(EXP_TO_NEXT) else None

    def progress(self):
        need = self.exp_needed()
        return 1.0 if need is None else min(1.0, self.exp / need)

    def genome(self):
        return {"seed": self.seed, "stage": self.stage_key, "element": self.element,
                "secondary": self.prev_element}

    def affinity_now(self):
        """다음 진화 때 쓰일 확률 (화면 표시용)."""
        return self._evolution_weights()

    def _mult(self):
        return 30.0 if self.fast_mode else 1.0

    # ------------------------------------------------------------ 먹이
    def absorb_baseline(self, items):
        """처음 실행 때 이미 휴지통에 있던 것: 경험치는 안 주고 성향(태교)만 살짝."""
        counts = {}
        for it in items:
            el = CATEGORY_ELEMENT.get(it["category"], "shadow")
            counts[el] = counts.get(el, 0) + 1
        total = sum(counts.values())
        for el, n in counts.items():
            self.life_aff[el] += 40.0 * n / total
        self.baseline_done = True

    def feed(self, category, items):
        pts = group_points(items) * self._mult()
        el = CATEGORY_ELEMENT.get(category, "shadow")
        # 폴더째 버리면 안에 든 종류 비율대로 나눠 먹는다
        split = {}
        for it in items:
            bd = it.get("breakdown") or {it["category"]: 1}
            tot = sum(bd.values())
            for cat, n in bd.items():
                e = CATEGORY_ELEMENT.get(cat, "shadow")
                split[e] = split.get(e, 0.0) + n / tot
        tot = sum(split.values()) or 1.0
        for e, w in split.items():
            self.stage_aff[e] += pts * w / tot
            self.life_aff[e] += pts * w / tot
        self.exp += pts
        self.total_exp += pts
        self.fullness = min(100.0, self.fullness + 8 + min(40.0, pts * 0.6))
        self.mood = min(100.0, self.mood + 6)
        n_files = sum(it.get("count", 1) for it in items)
        n_bytes = sum(it.get("size", 0) for it in items)
        self.eaten["files"] += n_files
        self.eaten["bytes"] += n_bytes
        bc = self.eaten["by_category"]
        bc[category] = bc.get(category, 0) + n_files
        return pts, el

    def absorb_stats(self, cpu, ram, idle, dt):
        """2초마다 호출. 컴퓨터를 쓰고 있을 때만 자란다."""
        m = self._mult()
        active = idle < 300
        self.stage_seconds += dt
        if active:
            gain = (0.02 + 0.3 * cpu ** 1.5) * dt
            if self.fullness < 20:
                gain *= 0.5
            self.exp += gain * m
            self.total_exp += gain * m
            heat = cpu ** 2 * 0.05 * dt * m
            self.stage_aff["flame"] += heat
            self.life_aff["flame"] += heat
            if cpu > 0.5:
                self.cpu_fed_seconds += dt
            if ram > 0.7:
                mem = (ram - 0.7) * 0.1 * dt * m
                self.stage_aff["machine"] += mem
                self.life_aff["machine"] += mem
        # 배고픔: 100 -> 0 까지 약 8시간. CPU 열기로 조금 채워진다.
        self.fullness = max(0.0, min(100.0, self.fullness - 0.0035 * dt * m + cpu * 0.004 * dt))
        if self.fullness < 15:
            self.starve_seconds += dt
            self.mood = max(0.0, self.mood - 0.01 * dt)
            self.stage_aff["shadow"] += 0.002 * dt * m
        else:
            target = 40 + self.fullness * 0.5
            self.mood += (target - self.mood) * min(1.0, 0.002 * dt)

    def pet(self):
        self.mood = min(100.0, self.mood + 4)

    # ------------------------------------------------------------- 진화
    def ready_to_evolve(self):
        need = self.exp_needed()
        return need is not None and self.exp >= need

    def _evolution_weights(self):
        s, l = _norm(self.stage_aff), _norm(self.life_aff)
        score = {e: 0.7 * s[e] + 0.3 * l[e] + 0.03 for e in ELEMENTS}
        # 오래 굶었으면 그림자(바이러스) 쪽으로 타락할 확률이 오른다
        starve_ratio = self.starve_seconds / max(60.0, self.stage_seconds)
        score["shadow"] += 0.4 * min(1.0, starve_ratio)
        w = {e: v ** 2 for e, v in score.items()}
        t = sum(w.values())
        return {e: v / t for e, v in w.items()}

    def evolve(self, rng=None):
        """진화 실행. (이전 genome, 새 genome) 반환."""
        rng = rng or random.Random()
        old = self.genome()
        old_name = self.name
        weights = self._evolution_weights()
        r, acc, chosen = rng.random(), 0.0, ELEMENTS[-1]
        for e in ELEMENTS:
            acc += weights[e]
            if r <= acc:
                chosen = e
                break
        if self.stage > 0:
            self.history.append({"name": old_name, "stage": self.stage_key, "element": self.element,
                                 "secondary": self.prev_element, "seed": self.seed,
                                 "attribute": self.attribute, "until": time.time()})
            self.prev_element = self.element
        self.exp -= self.exp_needed()
        self.stage += 1
        self.element = chosen
        self.seed = rng.randrange(1 << 30)
        self.name = make_name(rng, chosen, self.stage_key)
        self.attribute = pick_attribute(rng, chosen)
        # 다음 단계는 새로 시작하되 이번 단계의 습관이 20% 남는다
        self.stage_aff = {e: v * 0.2 for e, v in self.stage_aff.items()}
        self.starve_seconds = 0.0
        self.stage_seconds = 0.0
        self.mood = min(100.0, self.mood + 20)
        return old, self.genome(), weights
